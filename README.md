# Matriz de transición de ratings y PD a varios años

Proyecto en Python que estima una **matriz de transición de ratings** con el **método de cohortes** y la usa para calcular la **probabilidad de default (PD) acumulada** a 1, 5 y 10 años, que es la base de la PD de vida (*lifetime*) que pide IFRS 9.

Trabaja con una cartera **sintética** de 17,000 clientes generada por un script, así que puedes replicarlo de principio a fin sin datos reales. Como los datos se simulan con una matriz conocida, al final puedes comparar lo que estimas contra el valor verdadero.

Está pensado para quien empieza en riesgo de crédito y quiere entender, con código corto, de dónde salen las PD a varios años.

## Objetivo

- Entender qué es una matriz de transición y cómo se lee.
- Estimarla con el método de cohortes a partir de fotos anuales del rating de cada cliente.
- Tratar bien los dos casos especiales: el default (estado absorbente) y los clientes que salen de la cartera sin default.
- Pasar de la PD a 1 año a la PD acumulada y la PD marginal a varios años multiplicando la matriz por sí misma.
- Ver los límites del método: pocos defaults en los mejores ratings y supuestos que hay que revisar antes de usarlo en serio.

## ¿Qué aprenderás?

| Tema | Dónde está |
|---|---|
| Simular una cartera con ratings que migran año a año | `src/generar_datos.py` |
| Armar los pares (rating en el año t, rating en t+1) con pandas | `armar_pares` en `src/matriz_transicion.py` |
| Contar transiciones y convertirlas en probabilidades | `contar_transiciones` y `matriz_desde_conteos` |
| PD acumulada con potencias de matrices (numpy) | `pd_acumulada` |
| Gráficos con matplotlib: mapa de calor y curvas | `src/matriz_transicion.py` |
| Pruebas que validan la matriz (filas que suman 1, default absorbente) | `tests/test_matriz.py` |

## Cómo funciona

```mermaid
flowchart LR
    A["generar_datos.py<br/>cartera sintética"] --> B["data/ratings_anuales.csv<br/>id_cliente, anio, rating"]
    B --> C["Pares año t y t+1"]
    C --> D{"¿El cliente sigue<br/>en t+1?"}
    D -- "No: salió sin default" --> E["Se excluye"]
    D -- "Sí" --> F["Conteo de transiciones<br/>R1...R7 hacia R1...R7 o D"]
    F --> G["Matriz de transición a 1 año"]
    G --> H["Potencias de la matriz"]
    H --> I["PD acumulada y marginal<br/>a 1-10 años"]
    G --> J["reports/ con CSV,<br/>resumen y gráficos"]
    I --> J
```

### Los datos

`data/ratings_anuales.csv` tiene una fila por cliente y por año (de 2019 a 2025), con el rating de fin de año:

| id_cliente | anio | rating |
|---|---|---|
| C000001 | 2019 | R5 |
| C000001 | 2020 | R6 |
| C000001 | 2021 | R6 |

- La escala va de **R1** (menor riesgo) a **R7** (mayor riesgo). **D** es default.
- Un cliente que cae en default aparece con `D` ese año y ya no vuelve: el default es un estado **absorbente**.
- Cada año el 7% de los clientes sale de la cartera sin default (cancela o prepaga) y entran 1,500 clientes nuevos.
- Los movimientos se simulan con la matriz `MATRIZ_VERDADERA` de `src/config.py`. En la vida real esa matriz no se conoce: es justo lo que se quiere estimar.

### El método de cohortes

Para cada año t se toma a los clientes que no estaban en default y se mira su rating en t+1. Se suman los conteos de los 6 periodos (2019→2020 hasta 2024→2025) y la probabilidad de pasar del rating i al rating j es:

$$
p_{ij} = \frac{N_{ij}}{N_i}
$$

donde $N_{ij}$ es el número de clientes que estaban en i y terminaron en j, y $N_i$ es el total de clientes que empezaron en i y siguen en la cartera al año siguiente. Sumar los conteos equivale a promediar las matrices anuales ponderando por el número de clientes de cada año.

Los clientes que salen sin default **no** entran en $N_i$: no sabemos si habrían caído en default, así que contarlos como "no default" bajaría la PD. Esto supone que salir de la cartera no tiene que ver con el riesgo del cliente.

### De 1 año a varios años

Si la matriz a 1 año es $P$ y se asume que los ratings se mueven igual cada año (cadena de Markov homogénea), la matriz a t años es $P$ multiplicada t veces por sí misma. La PD acumulada de un cliente que empieza en i es la columna de default de esa matriz:

$$
\mathrm{PD}_i(t) = \left(P^{t}\right)_{i,D}
$$

La PD marginal es la probabilidad, vista desde hoy, de caer en default justo en el año t:

$$
\mathrm{PD}^{\mathrm{marg}}_i(t) = \mathrm{PD}_i(t) - \mathrm{PD}_i(t-1)
$$

En IFRS 9 la etapa 1 usa la PD a 12 meses y la etapa 2 usa la PD de toda la vida del crédito. La pérdida esperada de vida se arma con las PD marginales:

$$
\mathrm{ECL} = \sum_{t=1}^{T} \mathrm{PD}^{\mathrm{marg}}(t) \cdot \mathrm{LGD}(t) \cdot \mathrm{EAD}(t) \cdot \frac{1}{(1+r)^{t}}
$$

