import copy
import time
from math import cos, pi, sin

import rclpy

from practica1.control_robot import ControlRobot
from std_msgs.msg import String

HOME = [0, -pi / 2, -pi / 2, -pi / 2, pi / 2, 0]


def trayectoria_joint(control: ControlRobot) -> bool:
    destino = [pi / 4, -pi / 2 - 0.3, -pi / 2 + 0.3, -pi / 2, pi / 2, pi / 4]
    return control.mover_articulaciones(destino)


def trayectoria_lineal(control: ControlRobot) -> bool:
    destino = control.pose_actual()
    destino.position.x += 0.10
    return control.mover_trayectoria([destino])


def trayectoria_circular(control: ControlRobot) -> bool:
    p0 = control.pose_actual()
    r = 0.05
    n = 36
    puntos = []
    for k in range(1, n + 1):
        a = 2 * pi * k / n
        p = copy.deepcopy(p0)
        p.position.x = p0.position.x - r + r * cos(a)
        p.position.y = p0.position.y + r * sin(a)
        puntos.append(p)
    return control.mover_trayectoria(puntos)


def main():
    rclpy.init()
    control = ControlRobot()
    pub = control.create_publisher(String, "/trayectoria", 10)
    print("Esperando a que el suscriptor se conecte...")
    while pub.get_subscription_count() == 0:
        time.sleep(0.1)
    print("Suscriptor detectado.")

    trayectorias = [
        ("joint", trayectoria_joint),
        ("lineal", trayectoria_lineal),
        ("circular", trayectoria_circular),
    ]

    try:
        for nombre, funcion in trayectorias:
            print(f"\nTrayectoria '{nombre}':")
            control.mover_articulaciones(HOME)
            time.sleep(1.0)

            pub.publish(String(data=nombre))
            time.sleep(0.2)
            ok = funcion(control)
            time.sleep(0.5)
            pub.publish(String(data="parar"))
            time.sleep(0.5)
            print(f"Resultado: {'OK' if ok else 'FALLO'}")

        control.mover_articulaciones(HOME)
    finally:
        control.ejecutor.shutdown()
        control.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
