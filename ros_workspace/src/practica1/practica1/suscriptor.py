#!/usr/bin/python3
"""Nodo que registra posición, velocidad y aceleración de las articulaciones del robot."""

import csv
import os
from dataclasses import dataclass
from typing import Optional

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import String

from practica1.constantes import (
    ARTICULACIONES, CARPETA_RESULTADOS, NUM_ARTICULACIONES, ORDEN_PARAR,
    TOPIC_DATOS, TOPIC_JOINT_STATES, TOPIC_TRAYECTORIA,
)
from practica1_msgs.msg import DatosArticulaciones

# Tamaños de cola de los topics. /joint_states llega a ~500 Hz, por eso es más grande.
TAMANO_COLA_JOINT_STATES: int = 50
TAMANO_COLA_GENERAL: int = 10

# Por debajo de esta velocidad (rad/s) todas las articulaciones se consideran paradas
UMBRAL_MOVIMIENTO_RAD_S: float = 1e-3
# Reto de ingesta inteligente: si es True, se descartan las muestras con el robot parado
SOLO_MOVIMIENTO: bool = True
# Intervalo mínimo entre muestras (s): evita dividir por cero con sellos temporales repetidos
INTERVALO_MINIMO_S: float = 1e-6


@dataclass(frozen=True)
class Muestra:
    """Estado de las seis articulaciones en un instante.

    Attributes:
        tiempo: Marca de tiempo del mensaje (s), tiempo de simulación.
        posicion: Posición de cada articulación (rad).
        velocidad: Velocidad de cada articulación (rad/s).
        aceleracion: Aceleración de cada articulación (rad/s²).
    """

    tiempo: float
    posicion: list[float]
    velocidad: list[float]
    aceleracion: list[float]


