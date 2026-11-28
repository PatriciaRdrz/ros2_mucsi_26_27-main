import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState


class Suscriptor(Node):
    def __init__(self):
        super().__init__("suscriptor")
        self.create_subscription(JointState, "/joint_states", self.callback, 50)
        self.get_logger().info("Suscriptor listo, esperando /joint_states...")

    def callback(self, msg: JointState):
        t = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9
        self.get_logger().info(
            f"\n t = {t:.3f} s"
            f"\n nombres   = {list(msg.name)}"
            f"\n posicion  = {[round(p, 3) for p in msg.position]}"
            f"\n velocidad = {[round(v, 3) for v in msg.velocity]}",
            throttle_duration_sec=0.5,
        )


def main():
    rclpy.init()
    nodo = Suscriptor()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    nodo.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
