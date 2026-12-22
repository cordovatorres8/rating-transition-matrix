"""Parámetros compartidos del proyecto."""
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
DATA = RAIZ / "data"
REPORTS = RAIZ / "reports"
IMG = REPORTS / "img"

# Escala de rating: R1 es el mejor cliente y R7 el más riesgoso. D es default.
RATINGS = ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]
ESTADOS = RATINGS + ["D"]

ANIO_INICIO = 2019
ANIO_FIN = 2025  # 7 fotos anuales -> 6 periodos de transición
SEMILLA = 42

# Matriz "verdadera" a 1 año con la que se simulan los datos.
# Filas: rating al inicio del año. Columnas: rating al final del año.
# La última columna es la probabilidad de default (PD) a 1 año.
MATRIZ_VERDADERA = np.array([
    #  R1     R2     R3     R4     R5     R6     R7     D
    [0.880, 0.090, 0.020, 0.006, 0.002, 0.001, 0.000, 0.001],  # R1
    [0.040, 0.850, 0.080, 0.020, 0.005, 0.002, 0.000, 0.003],  # R2
    [0.005, 0.060, 0.820, 0.080, 0.020, 0.005, 0.002, 0.008],  # R3
    [0.002, 0.010, 0.070, 0.780, 0.090, 0.020, 0.008, 0.020],  # R4
    [0.000, 0.003, 0.020, 0.090, 0.730, 0.090, 0.017, 0.050],  # R5
    [0.000, 0.000, 0.005, 0.030, 0.100, 0.660, 0.085, 0.120],  # R6
    [0.000, 0.000, 0.000, 0.010, 0.040, 0.100, 0.600, 0.250],  # R7
    [0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 1.000],  # D
])

# Cómo se reparte la cartera inicial y los clientes nuevos de cada año.
MEZCLA_RATINGS = np.array([0.08, 0.15, 0.22, 0.22, 0.16, 0.10, 0.07])
CLIENTES_INICIALES = 8000
CLIENTES_NUEVOS_POR_ANIO = 1500
TASA_SALIDA = 0.07  # clientes que cancelan o prepagan sin caer en default
