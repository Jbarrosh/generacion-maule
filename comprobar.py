"""Comprueba los resultados del informe a partir de la copia local."""

import datos


def comprobar():
    """Compara las cifras calculadas con las que revisamos para el informe."""
    tabla, control = datos.preparar(datos.leer_respaldo())
    for concepto, cantidad in control.items():
        print(concepto, cantidad)
    assert control["Registros recibidos"] == 3605
    assert control["Fecha inválida"] == 0
    assert control["Fuera de 2021–2025"] == 772
    assert control["Comuna fuera del catálogo regional"] == 4
    assert control["Potencia nula, no válida o no positiva"] == 2
    assert control["Registros analizados"] == 2827

    total = round(tabla["kw"].sum(), 2)
    mediana = tabla["kw"].median()
    print("Potencia total (kW)", total)
    print("Mediana (kW)", mediana)
    assert total == 44288.94
    assert mediana == 2.03

    anuales = datos.agrupar(tabla, "anio")
    cantidades = anuales["registros"].tolist()
    print("Inscripciones de 2021 a 2025", cantidades)
    assert cantidades == [387, 748, 561, 345, 786]

    comprobar_territorios(tabla)
    comprobar_tamanos(tabla)
    print("Todo OK")


def comprobar_territorios(tabla):
    """Revisa las provincias, las comunas y el filtro de Talca en 2025."""
    comunas = datos.agrupar(tabla, "comuna")
    provincias = datos.agrupar(tabla, "provincia")
    lider = provincias["kw"].idxmax()
    print("Comunas", len(comunas), "| Provincias", len(provincias))
    print("Provincia con mayor potencia", lider)
    assert len(comunas) == 30
    assert len(provincias) == 4
    assert lider == "Linares"
    assert provincias.loc["Talca", "registros"] == 1194

    talca = datos.filtrar(tabla, (2021, 2025), "Talca", ["Talca"])
    curico = round(comunas.loc["Curicó", "kw"], 2)
    print("Inscripciones en la comuna de Talca", len(talca))
    print("Potencia de la comuna de Curicó (kW)", curico)
    assert len(talca) == 775
    assert curico == 5131.74

    ultimo = datos.filtrar(talca, (2025, 2025))
    potencia = round(ultimo["kw"].sum(), 2)
    print("Talca en 2025", len(ultimo), "inscripciones y", potencia, "kW")
    assert len(ultimo) == 201
    assert potencia == 2054.10


def comprobar_tamanos(tabla):
    """Revisa el tramo de más de 100 kW y una selección sin resultados."""
    tramos = datos.agrupar(tabla, "tramo")
    grandes = tramos.loc["Más de 100"]
    porcentaje_n = round(grandes["pct_n"], 1)
    porcentaje_kw = round(grandes["pct_kw"], 1)
    print("Inscripciones de más de 100 kW", int(grandes["registros"]))
    print("Porcentaje de registros", porcentaje_n, "| Porcentaje de potencia", porcentaje_kw)
    assert grandes["registros"] == 115
    assert porcentaje_n == 4.1
    assert porcentaje_kw == 61.4

    hidraulica = datos.filtrar(tabla, (2024, 2025), tecnologia="Hidráulica")
    assert hidraulica.empty


comprobar()