donde LGD es la pérdida dado el default, EAD es la exposición y r es la tasa de interés efectiva con la que se descuenta.

## Estructura

```text
rating-transition-matrix/
├── src/
│   ├── config.py              # escala de rating, matriz verdadera y parámetros
│   ├── generar_datos.py       # crea data/ratings_anuales.csv
│   └── matriz_transicion.py   # estima la matriz, la PD acumulada y los gráficos
├── data/
│   └── ratings_anuales.csv
├── reports/
│   ├── conteos_transicion.csv
│   ├── matriz_transicion.csv
│   ├── pd_acumulada.csv
│   ├── resumen.md
│   └── img/                   # gráficos PNG
├── tests/
│   └── test_matriz.py
└── requirements.txt
```

## Pasos para replicarlo

1. Clona el repositorio y entra a la carpeta.

   ```bash
   git clone https://github.com/cordovatorres8/rating-transition-matrix.git
   cd rating-transition-matrix
   ```

2. Crea un entorno virtual e instala las librerías. Necesitas Python 3.10 o más reciente.

   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # Mac o Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Genera la cartera sintética. La semilla es fija, así que obtendrás los mismos datos.

   ```bash
   python src/generar_datos.py
   ```

4. Estima la matriz y la PD acumulada. Las salidas quedan en `reports/`.

   ```bash
   python src/matriz_transicion.py
   ```

5. Corre las pruebas.

   ```bash
   python -m pytest -q
   ```

## Resultados

Con 52,580 observaciones cliente-año, 1,998 defaults y 3,942 salidas sin default excluidas:

| Rating | Clientes-año | Defaults | PD 1 año estimada (%) | PD 1 año verdadera (%) | PD 5 años (%) | PD 10 años (%) |
|---|---:|---:|---:|---:|---:|---:|
| R1 | 4,347 | 2 | 0.05 | 0.10 | 1.05 | 4.41 |
| R2 | 8,723 | 29 | 0.33 | 0.30 | 2.70 | 8.29 |
| R3 | 11,786 | 96 | 0.81 | 0.80 | 6.30 | 16.23 |
| R4 | 11,454 | 215 | 1.88 | 2.00 | 13.31 | 28.77 |
| R5 | 8,513 | 447 | 5.25 | 5.00 | 25.78 | 44.76 |
| R6 | 4,908 | 527 | 10.74 | 12.00 | 42.48 | 61.85 |
| R7 | 2,849 | 682 | 23.94 | 25.00 | 64.31 | 78.75 |

- La PD sube con el rating, como debe ser, y la matriz estimada no se aleja más de 1.26 puntos porcentuales de la verdadera en ninguna celda.
- En **R1** hubo solo 2 defaults en 4,347 observaciones: la PD estimada (0.05%) es la mitad de la verdadera (0.10%). Con tan pocos eventos el estimado es muy inestable; en la práctica se usan pisos mínimos de PD o métodos para carteras con pocos defaults.
- La PD a 5 años de R1 (1.05%) es mucho más que 5 veces su PD a 1 año. La razón es la **migración**: en 5 años parte de los clientes R1 baja a ratings peores, donde el default es más probable.
- En **R7** la PD marginal baja con los años (23.94% el primer año y 5.71% el quinto), porque los clientes que sobreviven suelen mejorar de rating y quedan menos clientes que puedan caer.

![Matriz de transición estimada](reports/img/matriz_transicion.png)

La diagonal muestra la probabilidad de mantener el rating. Cuanto peor es el rating, menos estable es y más pesa la columna de default.

![PD acumulada por rating](reports/img/pd_acumulada.png)

![PD a 1 año por cohorte](reports/img/pd_anual.png)

Los puntos grises son la tasa de default de cada año por separado. Varían alrededor del valor verdadero incluso con datos simulados de una sola matriz: por eso conviene usar varios años. En R1, cuatro de los seis años no tuvieron ningún default y no aparecen en la escala logarítmica.

El detalle completo está en `reports/resumen.md`, junto con la PD marginal de los años 1 a 5.

> Los datos son sintéticos. Los clientes y los ratings no corresponden a personas ni empresas reales.

## Supuestos y límites

- **Markov:** el rating del próximo año depende solo del rating actual, no de cómo llegó el cliente ahí. En datos reales, un cliente que acaba de bajar suele tener más probabilidad de seguir bajando.
- **Homogeneidad en el tiempo:** se usa la misma matriz para todos los años futuros. En la práctica cambia con el ciclo económico.
- **Sin información prospectiva:** IFRS 9 pide ajustar la PD con escenarios macroeconómicos (*forward-looking*). Este proyecto muestra solo la parte histórica.
- **Salidas no informativas:** se asume que los clientes que se van no eran ni más ni menos riesgosos que el resto.

## Ideas para seguir practicando

- Estimar la matriz con el **método de duración** (*hazard rates*), que usa también las transiciones dentro del año.
- Calcular la pérdida esperada de vida de un crédito a 5 años combinando la PD marginal con una LGD y una EAD supuestas.
- Construir una matriz para años "buenos" y otra para años "malos" y ver cuánto cambia la PD de vida.
- Agregar intervalos de confianza a la PD de cada rating (por ejemplo, con *bootstrap* de clientes).

## Licencia

MIT.
