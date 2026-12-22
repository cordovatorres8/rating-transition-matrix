import numpy as np
import pandas as pd
import pytest

from config import ESTADOS, MATRIZ_VERDADERA, RATINGS
from generar_datos import simular_cartera
from matriz_transicion import (
    armar_pares, contar_transiciones, matriz_desde_conteos, pd_acumulada,
)


@pytest.fixture(scope="module")
def resultados():
    df = simular_cartera()
    pares = armar_pares(df)
    conteos = contar_transiciones(pares)
    matriz = matriz_desde_conteos(conteos)
    return pares, conteos, matriz


def test_matriz_verdadera_suma_uno():
    assert np.allclose(MATRIZ_VERDADERA.sum(axis=1), 1.0)


def test_ejemplo_a_mano():
    # Tres clientes en R1: uno se queda, uno baja a R2 y uno sale de la cartera.
    df = pd.DataFrame({
        "id_cliente": ["A", "A", "B", "B", "C"],
        "anio": [2024, 2025, 2024, 2025, 2024],
        "rating": ["R1", "R1", "R1", "R2", "R1"],
    })
    pares = armar_pares(df)
    assert (pares["rating_fin"] == "Salida").sum() == 1
    matriz = matriz_desde_conteos(contar_transiciones(pares))
    assert matriz.loc["R1", "R1"] == pytest.approx(0.5)
    assert matriz.loc["R1", "R2"] == pytest.approx(0.5)


def test_filas_suman_uno_y_default_absorbente(resultados):
    _, _, matriz = resultados
    assert np.allclose(matriz.sum(axis=1), 1.0)
    assert matriz.loc["D", "D"] == 1.0
    assert list(matriz.columns) == ESTADOS


def test_salidas_no_entran_al_conteo(resultados):
    pares, conteos, _ = resultados
    salidas = (pares["rating_fin"] == "Salida").sum()
    assert salidas > 0
    assert conteos.to_numpy().sum() == len(pares) - salidas


def test_estimacion_cerca_de_la_verdadera(resultados):
    _, _, matriz = resultados
    diferencia = np.abs(matriz.to_numpy() - MATRIZ_VERDADERA).max()
    assert diferencia < 0.03


def test_pd_sube_con_el_rating(resultados):
    _, _, matriz = resultados
    pd_1 = matriz.loc[RATINGS, "D"].to_numpy()
    assert np.all(np.diff(pd_1) > 0)


def test_pd_acumulada(resultados):
    _, _, matriz = resultados
    pd_acum = pd_acumulada(matriz)
    assert np.allclose(pd_acum[1], matriz.loc[RATINGS, "D"])
    assert np.all(np.diff(pd_acum.to_numpy(), axis=1) >= 0)
    assert pd_acum.to_numpy().max() <= 1.0
    # A 2 años coincide con multiplicar la matriz por sí misma
    p2 = matriz.to_numpy() @ matriz.to_numpy()
    assert np.allclose(pd_acum[2], p2[: len(RATINGS), -1])
