"""Lanza el nodo usb_cam, que publica las imágenes de la webcam como sensor_msgs/Image."""

from launch import LaunchDescription
from launch_ros.actions import Node

DISPOSITIVO_VIDEO = "/dev/video0"
ANCHO_IMAGEN_PX = 640
ALTO_IMAGEN_PX = 480
FRECUENCIA_HZ = 30.0
FORMATO_PIXEL = "mjpeg2rgb"
NAMESPACE = "usb_cam"


def generate_launch_description() -> LaunchDescription:
    """Construye la descripción de lanzamiento con el nodo usb_cam."""
    nodo_camara = Node(
        package="usb_cam",
        executable="usb_cam_node_exe",
        name="usb_cam",
        namespace=NAMESPACE,
        parameters=[{
            "video_device": DISPOSITIVO_VIDEO,
            "image_width": ANCHO_IMAGEN_PX,
            "image_height": ALTO_IMAGEN_PX,
            "framerate": FRECUENCIA_HZ,
            "pixel_format": FORMATO_PIXEL,
            "camera_name": "camara",
        }],
        output="screen",
    )
    return LaunchDescription([nodo_camara])