"""Lanza la cámara (usb_cam) y el nodo que corrige la distorsión."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description() -> LaunchDescription:
    """Combina el launch de la cámara con el nodo corrector."""
    launch_camara = IncludeLaunchDescription(PythonLaunchDescriptionSource(
        os.path.join(get_package_share_directory("practica2"),
                     "launch", "camara.launch.py")))
    corrector = Node(package="practica2", executable="corrector", output="screen")
    return LaunchDescription([launch_camara, corrector])