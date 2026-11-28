import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import String
import csv
import os
from practica1_msgs.msg import DatosArticulaciones

CARPETA = "/home/laboratorio/ros_workspace/resultados_practica1"
UMBRAL_MOVIMIENTO = 1e-3
SOLO_MOVIMIENTO = True

ARTICULACIONES = ["shoulder_pan_joint", "shoulder_lift_joint", "elbow_joint", "wrist_1_joint", "wrist_2_joint", "wrist_3_joint"]

class Suscriptor(Node):
    def __init__(self):
        super().__init__("suscriptor")
        self.create_subscription(JointState, "/joint_states", self.callback, 50)
        self.create_subscription(String, "/trayectoria", self.cb_trayectoria, 10)
        self.pub = self.create_publisher(DatosArticulaciones, "datos_articulaciones", 10)
        self.anterior = None
        self.trayectoria = None
        self.datos = {}
        self.get_logger().info("Suscriptor listo, esperando /joint_states...")
    
    def cb_trayectoria(self, msg: String):
        if msg.data == "parar":
            nombre = self.trayectoria
            self.parar()
            if nombre is not None:
                self.guardar_csv(nombre)
        else:
            self.empezar(msg.data)
    
    def empezar(self, nombre: str):
        self.datos[nombre] = []
        self.anterior = None
        self.trayectoria = nombre
        self.get_logger().info(f"Grabando trayectoria '{nombre}'")
    
    def parar(self):
        self.trayectoria = None
        self.get_logger().info("Grabación parada")

    def callback(self, msg: JointState):
        nombre = self.trayectoria
        if nombre is None:
            return
        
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

        if SOLO_MOVIMIENTO and max(abs(v) for v in vel) < UMBRAL_MOVIMIENTO:
            return
        self.datos[nombre].append((t, pos, vel, acc))
        m = DatosArticulaciones()
        m.tiempo = t
        m.trayectoria = nombre
        m.nombres = list(ARTICULACIONES)
        m.posicion = [float(x) for x in pos]
        m.velocidad = [float(x) for x in vel]
        m.aceleracion = [float(x) for x in acc]
        self.pub.publish(m)

        if len(self.datos.get(nombre, [])) % 50 == 0:
            self.get_logger().info(f"Muestras guardadas: {len(self.datos.get(nombre, []))}")


    def guardar_csv(self, nombre="prueba"):
        muestras = self.datos.get(nombre, [])
        if len(muestras) < 2:
            self.get_logger().warn("No hay muestras que guardar.")
            return
        os.makedirs(CARPETA, exist_ok=True)
        ruta = os.path.join(CARPETA, f"{nombre}.csv")
        t_ini = muestras[0][0]
        with open(ruta, "w", newline="") as f:
            w = csv.writer(f)
            cabecera = ["tiempo", "tiempo_rel"]
            for j in ARTICULACIONES:
                cabecera += [f"{j}_pos", f"{j}_vel", f"{j}_acc"]
            w.writerow(cabecera)
            for t, pos, vel, acc in muestras:
                fila = [f"{t:.6f}", f"{t - t_ini:.6f}"]
                for i in range(6):
                    fila += [f"{pos[i]:.6f}", f"{vel[i]:.6f}", f"{acc[i]:.6f}"]
                w.writerow(fila)
        self.get_logger().info(f"Guardadas {len(muestras)} muestras en {ruta}")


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
