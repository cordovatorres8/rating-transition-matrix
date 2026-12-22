"""Estima la matriz de transición con el método de cohortes y calcula la PD acumulada.

Pasos:
1. Arma los pares (rating del año t, rating del año t+1) de cada cliente.
2. Cuenta las transiciones de cada periodo y las suma (matriz "pooled").
3. Divide cada fila entre su total para obtener probabilidades.
4. Eleva la matriz a la potencia t para obtener la PD acumulada a t años.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config import DATA, ESTADOS, IMG, MATRIZ_VERDADERA, RATINGS, REPORTS

HORIZONTE_MAX = 10


def armar_pares(df: pd.DataFrame) -> pd.DataFrame:
    """Une la foto del año t con la del año t+1 de cada cliente.

    Solo se consideran clientes que no estaban en default en t. Si el cliente no
    aparece en t+1, salió de la cartera sin default (retiro) y queda marcado como
    "Salida": el método de cohortes lo excluye del cálculo.
    """
    inicio = df[df["rating"] != "D"].rename(columns={"rating": "rating_inicio"})
    fin = df.rename(columns={"rating": "rating_fin"}).copy()
    fin["anio"] = fin["anio"] - 1  # para unir t con t+1
    anio_max = df["anio"].max()
    inicio = inicio[inicio["anio"] < anio_max]
    pares = inicio.merge(fin, on=["id_cliente", "anio"], how="left")
    pares["rating_fin"] = pares["rating_fin"].fillna("Salida")
    return pares


def contar_transiciones(pares: pd.DataFrame) -> pd.DataFrame:
    """Tabla de conteos N_ij: filas = rating inicial, columnas = rating final."""
    validos = pares[pares["rating_fin"] != "Salida"]
    conteos = pd.crosstab(validos["rating_inicio"], validos["rating_fin"])
    return conteos.reindex(index=RATINGS, columns=ESTADOS, fill_value=0)


def matriz_desde_conteos(conteos: pd.DataFrame) -> pd.DataFrame:
    """p_ij = N_ij / N_i y se agrega la fila de D como estado absorbente."""
    probas = conteos.div(conteos.sum(axis=1), axis=0)
    fila_d = pd.DataFrame([[0.0] * (len(ESTADOS) - 1) + [1.0]], index=["D"], columns=ESTADOS)
    return pd.concat([probas, fila_d])


def pd_acumulada(matriz: pd.DataFrame, horizonte: int = HORIZONTE_MAX) -> pd.DataFrame:
    """PD acumulada a t años = última columna de la matriz elevada a la t."""
    p = matriz.to_numpy()
    resultados = {}
    potencia = np.eye(len(p))
    for t in range(1, horizonte + 1):
        potencia = potencia @ p
        resultados[t] = potencia[: len(RATINGS), -1]
    tabla = pd.DataFrame(resultados, index=RATINGS)
    tabla.columns.name = "anios"
    return tabla


def tasas_default_por_anio(pares: pd.DataFrame) -> pd.DataFrame:
    """Tasa de default observada de cada cohorte anual (sin contar salidas)."""
    validos = pares[pares["rating_fin"] != "Salida"].copy()
    validos["default"] = validos["rating_fin"].eq("D")
    tabla = validos.pivot_table(index="rating_inicio", columns="anio", values="default", aggfunc="mean")
    return tabla.reindex(RATINGS)


# ---------------------------------------------------------------- gráficos

def graficar_matriz(matriz: pd.DataFrame, ruta) -> None:
    datos = matriz.loc[RATINGS].to_numpy() * 100
    fig, ax = plt.subplots(figsize=(9, 6))
    im = ax.imshow(np.log10(datos + 0.01), cmap="Blues", aspect="auto")
    for i in range(datos.shape[0]):
        for j in range(datos.shape[1]):
            color = "white" if datos[i, j] > 30 else "black"
            valor = datos[i, j]
            if valor == 0:
                etiqueta = "0"
            elif round(valor, 1) < 1:
                etiqueta = f"{valor:.2f}"
            else:
                etiqueta = f"{valor:.1f}"
            ax.text(j, i, etiqueta, ha="center", va="center", color=color, fontsize=9)
    ax.set_xticks(range(len(ESTADOS)), ESTADOS)
    ax.set_yticks(range(len(RATINGS)), RATINGS)
    ax.set_xlabel("Rating al final del año")
    ax.set_ylabel("Rating al inicio del año")
    ax.set_title("Matriz de transición a 1 año estimada (%)")
    cbar = fig.colorbar(im, ax=ax, fraction=0.035)
    cbar.set_label("Escala logarítmica")
    cbar.set_ticks([])
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)


def graficar_pd_acumulada(pd_acum: pd.DataFrame, ruta) -> None:
    fig, ax = plt.subplots(figsize=(9, 5.5))
    colores = plt.cm.plasma(np.linspace(0.0, 0.85, len(RATINGS)))
    for rating, color in zip(RATINGS, colores):
        ax.plot(pd_acum.columns, pd_acum.loc[rating] * 100, marker="o", color=color, label=rating)
    ax.set_xlabel("Años")
    ax.set_ylabel("PD acumulada (%)")
    ax.set_title("PD acumulada por rating (potencias de la matriz)")
    ax.set_xticks(pd_acum.columns)
    ax.grid(alpha=0.3)
    ax.legend(title="Rating inicial")
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)


def graficar_pd_anual(tasas: pd.DataFrame, pd_estimada: pd.Series, pd_verdadera: pd.Series, ruta) -> None:
    fig, ax = plt.subplots(figsize=(9, 5.5))
    x = np.arange(len(RATINGS))
    for k, anio in enumerate(tasas.columns):
        ax.scatter(x + (k - 2.5) * 0.06, tasas[anio] * 100, s=18, color="gray", alpha=0.6,
                   label="Cohortes anuales" if k == 0 else None)
    ax.bar(x, pd_estimada * 100, width=0.5, alpha=0.6, color="#1f77b4", label="PD estimada (pooled)")
    ax.scatter(x, pd_verdadera * 100, marker="_", s=400, color="red", label="PD verdadera (simulación)")
    ceros = (tasas == 0).sum(axis=1)
    for i, rating in enumerate(RATINGS):
        if ceros[rating] > 0:
            ax.annotate(f"{ceros[rating]} cohortes\ncon 0 defaults", (i, 0), xycoords=("data", "axes fraction"),
                        xytext=(0, 28), textcoords="offset points", ha="center", fontsize=8, color="dimgray")
    ax.set_xticks(x, RATINGS)
    ax.set_yscale("log")
    ax.set_xlabel("Rating al inicio del año")
    ax.set_ylabel("PD a 1 año (%, escala log)")
    ax.set_title("PD a 1 año: cada cohorte, el promedio y el valor verdadero")
    ax.grid(alpha=0.3, which="both", axis="y")
    ax.legend()
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    plt.close(fig)


# ---------------------------------------------------------------- reporte

def tabla_md(df: pd.DataFrame, formatos: dict | None = None) -> str:
    """Convierte una tabla a Markdown. Por defecto, dos decimales."""
    formatos = formatos or {}
    encabezado = "| " + " | ".join([df.index.name or ""] + [str(c) for c in df.columns]) + " |"
    separador = "|---|" + "---:|" * len(df.columns)
    filas = []
    for indice, fila in df.iterrows():
        celdas = [formatos.get(col, "{:.2f}").format(valor) for col, valor in fila.items()]
        filas.append("| " + " | ".join([str(indice)] + celdas) + " |")
    return "\n".join([encabezado, separador] + filas)


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DATA / "ratings_anuales.csv")

    pares = armar_pares(df)
    conteos = contar_transiciones(pares)
    matriz = matriz_desde_conteos(conteos)
    pd_acum = pd_acumulada(matriz)
    tasas = tasas_default_por_anio(pares)

    verdadera = pd.DataFrame(MATRIZ_VERDADERA, index=ESTADOS, columns=ESTADOS)
    pd_acum_verdadera = pd_acumulada(verdadera)

    conteos.to_csv(REPORTS / "conteos_transicion.csv", index_label="rating_inicio")
    matriz.round(6).to_csv(REPORTS / "matriz_transicion.csv", index_label="rating_inicio")
    pd_acum.round(6).to_csv(REPORTS / "pd_acumulada.csv", index_label="rating")

    graficar_matriz(matriz, IMG / "matriz_transicion.png")
    graficar_pd_acumulada(pd_acum, IMG / "pd_acumulada.png")
    graficar_pd_anual(tasas, matriz.loc[RATINGS, "D"], verdadera.loc[RATINGS, "D"], IMG / "pd_anual.png")

    salidas = int((pares["rating_fin"] == "Salida").sum())
    resumen_pd = pd.DataFrame({
        "Clientes-año": conteos.sum(axis=1),
        "Defaults": conteos["D"],
        "PD 1 año estimada (%)": matriz.loc[RATINGS, "D"] * 100,
        "PD 1 año verdadera (%)": verdadera.loc[RATINGS, "D"] * 100,
        "PD 5 años (%)": pd_acum[5] * 100,
        "PD 10 años (%)": pd_acum[10] * 100,
    })
    resumen_pd.index.name = "Rating"
    marginal = (pd_acum.diff(axis=1).fillna(pd_acum[[1]]).loc[:, 1:5] * 100)
    marginal.index.name = "Rating"
    marginal.columns = [f"Año {c}" for c in marginal.columns]
    error_max = (matriz.loc[RATINGS] - verdadera.loc[RATINGS]).abs().to_numpy().max() * 100

    texto = [
        "# Resumen de resultados",
        "",
        f"- Fotos anuales: {df['anio'].min()} a {df['anio'].max()} "
        f"({df['anio'].nunique() - 1} periodos de transición).",
        f"- Observaciones cliente-año usadas: {int(conteos.to_numpy().sum()):,}.",
        f"- Salidas sin default excluidas: {salidas:,}.",
        f"- Defaults observados: {int(conteos['D'].sum()):,}.",
        f"- Diferencia máxima entre la matriz estimada y la verdadera: {error_max:.2f} puntos porcentuales.",
        "",
        "## PD por rating",
        "",
        tabla_md(resumen_pd, {"Clientes-año": "{:,.0f}", "Defaults": "{:,.0f}"}),
        "",
        "## PD marginal (probabilidad de caer en default en cada año, %)",
        "",
        tabla_md(marginal),
        "",
    ]
    (REPORTS / "resumen.md").write_text("\n".join(texto), encoding="utf-8")

    print("\n".join(texto))
    print("Salidas guardadas en reports/")


if __name__ == "__main__":
    main()
