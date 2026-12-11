"""Nodo que corrige la distorsión de la cámara aplicando la calibración con OpenCV."""

import os
from dataclasses import dataclass
from typing import Optional

import cv2
import numpy as np
import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image

from practica2.constantes import (
    CARPETA_RESULTADOS, CODIFICACION_OPENCV, TAMANO_COLA_IMAGENES,
    TOPIC_IMAGEN, TOPIC_IMAGEN_CORREGIDA,
)

RUTA_CALIBRACION_POR_DEFECTO: str = os.path.join(
    get_package_share_directory("practica2"), "config", "camara.yaml")
RUTA_COMPARACION: str = os.path.join(CARPETA_RESULTADOS, "comparacion.png")
# 0.0: recorta la imagen para que no queden bordes negros.
# 1.0: conserva todos los píxeles (con bordes negros), útil para ver el efecto.
ALPHA_RECORTE: float = 1.0


@dataclass(frozen=True)
class ParametrosCalibracion:
    """Parámetros intrínsecos de la cámara obtenidos con ``camera_calibration``.

    Attributes:
        ancho: Ancho de la imagen con la que se calibró (px).
        alto: Alto de la imagen con la que se calibró (px).
        matriz_camara: Matriz intrínseca K (3x3).
        coeficientes_distorsion: Coeficientes de distorsión D.
    """

    ancho: int
    alto: int
    matriz_camara: np.ndarray
    coeficientes_distorsion: np.ndarray

    @classmethod
    def desde_yaml(cls, ruta: str) -> "ParametrosCalibracion":
        """Lee el ``ost.yaml`` generado por el calibrador."""
        with open(ruta) as archivo:
            datos = yaml.safe_load(archivo)
        return cls(
            ancho=int(datos["image_width"]),
            alto=int(datos["image_height"]),
            matriz_camara=np.array(
                datos["camera_matrix"]["data"], dtype=np.float64).reshape(3, 3),
            coeficientes_distorsion=np.array(
                datos["distortion_coefficients"]["data"], dtype=np.float64),
        )


class CorrectorImagen(Node):
    """Corrige la distorsión de cada imagen y la publica en ``TOPIC_IMAGEN_CORREGIDA``.

    Parámetro ROS ``archivo_calibracion``: ruta del YAML de calibración.
    """

    def __init__(self) -> None:
        """Carga la calibración y crea la suscripción y el publicador."""
        super().__init__("corrector_imagen")
        self.declare_parameter("archivo_calibracion", RUTA_CALIBRACION_POR_DEFECTO)
        ruta = self.get_parameter("archivo_calibracion").get_parameter_value().string_value
        self._parametros = ParametrosCalibracion.desde_yaml(ruta)
        self._puente = CvBridge()
        # Mapas de corrección: se calculan con la primera imagen y se reutilizan
        self._mapas: Optional[tuple[np.ndarray, np.ndarray]] = None
        self._comparacion_guardada = False

        self._publicador = self.create_publisher(
            Image, TOPIC_IMAGEN_CORREGIDA, TAMANO_COLA_IMAGENES)
        self.create_subscription(
            Image, TOPIC_IMAGEN, self._callback_imagen, TAMANO_COLA_IMAGENES)
        self.get_logger().info(f"Calibración cargada de {ruta}")

    def _calcular_mapas(self, ancho: int, alto: int) -> tuple[np.ndarray, np.ndarray]:
        """Calcula los mapas de remapeo que eliminan la distorsión."""
        matriz_nueva, _ = cv2.getOptimalNewCameraMatrix(
            self._parametros.matriz_camara, self._parametros.coeficientes_distorsion,
            (ancho, alto), ALPHA_RECORTE, (ancho, alto))
        return cv2.initUndistortRectifyMap(
            self._parametros.matriz_camara, self._parametros.coeficientes_distorsion,
            None, matriz_nueva, (ancho, alto), cv2.CV_16SC2)

    def _corregir(self, imagen: np.ndarray) -> np.ndarray:
        """Aplica la corrección de distorsión a una imagen OpenCV."""
        if self._mapas is None:
            alto, ancho = imagen.shape[:2]
            if (ancho, alto) != (self._parametros.ancho, self._parametros.alto):
                self.get_logger().warn(
                    f"La imagen ({ancho}x{alto}) no coincide con la resolución de "
                    f"calibración ({self._parametros.ancho}x{self._parametros.alto}).")
            self._mapas = self._calcular_mapas(ancho, alto)
        mapa_x, mapa_y = self._mapas
        return cv2.remap(imagen, mapa_x, mapa_y, cv2.INTER_LINEAR)

    def _callback_imagen(self, msg: Image) -> None:
        """Convierte, corrige y publica la imagen; guarda una comparación la primera vez."""
        original: np.ndarray = self._puente.imgmsg_to_cv2(
            msg, desired_encoding=CODIFICACION_OPENCV)
        corregida = self._corregir(original)

        salida = self._puente.cv2_to_imgmsg(corregida, encoding=CODIFICACION_OPENCV)
        salida.header = msg.header
        self._publicador.publish(salida)

        if not self._comparacion_guardada:
            self._guardar_comparacion(original, corregida)

    def _guardar_comparacion(self, original: np.ndarray, corregida: np.ndarray) -> None:
        """Guarda la imagen original y la corregida una junto a otra."""
        os.makedirs(CARPETA_RESULTADOS, exist_ok=True)
        cv2.imwrite(RUTA_COMPARACION, np.hstack((original, corregida)))
        self._comparacion_guardada = True
        self.get_logger().info(f"Comparación guardada en {RUTA_COMPARACION}")


def main() -> None:
    """Arranca el nodo y lo mantiene activo hasta Ctrl+C."""
    rclpy.init()
    nodo = CorrectorImagen()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    nodo.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()