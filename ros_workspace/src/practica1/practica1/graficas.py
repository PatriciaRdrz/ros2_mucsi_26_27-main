import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CARPETA = "/home/laboratorio/ros_workspace/resultados_practica1"
ARTICULACIONES = ["shoulder_pan_joint", "shoulder_lift_joint", "elbow_joint", "wrist_1_joint", "wrist_2_joint", "wrist_3_joint"]
MAGNITUDES = [("pos", "Posición", "rad"), ("vel", "Velocidad", "rad/s"), ("acc", "Aceleración", "rad/s²")]


def leer_csv(nombre):
    ruta = os.path.join(CARPETA, f"{nombre}.csv")
    datos = {}
    with open(ruta) as f:
        lector = csv.DictReader(f)
        for fila in lector:
            for col, valor in fila.items():
                datos.setdefault(col, []).append(float(valor))
    return datos


def graficar(nombre):
    datos = leer_csv(nombre)
    t = datos["tiempo_rel"]

    fig, ejes = plt.subplots(3, 1, sharex=True, figsize=(10, 9))
    for eje, (sufijo, titulo, unidad) in zip(ejes, MAGNITUDES):
        for j in ARTICULACIONES:
            eje.plot(t, datos[f"{j}_{sufijo}"], label=j)
        eje.set_ylabel(f"{titulo} [{unidad}]")
        eje.grid(True)
    ejes[0].set_title(f"Trayectoria: {nombre}")
    ejes[0].legend(loc="upper right", fontsize=7, ncol=2)
    ejes[2].set_xlabel("Tiempo [s]")
    fig.tight_layout()

    ruta = os.path.join(CARPETA, f"{nombre}.png")
    fig.savefig(ruta, dpi=120)
    plt.close(fig)
    print("Guardada:", ruta)


def main():
    for nombre in ["joint", "lineal", "circular"]:
        try:
            graficar(nombre)
        except FileNotFoundError:
            print(f"No existe {nombre}.csv, se omite.")


if __name__ == "__main__":
    main()