#!/usr/bin/python3
"""Genera gráficas de posición, velocidad y aceleración a partir de los CSV."""

import csv
import os

import matplotlib
matplotlib.use("Agg")   # sin ventana: guarda directamente a PNG
import matplotlib.pyplot as plt

from practica1.constantes import (
    ARTICULACIONES, CARPETA_RESULTADOS,
    TRAYECTORIA_CIRCULAR, TRAYECTORIA_JOINT, TRAYECTORIA_LINEAL,
)

# (sufijo de la columna, título, unidad)
MAGNITUDES: list[tuple[str, str, str]] = [
    ("pos", "Posición", "rad"),
    ("vel", "Velocidad", "rad/s"),
    ("acc", "Aceleración", "rad/s²"),
]
ANCHO_FIGURA_PULGADAS: int = 10
ALTO_FIGURA_PULGADAS: int = 9
RESOLUCION_DPI: int = 120


class GeneradorGraficas:
    """Lee los CSV de las trayectorias y guarda una figura PNG por cada una."""

    def __init__(self, carpeta: str = CARPETA_RESULTADOS) -> None:
        """Args: carpeta: directorio donde están los CSV y donde se guardan los PNG."""
        self._carpeta = carpeta

    def _leer_csv(self, nombre: str) -> dict[str, list[float]]:
        """Devuelve ``{columna: [valores]}`` con todos los datos del CSV."""
        datos: dict[str, list[float]] = {}
        with open(os.path.join(self._carpeta, f"{nombre}.csv")) as archivo:
            for fila in csv.DictReader(archivo):
                for columna, valor in fila.items():
                    datos.setdefault(columna, []).append(float(valor))
        return datos

    def graficar(self, nombre: str) -> str:
        """Dibuja posición, velocidad y aceleración de la trayectoria ``nombre``.

        Returns:
            Ruta del PNG generado.
        """
        datos = self._leer_csv(nombre)
        tiempo = datos["tiempo_rel"]

        figura, ejes = plt.subplots(
            len(MAGNITUDES), 1, sharex=True,
            figsize=(ANCHO_FIGURA_PULGADAS, ALTO_FIGURA_PULGADAS))
        for eje, (sufijo, titulo, unidad) in zip(ejes, MAGNITUDES):
            for articulacion in ARTICULACIONES:
                eje.plot(tiempo, datos[f"{articulacion}_{sufijo}"], label=articulacion)
            eje.set_ylabel(f"{titulo} [{unidad}]")
            eje.grid(True)
        ejes[0].set_title(f"Trayectoria: {nombre}")
        ejes[0].legend(loc="upper right", fontsize=7, ncol=2)
        ejes[-1].set_xlabel("Tiempo [s]")
        figura.tight_layout()

        ruta = os.path.join(self._carpeta, f"{nombre}.png")
        figura.savefig(ruta, dpi=RESOLUCION_DPI)
        plt.close(figura)
        return ruta


def main() -> None:
    """Genera la gráfica de cada trayectoria cuyo CSV exista."""
    generador = GeneradorGraficas()
    for nombre in (TRAYECTORIA_JOINT, TRAYECTORIA_LINEAL, TRAYECTORIA_CIRCULAR):
        try:
            print("Guardada:", generador.graficar(nombre))
        except FileNotFoundError:
            print(f"No existe {nombre}.csv, se omite.")


if __name__ == "__main__":
    main()