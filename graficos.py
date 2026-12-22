"""Gráficos de inscripciones y potencia eléctrica en el Maule."""

import matplotlib.pyplot as plt


VERDE = "#007568"
NARANJA = "#C05A29"
TINTA = "#112F3C"


def numero(valor, decimales=0):
    """Escribe los miles con punto y los decimales con coma."""
    texto = f"{valor:,.{decimales}f}"
    # La X evita que el segundo cambio borre el primero.
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def preparar_ejes(ax, eje):
    """Deja una cuadrícula suave detrás de las barras."""
    ax.set_axisbelow(True)
    ax.grid(axis=eje, color="#DFE9E7")
    ax.tick_params(length=0, pad=7, colors=TINTA)
    for borde in ax.spines.values():
        borde.set_visible(False)


def anual(cuadro, campo, periodo):
    """Compara los años del período e incluye con cero los años sin registros."""
    inicio, fin = periodo
    anios = range(inicio, fin + 1)
    valores = cuadro[campo].reindex(anios, fill_value=0)
    color = VERDE
    decimales = 0
    if campo == "kw":
        color = NARANJA
        if valores.max() < 100:
            decimales = 1

    fig, ax = plt.subplots(figsize=(5.4, 3.1), layout="constrained")
    preparar_ejes(ax, "y")
    barras = ax.bar(valores.index.astype(str), valores, color=color, width=0.56)
    etiquetas = [numero(valor, decimales) for valor in valores]
    ax.bar_label(barras, labels=etiquetas, padding=5, color=TINTA, weight="bold")

    limite = valores.max() * 1.24
    ax.set_ylim(0, limite)
    if inicio == fin:
        ax.margins(x=0.7)
    ax.locator_params(axis="y", nbins=4, integer=(campo == "registros"))
    marcas = [valor for valor in ax.get_yticks() if valor <= limite]
    ax.set_yticks(marcas, [numero(marca, decimales) for marca in marcas])
    return fig


def territorial(cuadro, campo):
    """Muestra las comunas o provincias con el valor mayor arriba."""
    valores = cuadro[campo].sort_values(kind="stable")
    color = VERDE
    decimales = 0
    if campo == "kw":
        color = NARANJA
        decimales = 2

    alto = max(2, 0.48 * len(valores) + 0.45)
    fig, ax = plt.subplots(figsize=(9, alto), layout="constrained")
    preparar_ejes(ax, "x")
    barras = ax.barh(valores.index, valores, color=color, height=0.57)
    etiquetas = [numero(valor, decimales) for valor in valores]
    ax.bar_label(barras, labels=etiquetas, padding=6, color=TINTA, weight="bold")
    ax.set_xlim(0, valores.max() * 1.25)
    ax.xaxis.set_visible(False)
    return fig


def tamanos(cuadro):
    """Compara el porcentaje de inscripciones y de potencia en cada tramo."""
    fig, ax = plt.subplots(figsize=(9, 3.9), layout="constrained")
    preparar_ejes(ax, "x")
    posiciones = range(len(cuadro))

    # Separamos las dos barras de cada tramo para que no se superpongan.
    arriba = [i - 0.18 for i in posiciones]
    abajo = [i + 0.18 for i in posiciones]
    registros = ax.barh(arriba, cuadro["pct_n"], height=0.31, color=VERDE, label="Inscripciones")
    potencia = ax.barh(abajo, cuadro["pct_kw"], height=0.31, color=NARANJA, label="Potencia")

    textos_n = [numero(valor, 1) + " %" for valor in cuadro["pct_n"]]
    textos_kw = [numero(valor, 1) + " %" for valor in cuadro["pct_kw"]]
    ax.bar_label(registros, labels=textos_n, padding=5, color=TINTA, weight="bold")
    ax.bar_label(potencia, labels=textos_kw, padding=5, color=TINTA, weight="bold")

    ax.set_yticks(posiciones, [tramo + " kW" for tramo in cuadro.index])
    ax.invert_yaxis()
    mayor = max(cuadro["pct_n"].max(), cuadro["pct_kw"].max())
    marcas = range(0, 101, 20)
    ax.set_xticks(marcas, [f"{valor} %" for valor in marcas])
    ax.set_xlim(0, max(30, mayor * 1.16))
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1), ncol=2, frameon=False)
    return fig
