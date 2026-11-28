#!/usr/bin/python3
"""Ejecuta tres trayectorias (joint, lineal y circular) y avisa al suscriptor."""

import copy
import time
from math import cos, pi, sin
from typing import Callable

import rclpy
from geometry_msgs.msg import Pose
from std_msgs.msg import String

from practica1.constantes import (
    ORDEN_PARAR, POSICION_HOME_RAD, TOPIC_TRAYECTORIA,
    TRAYECTORIA_CIRCULAR, TRAYECTORIA_JOINT, TRAYECTORIA_LINEAL,
)
from practica1.control_robot import ControlRobot

# --- Geometría de las trayectorias ---
# Destino del movimiento joint (rad): giro de la base y ligera flexión del brazo
DESTINO_JOINT_RAD: list[float] = [pi / 4, -pi / 2 - 0.3, -pi / 2 + 0.3,
                                  -pi / 2, pi / 2, pi / 4]
DESPLAZAMIENTO_LINEAL_M: float = 0.10   # recta de 10 cm en el eje X
RADIO_CIRCULO_M: float = 0.05
PUNTOS_CIRCULO: int = 36                # un punto cada 10 grados

# --- Esperas (s) ---
ESPERA_ASENTAMIENTO_S: float = 1.0      # tras volver a HOME, para que el robot se pare
ESPERA_AVISO_S: float = 0.2             # margen para que el suscriptor reciba el aviso
ESPERA_ULTIMAS_MUESTRAS_S: float = 0.5  # margen para recoger las últimas muestras
PERIODO_ESPERA_SUSCRIPTOR_S: float = 0.1
TAMANO_COLA_ORDENES: int = 10


class EjecutorTrayectorias:
    """Mueve el robot por las tres trayectorias avisando de cada una por /trayectoria.

    Usa ``ControlRobot`` (MoveIt 2) para mover el robot. Antes de cada trayectoria
    vuelve a HOME sin grabar, de modo que todas parten del mismo punto.
    """

    def __init__(self) -> None:
        """Conecta con MoveIt y crea el publicador de avisos."""
        self._control = ControlRobot()
        self._publicador = self._control.create_publisher(
            String, TOPIC_TRAYECTORIA, TAMANO_COLA_ORDENES)
        # Nombre de cada trayectoria y la función que la ejecuta
        self._trayectorias: list[tuple[str, Callable[[], bool]]] = [
            (TRAYECTORIA_JOINT, self._trayectoria_joint),
            (TRAYECTORIA_LINEAL, self._trayectoria_lineal),
            (TRAYECTORIA_CIRCULAR, self._trayectoria_circular),
        ]

    # ------------------------------------------------------------------ trayectorias
    def _trayectoria_joint(self) -> bool:
        """Movimiento en el espacio articular: MoveIt elige el camino."""
        return self._control.mover_articulaciones(DESTINO_JOINT_RAD)

    def _trayectoria_lineal(self) -> bool:
        """Recta en el espacio cartesiano a lo largo del eje X."""
        destino = self._control.pose_actual()
        destino.position.x += DESPLAZAMIENTO_LINEAL_M
        return self._control.mover_trayectoria([destino])

    def _trayectoria_circular(self) -> bool:
        """Círculo en el plano XY que pasa por la pose actual.

        ROS no tiene una primitiva de círculo, así que se aproxima con
        ``PUNTOS_CIRCULO`` waypoints unidos por tramos rectos.
        """
        pose_inicial = self._control.pose_actual()
        return self._control.mover_trayectoria(self._waypoints_circulo(pose_inicial))

    @staticmethod
    def _waypoints_circulo(pose_inicial: Pose) -> list[Pose]:
        """Calcula los puntos de un círculo que empieza y acaba en ``pose_inicial``.

        El centro está a ``RADIO_CIRCULO_M`` de la pose inicial en el eje X, por lo que
        el ángulo 0 coincide con ella.
        """
        waypoints: list[Pose] = []
        for indice in range(1, PUNTOS_CIRCULO + 1):
            angulo = 2 * pi * indice / PUNTOS_CIRCULO
            waypoint = copy.deepcopy(pose_inicial)
            waypoint.position.x = pose_inicial.position.x - RADIO_CIRCULO_M \
                + RADIO_CIRCULO_M * cos(angulo)
            waypoint.position.y = pose_inicial.position.y + RADIO_CIRCULO_M * sin(angulo)
            waypoints.append(waypoint)
        return waypoints

    # ------------------------------------------------------------------ flujo
    def _esperar_suscriptor(self) -> None:
        """Bloquea hasta que haya un suscriptor en /trayectoria, para no perder avisos."""
        print("Esperando a que el suscriptor se conecte...")
        while self._publicador.get_subscription_count() == 0:
            time.sleep(PERIODO_ESPERA_SUSCRIPTOR_S)
        print("Suscriptor detectado.")

    def _avisar(self, orden: str) -> None:
        """Publica una orden (nombre de trayectoria u ``ORDEN_PARAR``) para el suscriptor."""
        self._publicador.publish(String(data=orden))

    def _ejecutar_y_grabar(self, nombre: str, trayectoria: Callable[[], bool]) -> bool:
        """Lleva el robot a HOME sin grabar y ejecuta la trayectoria grabándola.

        Returns:
            True si MoveIt completó la trayectoria.
        """
        self._control.mover_articulaciones(POSICION_HOME_RAD)
        time.sleep(ESPERA_ASENTAMIENTO_S)

        self._avisar(nombre)
        time.sleep(ESPERA_AVISO_S)
        completada = trayectoria()
        time.sleep(ESPERA_ULTIMAS_MUESTRAS_S)
        self._avisar(ORDEN_PARAR)
        time.sleep(ESPERA_ULTIMAS_MUESTRAS_S)
        return completada

    def ejecutar(self) -> None:
        """Ejecuta las tres trayectorias y deja el robot en HOME."""
        self._esperar_suscriptor()
        for nombre, trayectoria in self._trayectorias:
            print(f"\n=== Trayectoria '{nombre}' ===")
            completada = self._ejecutar_y_grabar(nombre, trayectoria)
            print(f"Resultado: {'OK' if completada else 'FALLO'}")
        self._control.mover_articulaciones(POSICION_HOME_RAD)

    def cerrar(self) -> None:
        """Libera los recursos de ROS asociados al control del robot."""
        self._control.ejecutor.shutdown()
        self._control.destroy_node()


def main() -> None:
    """Punto de entrada: ejecuta las trayectorias y libera recursos al terminar."""
    rclpy.init()
    ejecutor = EjecutorTrayectorias()
    try:
        ejecutor.ejecutar()
    finally:
        ejecutor.cerrar()
        rclpy.shutdown()


if __name__ == "__main__":
    main()