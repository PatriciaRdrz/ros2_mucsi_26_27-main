#!/usr/bin/python3
"""Nodo que se suscribe a la cámara y convierte cada imagen a OpenCV con cv_bridge."""

import numpy as np
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image

from practica2.constantes import CODIFICACION_OPENCV, TAMANO_COLA_IMAGENES, TOPIC_IMAGEN


class SuscriptorImagenes(Node):
    """Recibe imágenes de ``TOPIC_IMAGEN`` y las convierte a matrices de OpenCV."""

    def __init__(self) -> None:
        """Crea la suscripción y el conversor ROS <-> OpenCV."""
        super().__init__("suscriptor_imagenes")
        self._puente = CvBridge()
        self.create_subscription(
            Image, TOPIC_IMAGEN, self._callback_imagen, TAMANO_COLA_IMAGENES)
        self.get_logger().info(f"Esperando imágenes en {TOPIC_IMAGEN}...")

    def _callback_imagen(self, msg: Image) -> None:
        """Convierte el mensaje ``Image`` a una matriz NumPy (alto x ancho x 3)."""
        imagen: np.ndarray = self._puente.imgmsg_to_cv2(
            msg, desired_encoding=CODIFICACION_OPENCV)
        alto, ancho = imagen.shape[:2]
        self.get_logger().info(
            f"Imagen recibida: {ancho}x{alto}, codificación original '{msg.encoding}'",
            throttle_duration_sec=1.0)


def main() -> None:
    """Arranca el nodo y lo mantiene activo hasta Ctrl+C."""
    rclpy.init()
    nodo = SuscriptorImagenes()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    nodo.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()