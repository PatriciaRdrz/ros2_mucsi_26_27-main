"""Nodo que muestra la imagen original y la corregida de la cámara lado a lado."""

from typing import Optional

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image

from practica2.constantes import (
    CODIFICACION_OPENCV, TAMANO_COLA_IMAGENES, TOPIC_IMAGEN, TOPIC_IMAGEN_CORREGIDA,
)

NOMBRE_VENTANA: str = "Original (izquierda) | Corregida (derecha)"
FRECUENCIA_REFRESCO_HZ: float = 30.0
ESPERA_REFRESCO_MS: int = 1   # sin waitKey, OpenCV no actualiza la ventana

# Rótulos sobre cada mitad
TEXTO_ORIGINAL: str = "Original"
TEXTO_CORREGIDA: str = "Corregida"
TEXTO_SIN_IMAGEN: str = "Sin imagen (esta corriendo 'corrector'?)"
POSICION_TEXTO_PX: tuple[int, int] = (10, 30)
ESCALA_TEXTO: float = 0.8
GROSOR_TEXTO_PX: int = 2
COLOR_TEXTO_BGR: tuple[int, int, int] = (0, 255, 0)


class VisorCamara(Node):
    """Muestra juntas las imágenes de ``TOPIC_IMAGEN`` y ``TOPIC_IMAGEN_CORREGIDA``.

    Todas las conversiones ROS -> OpenCV se hacen con ``cv_bridge``. Si la imagen
    corregida aún no llega (el nodo ``corrector`` no está en marcha), se muestra
    un recuadro negro en su lugar.
    """

    def __init__(self) -> None:
        """Crea las suscripciones y el temporizador de refresco."""
        super().__init__("visor_camara")
        self._puente = CvBridge()
        self._original: Optional[np.ndarray] = None
        self._corregida: Optional[np.ndarray] = None

        self.create_subscription(
            Image, TOPIC_IMAGEN, self._callback_original, TAMANO_COLA_IMAGENES)
        self.create_subscription(
            Image, TOPIC_IMAGEN_CORREGIDA, self._callback_corregida, TAMANO_COLA_IMAGENES)
        self.create_timer(1.0 / FRECUENCIA_REFRESCO_HZ, self._refrescar_ventana)
        self.get_logger().info("Visor listo. Ctrl+C para salir.")

    def _convertir(self, msg: Image) -> np.ndarray:
        """Convierte un mensaje ``Image`` a una matriz OpenCV con ``cv_bridge``."""
        return self._puente.imgmsg_to_cv2(msg, desired_encoding=CODIFICACION_OPENCV)

    def _callback_original(self, msg: Image) -> None:
        """Guarda la última imagen original recibida."""
        self._original = self._convertir(msg)

    def _callback_corregida(self, msg: Image) -> None:
        """Guarda la última imagen corregida recibida."""
        self._corregida = self._convertir(msg)

    @staticmethod
    def _rotular(imagen: np.ndarray, texto: str) -> np.ndarray:
        """Devuelve una copia de la imagen con ``texto`` escrito en la esquina."""
        resultado = imagen.copy()
        cv2.putText(resultado, texto, POSICION_TEXTO_PX, cv2.FONT_HERSHEY_SIMPLEX,
                    ESCALA_TEXTO, COLOR_TEXTO_BGR, GROSOR_TEXTO_PX)
        return resultado

    def _componer(self) -> Optional[np.ndarray]:
        """Une original y corregida en una sola imagen, o None si no hay original."""
        if self._original is None:
            return None
        izquierda = self._rotular(self._original, TEXTO_ORIGINAL)
        if self._corregida is not None and self._corregida.shape == self._original.shape:
            derecha = self._rotular(self._corregida, TEXTO_CORREGIDA)
        else:
            derecha = self._rotular(np.zeros_like(self._original), TEXTO_SIN_IMAGEN)
        return np.hstack((izquierda, derecha))

    def _refrescar_ventana(self) -> None:
        """Dibuja la composición en la ventana, si hay algo que mostrar."""
        composicion = self._componer()
        if composicion is None:
            return
        cv2.imshow(NOMBRE_VENTANA, composicion)
        cv2.waitKey(ESPERA_REFRESCO_MS)


def main() -> None:
    """Arranca el nodo y lo mantiene activo hasta Ctrl+C."""
    rclpy.init()
    nodo = VisorCamara()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    cv2.destroyAllWindows()
    nodo.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()