class Suscriptor(Node):
    """Registra los datos de /joint_states de la trayectoria indicada por /trayectoria.

    Escucha dos topics:
      * ``/joint_states``: estado de las articulaciones.
      * ``/trayectoria``: nombre de la trayectoria que empieza o ``ORDEN_PARAR``.

    La aceleración no viene en ``JointState``, así que se calcula derivando la velocidad.
    Al terminar cada trayectoria guarda un CSV y cada muestra se republica en
    ``/datos_articulaciones`` con el mensaje personalizado.
    """

    def __init__(self) -> None:
        """Crea las suscripciones, el publicador y el estado interno."""
        super().__init__("suscriptor")
        self.create_subscription(
            JointState, TOPIC_JOINT_STATES,
            self._callback_joint_states, TAMANO_COLA_JOINT_STATES)
        self.create_subscription(
            String, TOPIC_TRAYECTORIA,
            self._callback_trayectoria, TAMANO_COLA_GENERAL)
        self._publicador = self.create_publisher(
            DatosArticulaciones, TOPIC_DATOS, TAMANO_COLA_GENERAL)

        self._trayectoria_activa: Optional[str] = None   # None: no se está grabando
        self._muestra_anterior: Optional[Muestra] = None  # necesaria para derivar
        self._datos: dict[str, list[Muestra]] = {}
        self.get_logger().info(f"Suscriptor listo, esperando órdenes en {TOPIC_TRAYECTORIA}.")

    # ------------------------------------------------------------------ callbacks
    def _callback_trayectoria(self, msg: String) -> None:
        """Inicia o detiene la grabación según la orden recibida."""
        if msg.data == ORDEN_PARAR:
            nombre = self._trayectoria_activa
            self._detener_grabacion()
            if nombre is not None:
                self._guardar_csv(nombre)
        else:
            self._iniciar_grabacion(msg.data)

    def _callback_joint_states(self, msg: JointState) -> None:
        """Calcula la muestra de cada mensaje y la almacena si procede."""
        nombre = self._trayectoria_activa
        if nombre is None:
            return

        lectura = self._leer_articulaciones(msg)
        if lectura is None:
            return
        tiempo, posicion, velocidad = lectura

        anterior = self._muestra_anterior
        if anterior is None:
            # Primer mensaje: no hay con qué derivar, solo se guarda como referencia
            self._muestra_anterior = Muestra(
                tiempo, posicion, velocidad, [0.0] * NUM_ARTICULACIONES)
            return

        intervalo = tiempo - anterior.tiempo
        if intervalo <= INTERVALO_MINIMO_S:
            return

        # Aceleración = variación de velocidad / variación de tiempo
        aceleracion = [(v - v_previa) / intervalo
                       for v, v_previa in zip(velocidad, anterior.velocidad)]
        muestra = Muestra(tiempo, posicion, velocidad, aceleracion)
        self._muestra_anterior = muestra

        if SOLO_MOVIMIENTO and not self._esta_en_movimiento(muestra):
            return

        self._datos[nombre].append(muestra)
        self._publicar_muestra(nombre, muestra)

    # ------------------------------------------------------------------ auxiliares
    @staticmethod
    def _leer_articulaciones(
            msg: JointState) -> Optional[tuple[float, list[float], list[float]]]:
        """Extrae tiempo, posiciones y velocidades de las seis articulaciones del brazo.

        Las articulaciones se buscan por nombre, porque su orden en el mensaje no está
        garantizado y puede incluir otras (por ejemplo la pinza).

        Returns:
            Tupla (tiempo, posicion, velocidad), o None si falta alguna articulación.
        """
        if any(nombre not in msg.name for nombre in ARTICULACIONES):
            return None
        indices = [msg.name.index(nombre) for nombre in ARTICULACIONES]
        tiempo = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        posicion = [msg.position[i] for i in indices]
        velocidad = [msg.velocity[i] for i in indices]
        return tiempo, posicion, velocidad

    @staticmethod
    def _esta_en_movimiento(muestra: Muestra) -> bool:
        """Indica si alguna articulación supera el umbral de velocidad."""
        return max(abs(v) for v in muestra.velocidad) >= UMBRAL_MOVIMIENTO_RAD_S

    def _iniciar_grabacion(self, nombre: str) -> None:
        """Empieza a grabar una trayectoria, descartando datos previos con ese nombre."""
        self._datos[nombre] = []
        self._muestra_anterior = None   # evita derivar con una muestra anterior al inicio
        self._trayectoria_activa = nombre
        self.get_logger().info(f"Grabando trayectoria '{nombre}'")

    def _detener_grabacion(self) -> None:
        """Deja de grabar."""
        self._trayectoria_activa = None
        self.get_logger().info("Grabación parada")

    def _publicar_muestra(self, trayectoria: str, muestra: Muestra) -> None:
        """Publica la muestra en /datos_articulaciones con el mensaje personalizado."""
        mensaje = DatosArticulaciones()
        mensaje.tiempo = muestra.tiempo
        mensaje.trayectoria = trayectoria
        mensaje.nombres = list(ARTICULACIONES)
        mensaje.posicion = [float(x) for x in muestra.posicion]
        mensaje.velocidad = [float(x) for x in muestra.velocidad]
        mensaje.aceleracion = [float(x) for x in muestra.aceleracion]
        self._publicador.publish(mensaje)

    def _guardar_csv(self, nombre: str) -> None:
        """Guarda las muestras de una trayectoria en ``<CARPETA_RESULTADOS>/<nombre>.csv``."""
        muestras = self._datos.get(nombre, [])
        if len(muestras) < 2:
            self.get_logger().warn(f"'{nombre}': no hay muestras que guardar.")
            return

        os.makedirs(CARPETA_RESULTADOS, exist_ok=True)
        ruta = os.path.join(CARPETA_RESULTADOS, f"{nombre}.csv")
        tiempo_inicial = muestras[0].tiempo

        with open(ruta, "w", newline="") as archivo:
            escritor = csv.writer(archivo)
            cabecera = ["tiempo", "tiempo_rel"]
            for articulacion in ARTICULACIONES:
                cabecera += [f"{articulacion}_pos", f"{articulacion}_vel",
                             f"{articulacion}_acc"]
            escritor.writerow(cabecera)

            for muestra in muestras:
                fila = [f"{muestra.tiempo:.6f}", f"{muestra.tiempo - tiempo_inicial:.6f}"]
                for i in range(NUM_ARTICULACIONES):
                    fila += [f"{muestra.posicion[i]:.6f}",
                             f"{muestra.velocidad[i]:.6f}",
                             f"{muestra.aceleracion[i]:.6f}"]
                escritor.writerow(fila)
        self.get_logger().info(f"Guardadas {len(muestras)} muestras en {ruta}")


def main() -> None:
    """Arranca el nodo y lo mantiene activo hasta Ctrl+C."""
    rclpy.init()
    nodo = Suscriptor()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    nodo.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()