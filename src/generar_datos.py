"""Genera una cartera sintética con el rating anual de cada cliente.

Cada fila es una "foto" de fin de año: id_cliente, anio y rating.
- Los ratings se mueven año a año con la matriz verdadera de config.py.
- Un cliente que cae en default (D) aparece en la foto de ese año y ya no vuelve.
- Algunos clientes salen de la cartera sin default (cancelan o prepagan).
- Cada año entran clientes nuevos.
"""
import numpy as np
import pandas as pd

from config import (
    ANIO_FIN, ANIO_INICIO, CLIENTES_INICIALES, CLIENTES_NUEVOS_POR_ANIO, DATA,
    ESTADOS, MATRIZ_VERDADERA, MEZCLA_RATINGS, SEMILLA, TASA_SALIDA,
)

INDICE_D = ESTADOS.index("D")


def simular_cartera(semilla: int = SEMILLA) -> pd.DataFrame:
    rng = np.random.default_rng(semilla)
    filas = []
    siguiente_id = 1

    # Cartera inicial
    activos = {}  # id_cliente -> índice de rating
    for rating in rng.choice(len(MEZCLA_RATINGS), size=CLIENTES_INICIALES, p=MEZCLA_RATINGS):
        activos[siguiente_id] = int(rating)
        siguiente_id += 1

    for anio in range(ANIO_INICIO, ANIO_FIN + 1):
        if anio > ANIO_INICIO:
            nuevos_activos = {}
            for cliente, rating in activos.items():
                if rng.random() < TASA_SALIDA:
                    continue  # sale de la cartera sin default: no aparece en la foto
                nuevo = int(rng.choice(len(ESTADOS), p=MATRIZ_VERDADERA[rating]))
                if nuevo == INDICE_D:
                    filas.append((cliente, anio, "D"))
                else:
                    nuevos_activos[cliente] = nuevo
            activos = nuevos_activos
            for rating in rng.choice(len(MEZCLA_RATINGS), size=CLIENTES_NUEVOS_POR_ANIO, p=MEZCLA_RATINGS):
                activos[siguiente_id] = int(rating)
                siguiente_id += 1

        for cliente, rating in activos.items():
            filas.append((cliente, anio, ESTADOS[rating]))

    df = pd.DataFrame(filas, columns=["id_cliente", "anio", "rating"])
    df["id_cliente"] = df["id_cliente"].map(lambda x: f"C{x:06d}")
    return df.sort_values(["id_cliente", "anio"]).reset_index(drop=True)


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    df = simular_cartera()
    ruta = DATA / "ratings_anuales.csv"
    df.to_csv(ruta, index=False)
    print(f"Filas: {len(df):,} | Clientes: {df['id_cliente'].nunique():,} | "
          f"Años: {df['anio'].min()}-{df['anio'].max()}")
    print(f"Guardado en {ruta.relative_to(DATA.parent)}")


if __name__ == "__main__":
    main()
