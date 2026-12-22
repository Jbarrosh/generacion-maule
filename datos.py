"""Consulta, limpieza y análisis de las inscripciones del Maule."""

import json
import os

import pandas as pd
import requests


API = "https://datos.gob.cl/api/3/action/datastore_search"
RECURSO = "564d9030-c410-4633-b4d7-e67df8ca9d37"
FICHA = "https://datos.gob.cl/dataset/netbilling"
CARPETA = os.path.dirname(os.path.abspath(__file__))
RESPALDO = os.path.join(CARPETA, "datos", "maule_api.json")
INICIO = 2021
FIN = 2025

COMUNA_A_PROVINCIA = {
    "Cauquenes": "Cauquenes",
    "Chanco": "Cauquenes",
    "Pelluhue": "Cauquenes",
    "Curicó": "Curicó",
    "Hualañé": "Curicó",
    "Licantén": "Curicó",
    "Molina": "Curicó",
    "Rauco": "Curicó",
    "Romeral": "Curicó",
    "Sagrada Familia": "Curicó",
    "Teno": "Curicó",
    "Vichuquén": "Curicó",
    "Colbún": "Linares",
    "Linares": "Linares",
    "Longaví": "Linares",
    "Parral": "Linares",
    "Retiro": "Linares",
    "San Javier": "Linares",
    "Villa Alegre": "Linares",
    "Yerbas Buenas": "Linares",
    "Constitución": "Talca",
    "Curepto": "Talca",
    "Empedrado": "Talca",
    "Maule": "Talca",
    "Pelarco": "Talca",
    "Pencahue": "Talca",
    "Río Claro": "Talca",
    "San Clemente": "Talca",
    "San Rafael": "Talca",
    "Talca": "Talca",
}

TRAMOS = ["Hasta 3", "Más de 3 a 10", "Más de 10 a 30", "Más de 30 a 100", "Más de 100"]

TITULOS = {
    "_id": "ID",
    "fecha": "Fecha",
    "anio": "Año",
    "provincia": "Provincia",
    "comuna": "Comuna",
    "tecnologia": "Tecnología",
    "kw": "Potencia (kW)",
    "tramo": "Tramo (kW)",
}


def descargar():
    """Descarga en una sola consulta las inscripciones de la región VII."""
    url = API
    parametros = {
        "resource_id": RECURSO,
        "filters": json.dumps({"region": "VII"}, separators=(",", ":")),
        "limit": 5000,
        "sort": "_id asc",
    }
    r = requests.get(url, params=parametros, timeout=20)
    r.raise_for_status()
    respuesta = r.json()

    if respuesta.get("success") is not True:
        raise ValueError("La API indicó que la consulta falló.")

    resultado = respuesta["result"]
    filas = resultado["records"]
    total = resultado["total"]
    if len(filas) != total:
        raise ValueError(f"La API entregó {len(filas)} de {total} registros.")
    return filas


def leer_respaldo():
    """Lee las inscripciones guardadas junto al proyecto."""
    with open(RESPALDO, encoding="utf-8") as archivo:
        copia = json.load(archivo)
    return copia["result"]["records"]


def preparar(filas):
    """Aplica las cuatro exclusiones en orden y cuenta las filas de cada etapa."""
    tabla = pd.DataFrame(filas)
    control = {"Registros recibidos": len(tabla)}

    tabla["fecha"] = pd.to_datetime(tabla["fecha_ingreso"], format="%d/%m/%Y", errors="coerce")
    control["Fecha inválida"] = int(tabla["fecha"].isna().sum())
    tabla = tabla.dropna(subset=["fecha"]).copy()

    tabla["anio"] = tabla["fecha"].dt.year
    en_periodo = tabla["anio"].between(INICIO, FIN)
    control["Fuera de 2021–2025"] = int(len(tabla) - en_periodo.sum())
    tabla = tabla[en_periodo].copy()

    # Si la comuna no está en el diccionario, su provincia queda vacía.
    tabla["provincia"] = tabla["comuna"].map(COMUNA_A_PROVINCIA)
    control["Comuna fuera del catálogo regional"] = int(tabla["provincia"].isna().sum())
    tabla = tabla.dropna(subset=["provincia"]).copy()

    texto = tabla["potencia_kw"].astype(str).str.replace(",", ".", regex=False)
    tabla["kw"] = pd.to_numeric(texto, errors="coerce").astype(float)
    valida = (tabla["kw"] > 0) & (tabla["kw"] < float("inf"))
    control["Potencia nula, no válida o no positiva"] = int(len(tabla) - valida.sum())
    tabla = tabla[valida].copy()
    control["Registros analizados"] = len(tabla)

    if tabla.empty:
        raise ValueError("No se encontraron registros válidos en el período.")

    return ordenar_datos(tabla), control


def ordenar_datos(tabla):
    """Asigna los tramos de potencia y ordena las columnas y las filas."""
    tecnologias = tabla["tecnologia"].astype("string").str.strip()
    tabla["tecnologia"] = tecnologias.replace("", "Sin información")
    tabla["tecnologia"] = tabla["tecnologia"].fillna("Sin información")
    limites = [0, 3, 10, 30, 100, float("inf")]
    tabla["tramo"] = pd.cut(tabla["kw"], limites, labels=TRAMOS)
    tabla = tabla[list(TITULOS)].sort_values(["fecha", "_id"])
    return tabla.reset_index(drop=True)


def cargar(modo_api=True):
    """Usa la copia local si se elige esa opción o si falla la API."""
    aviso = ""
    if modo_api:
        try:
            filas = descargar()
            tabla, control = preparar(filas)
            return tabla, control, "API", aviso
        except requests.RequestException:
            aviso = "No se pudo conectar con la API. Se muestra la copia del informe."
        except (ValueError, KeyError, TypeError) as error:
            aviso = f"No se pudo validar la respuesta de la API. {error} Se muestra la copia del informe."

    tabla, control = preparar(leer_respaldo())
    return tabla, control, "Copia", aviso


def filtrar(tabla, periodo, provincia=None, comunas=None, tecnologia=None):
    """Selecciona los años y los filtros elegidos en la barra lateral."""
    inicio, fin = periodo
    seleccion = tabla[tabla["anio"].between(inicio, fin)]
    if provincia and provincia != "Todas":
        seleccion = seleccion[seleccion["provincia"] == provincia]
    if comunas:
        seleccion = seleccion[seleccion["comuna"].isin(comunas)]
    if tecnologia and tecnologia != "Todas":
        seleccion = seleccion[seleccion["tecnologia"] == tecnologia]
    return seleccion.copy()


def agrupar(tabla, campo):
    """Resume la potencia por grupo y calcula su participación en la selección."""
    if tabla.empty:
        raise ValueError("La selección está vacía.")
    grupos = tabla.groupby(campo, observed=True)["kw"]
    resumen = grupos.agg(registros="size", kw="sum", media="mean", mediana="median")
    resumen["pct_n"] = 100 * resumen["registros"] / len(tabla)
    resumen["pct_kw"] = 100 * resumen["kw"] / tabla["kw"].sum()
    return resumen


def exportar(tabla):
    """Genera un CSV con punto y coma, coma decimal y tildes compatibles con Excel."""
    salida = tabla.rename(columns=TITULOS)
    texto = salida.to_csv(index=False, sep=";", decimal=",", date_format="%Y-%m-%d")
    return texto.encode("utf-8-sig")
