#!/usr/bin/python3
"""Nodo que ingiere 10 imágenes distintas de la cámara y las almacena."""

import os

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image

from practica2.constantes import (
    CARPETA_IMAGENES, CODIFICACION_OPENCV, TAMANO_COLA_IMAGENES, TOPIC_IMAGEN,
)

NUM_IMAGENES_INGESTA: int = 10
UMBRAL_DIFERENCIA: float = 5.0


class SuscriptorImagenes(Node):
    """Almacena ``NUM_IMAGENES_INGESTA`` imágenes que difieren entre sí.

    Cada imagen recibida se convierte a OpenCV con ``cv_bridge`` y solo se acepta
    si es suficientemente distinta de todas las ya almacenadas. Las aceptadas se
    guardan en disco como PNG.
    """

    def __init__(self) -> None:
        """Crea la suscripción y prepara la carpeta de salida."""
        super().__init__("suscriptor_imagenes")
        self._puente = CvBridge()
        self._imagenes: list[np.ndarray] = []
        os.makedirs(CARPETA_IMAGENES, exist_ok=True)
        self.create_subscription(
            Image, TOPIC_IMAGEN, self._callback_imagen, TAMANO_COLA_IMAGENES)
        self.get_logger().info(
            f"Ingiriendo {NUM_IMAGENES_INGESTA} imágenes distintas. "
            "Mueve la cámara o el objeto entre capturas.")

    @property
    def completo(self) -> bool:
        """True cuando ya se han almacenado todas las imágenes pedidas."""
        return len(self._imagenes) >= NUM_IMAGENES_INGESTA

    def _callback_imagen(self, msg: Image) -> None:
        """Convierte la imagen y la almacena si es distinta de las anteriores."""
        if self.completo:
            return
        imagen: np.ndarray = self._puente.imgmsg_to_cv2(
            msg, desired_encoding=CODIFICACION_OPENCV).copy()
        if not self._es_distinta(imagen):
            return
        self._imagenes.append(imagen)
        self._guardar(imagen, len(self._imagenes))
        self.get_logger().info(
            f"Imagen {len(self._imagenes)}/{NUM_IMAGENES_INGESTA} almacenada")

    def _es_distinta(self, imagen: np.ndarray) -> bool:
        """Comprueba que ``imagen`` difiere de todas las almacenadas.

        La diferencia es la media del valor absoluto de la resta píxel a píxel.
        """
        return all(
            cv2.absdiff(imagen, almacenada).mean() >= UMBRAL_DIFERENCIA
            for almacenada in self._imagenes)

    @staticmethod
    def _guardar(imagen: np.ndarray, numero: int) -> None:
        """Guarda la imagen como ``imagen_NN.png`` en ``CARPETA_IMAGENES``."""
        ruta = os.path.join(CARPETA_IMAGENES, f"imagen_{numero:02d}.png")
        cv2.imwrite(ruta, imagen)


def main() -> None:
    """Gira el nodo hasta tener todas las imágenes (o Ctrl+C) y termina."""
    rclpy.init()
    nodo = SuscriptorImagenes()
    try:
        while rclpy.ok() and not nodo.completo:
            rclpy.spin_once(nodo, timeout_sec=0.5)
    except KeyboardInterrupt:
        pass
    nodo.get_logger().info(f"Ingesta terminada. Imágenes en {CARPETA_IMAGENES}")
    nodo.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()