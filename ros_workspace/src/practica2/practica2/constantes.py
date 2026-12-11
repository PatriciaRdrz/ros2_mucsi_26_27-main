"""Constantes compartidas por los nodos de la práctica 2."""

import os
from typing import Final

# --- Topics ---
TOPIC_IMAGEN: Final[str] = "/usb_cam/image_raw"
TOPIC_IMAGEN_CORREGIDA: Final[str] = "/usb_cam/image_corregida"
TAMANO_COLA_IMAGENES: Final[int] = 10

# Codificación con la que OpenCV trabaja (azul, verde, rojo; 8 bits por canal)
CODIFICACION_OPENCV: Final[str] = "bgr8"

# --- Resultados ---
CARPETA_RESULTADOS: Final[str] = "/home/laboratorio/ros_workspace/resultados_practica2"
CARPETA_IMAGENES: Final[str] = os.path.join(CARPETA_RESULTADOS, "imagenes")