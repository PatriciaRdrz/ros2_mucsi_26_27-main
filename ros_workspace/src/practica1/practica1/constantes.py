"""Constantes compartidas por los nodos de la práctica 1."""

from math import pi
from typing import Final

# --- Robot ---
ARTICULACIONES: Final[list[str]] = [
    "shoulder_pan_joint", "shoulder_lift_joint", "elbow_joint",
    "wrist_1_joint", "wrist_2_joint", "wrist_3_joint",
]
NUM_ARTICULACIONES: Final[int] = len(ARTICULACIONES)

# Posición articular de partida (rad): brazo en "L" con la muñeca hacia abajo
POSICION_HOME_RAD: Final[list[float]] = [0.0, -pi / 2, -pi / 2, -pi / 2, pi / 2, 0.0]

# --- Topics ---
TOPIC_JOINT_STATES: Final[str] = "/joint_states"
TOPIC_TRAYECTORIA: Final[str] = "/trayectoria"
TOPIC_DATOS: Final[str] = "datos_articulaciones"

# Orden que indica al suscriptor que deje de grabar
ORDEN_PARAR: Final[str] = "parar"

# --- Nombres de las trayectorias (también nombres de los CSV) ---
TRAYECTORIA_JOINT: Final[str] = "joint"
TRAYECTORIA_LINEAL: Final[str] = "lineal"
TRAYECTORIA_CIRCULAR: Final[str] = "circular"

# --- Resultados ---
CARPETA_RESULTADOS: Final[str] = "/home/laboratorio/ros_workspace/resultados_practica1"