"""Panel interactivo de generación distribuida en la Región del Maule."""

import matplotlib.pyplot as plt
import streamlit as st

import datos
from graficos import anual, numero, tamanos, territorial


st.set_page_config(page_title="Energía en el Maule", page_icon="☀️", layout="wide")


@st.cache_data(ttl=3600)
def obtener(en_linea):
    """Conserva los datos una hora para evitar otra consulta al cambiar filtros."""
    return datos.cargar(en_linea)


def reiniciar():
    """Restablece los filtros y mantiene la fuente de datos seleccionada."""
    st.session_state["periodo"] = (datos.INICIO, datos.FIN)
    st.session_state["provincia"] = "Todas"
    st.session_state["comunas"] = []
    st.session_state["tecnologia"] = "Todas"
    st.session_state["zona"] = "Comuna"
    st.session_state["criterio"] = "Inscripciones"
    st.session_state["limite"] = 8


def borrar_comunas():
    """Quita las comunas elegidas al cambiar de provincia."""
    st.session_state["comunas"] = []


def elegir_fuente():
    """Permite consultar la API, actualizarla o elegir la copia local."""
    st.caption("DATOS ABIERTOS DE CHILE")
    st.header("Explorar el Maule")
    fuente = st.selectbox("Fuente de datos", ["Consultar API", "Copia del informe"])
    if fuente == "Consultar API" and st.button("Actualizar desde la API"):
        obtener.clear()

    try:
        base, control, origen, aviso = obtener(fuente == "Consultar API")
    except (OSError, ValueError, KeyError):
        st.error("No se pudo leer la base. Revisa la conexión y el archivo datos/maule_api.json.")
        st.stop()

    if aviso:
        st.warning(aviso)
    if origen == "API":
        st.caption("Fuente activa · API de datos.gob.cl")
    else:
        st.caption("Fuente activa · Copia del 17/12/2026")
    return base, control


def elegir_filtros(base):
    """Muestra las comunas de la provincia elegida y filtra las inscripciones."""
    if "periodo" not in st.session_state:
        st.session_state["periodo"] = (datos.INICIO, datos.FIN)
    periodo = st.slider("Años de ingreso", datos.INICIO, datos.FIN, key="periodo")
    provincias = sorted(base["provincia"].unique())
    provincia = st.selectbox("Provincia", ["Todas"] + provincias,
                             key="provincia", on_change=borrar_comunas)

    disponibles = base
    if provincia != "Todas":
        disponibles = base[base["provincia"] == provincia]
    opciones = sorted(disponibles["comuna"].unique())
    comunas = st.multiselect("Comunas", opciones, placeholder="Todas las comunas",
                             key="comunas", help="Puedes seleccionar más de una comuna.")

    tecnologias = sorted(base["tecnologia"].unique())
    tecnologia = st.selectbox("Tecnología", ["Todas"] + tecnologias, key="tecnologia")
    st.button("Restablecer filtros", on_click=reiniciar, type="primary")
    st.caption("La potencia se mide en kilovatios (kW). Cada fila corresponde a una inscripción.")
    st.write(f"[Ver fuente de la CNE]({datos.FICHA})")

    muestra = datos.filtrar(base, periodo, provincia, comunas, tecnologia)
    return muestra, periodo


def mostrar_cifras(muestra):
    """Presenta los cuatro indicadores de la selección actual."""
    primera, segunda, tercera, cuarta = st.columns(4)
    with primera:
        st.metric("Inscripciones", numero(len(muestra)))
    with segunda:
        st.metric("Potencia total", numero(muestra["kw"].sum(), 2) + " kW")
    with tercera:
        st.metric("Mediana por registro", numero(muestra["kw"].median(), 2) + " kW")
    with cuarta:
        st.metric("Comunas con datos", numero(muestra["comuna"].nunique()))


def mostrar_grafico(fig):
    """Muestra la figura y libera la memoria que usa Matplotlib."""
    st.pyplot(fig)
    plt.close(fig)


def tabla_resumen(cuadro, indice):
    """Muestra los resultados redondeados sin modificar los cálculos."""
    nombres = {
        "registros": "Inscripciones",
        "kw": "Potencia (kW)",
        "media": "Media (kW)",
        "mediana": "Mediana (kW)",
        "pct_n": "% de registros",
        "pct_kw": "% de kW",
    }
    tabla = cuadro.round(2).rename(columns=nombres)
    tabla.index.name = indice
    st.dataframe(tabla.reset_index(), hide_index=True, width="stretch")


def mostrar_variacion(serie, periodo):
    """Calcula el cambio porcentual entre los últimos dos años elegidos."""
    inicio, actual = periodo
    if inicio == actual:
        st.write("Amplía el período para comparar años consecutivos.")
        return

    anterior = actual - 1
    if anterior not in serie.index:
        st.write(f"En {anterior} no hubo registros en esta selección. No se calcula variación.")
        return

    ultimos = serie.reindex([anterior, actual], fill_value=0)
    registros = ultimos["registros"]
    potencia = ultimos["kw"]
    cambio_n = 100 * (registros[actual] / registros[anterior] - 1)
    cambio_kw = 100 * (potencia[actual] / potencia[anterior] - 1)
    st.write(f"**{actual} frente a {anterior}.** Variación de las inscripciones "
             f"**{numero(cambio_n, 1)} %** y de la potencia **{numero(cambio_kw, 1)} %**.")


