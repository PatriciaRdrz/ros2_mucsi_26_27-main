import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState

ARTICULACIONES = ["shoulder_pan_joint", "shoulder_lift_joint", "elbow_joint", "wrist_1_joint", "wrist_2_joint", "wrist_3_joint"]

class Suscriptor(Node):
    def __init__(self):
        super().__init__("suscriptor")
        self.create_subscription(JointState, "/joint_states", self.callback, 50)
        self.anterior = None
        self.get_logger().info("Suscriptor listo, esperando /joint_states...")

    def callback(self, msg: JointState):
        t = msg.header.stamp.sec + msg.header.stamp.nanosec * 1e-9

        if any(j not in msg.name for j in ARTICULACIONES):
            return
        idx = [msg.name.index(j) for j in ARTICULACIONES]
        pos = [msg.position[i] for i in idx]

        if self.anterior is None:
            vel0 = [msg.velocity[i] for i in idx]
            self.anterior = (t, pos, vel0)
            return

        t0, pos0, vel0 = self.anterior
        dt = t - t0
        if dt <= 1e-6:
            return

        vel = [msg.velocity[i] for i in idx]
        acc = [(v - v0) / dt for v, v0 in zip(vel, vel0)]
        self.anterior = (t, pos, vel)

        self.get_logger().info(
            f"\n t={t:.3f}  dt={dt*1000:.1f} ms"
            f"\n pos = {[round(x, 3) for x in pos]}"
            f"\n vel = {[round(x, 3) for x in vel]}"
            f"\n acc = {[round(x, 3) for x in acc]}",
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