def mostrar_evolucion(muestra, periodo):
    """Compara las inscripciones y la potencia de cada año."""
    serie = datos.agrupar(muestra, "anio")
    izquierda, derecha = st.columns(2)
    with izquierda:
        st.subheader("Inscripciones por año")
        mostrar_grafico(anual(serie, "registros", periodo))
    with derecha:
        st.subheader("Potencia inscrita por año (kW)")
        mostrar_grafico(anual(serie, "kw", periodo))

    mostrar_variacion(serie, periodo)
    st.caption("Los años sin registros se indican con cero en los gráficos.")
    with st.expander("Ver cifras anuales"):
        tabla_resumen(serie, "Año")


def mostrar_territorio(muestra):
    """Ordena las comunas o provincias por inscripciones o potencia."""
    izquierda, derecha = st.columns([1, 2])
    zona = izquierda.radio("Comparar por", ["Comuna", "Provincia"], horizontal=True, key="zona")
    criterio = derecha.radio("Ordenar por", ["Inscripciones", "Potencia (kW)"],
                             horizontal=True, key="criterio")
    campo = "registros"
    if criterio == "Potencia (kW)":
        campo = "kw"

    resumen = datos.agrupar(muestra, zona.lower())
    resumen = resumen.sort_values(campo, ascending=False, kind="stable")
    cantidad = len(resumen)
    if cantidad > 5:
        if "limite" not in st.session_state or st.session_state["limite"] > cantidad:
            st.session_state["limite"] = min(8, cantidad)
        cantidad = st.slider("Territorios visibles", 5, min(10, cantidad), key="limite")

    st.subheader(f"{criterio} por {zona.lower()}")
    mostrar_grafico(territorial(resumen.head(cantidad), campo))
    st.caption("La tabla incluye todos los territorios con registros dentro de la selección.")
    tabla_resumen(resumen, zona)


def mostrar_tamano(muestra):
    """Compara los tramos y destaca las inscripciones de más de 100 kW."""
    st.subheader("Participación según potencia de cada inscripción")
    tramos = datos.agrupar(muestra, "tramo")
    mostrar_grafico(tamanos(tramos))

    grandes = muestra[muestra["kw"] > 100]
    porcentaje_n = 100 * len(grandes) / len(muestra)
    porcentaje_kw = 100 * grandes["kw"].sum() / muestra["kw"].sum()
    st.write(f"**Más de 100 kW.** {numero(len(grandes))} inscripciones representan el "
             f"**{numero(porcentaje_n, 1)} %** de los registros y el "
             f"**{numero(porcentaje_kw, 1)} %** de la potencia seleccionada.")
    st.caption("Cada tramo incluye su límite superior. Los porcentajes se calculan "
               "por separado para el número de registros y la suma de kW.")
    tabla_resumen(tramos, "Tramo (kW)")


def mostrar_descarga(muestra, control, anios):
    """Permite revisar y descargar las filas seleccionadas."""
    st.subheader("Inscripciones de la selección")
    nombre = "maule_" + anios.replace("–", "_") + ".csv"
    st.download_button("Descargar selección en CSV", datos.exportar(muestra),
                       file_name=nombre, mime="text/csv", type="primary", on_click="ignore")

    vista = muestra.copy()
    vista["fecha"] = vista["fecha"].dt.strftime("%d/%m/%Y")
    vista = vista.rename(columns=datos.TITULOS)
    st.dataframe(vista, hide_index=True, width="stretch", height=330)

    with st.expander("Origen y limpieza de la base regional"):
        st.write("Balance antes de aplicar los filtros del panel. Las exclusiones se realizan en orden.")
        for concepto, cantidad in control.items():
            st.write(f"{concepto} · **{numero(cantidad)}**")
        st.write(f"[Recurso Netbilling]({datos.FICHA}) de la Comisión Nacional de Energía. "
                 "El archivo de respaldo conserva la respuesta JSON del 17/12/2026.")
        st.code(datos.RECURSO, language=None)


# ---------------------------------------------------------------
# Programa principal
# 1) Barra lateral: fuente de datos y filtros.
# 2) Título y cuatro indicadores de la selección.
# 3) Pestañas Evolución, Territorio, Tamaño y Descarga.
# ---------------------------------------------------------------
with st.sidebar:
    base, control = elegir_fuente()
    muestra, periodo = elegir_filtros(base)

inicio, fin = periodo
anios = str(inicio)
if inicio != fin:
    anios = f"{inicio}–{fin}"

# Texto del período para el subtítulo y el nombre del CSV.
st.title("Generación distribuida")
st.caption(f"Región del Maule · {anios} · Inscripciones y potencia eléctrica declarada ante la SEC")

if muestra.empty:
    st.info("No hay inscripciones para estos filtros. Amplía el período, cambia la tecnología "
            "o usa «Restablecer filtros» en el panel lateral.")
    st.stop()

mostrar_cifras(muestra)
# Cada pestaña llama a su propia función.
evolucion, territorio, tamano, descarga = st.tabs(["Evolución", "Territorio", "Tamaño", "Descarga"])

with evolucion:
    mostrar_evolucion(muestra, periodo)
with territorio:
    mostrar_territorio(muestra)
with tamano:
    mostrar_tamano(muestra)
with descarga:
    mostrar_descarga(muestra, control, anios)

st.divider()
st.caption("Fuente · Comisión Nacional de Energía, Netbilling (TE4). La potencia inscrita en kW "
           "no indica la energía generada en kWh ni el número de hogares.")
