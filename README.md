# Generación distribuida en el Maule

Integrantes: Jasson Barros Hernández, Javier Seit Godoy y Wladimir Aqueveque Hurtado.

Panel de Streamlit para comparar la cantidad de inscripciones TE4 y la potencia declarada en las 30 comunas de la Región del Maule entre 2021 y 2025.

## Uso

Con Python 3.12 o 3.11, instala las dependencias, comprueba la copia y abre el panel desde la carpeta del proyecto.

No uses Python 3.14: pandas 2.2.3 no se instala en esa versión.

```bash
python -m pip install -r requirements.txt
python comprobar.py
python -m streamlit run app.py
```

En Streamlit Community Cloud selecciona el archivo principal `app.py` y Python 3.12. El proyecto utiliza una API pública y funciona sin claves.

## Datos y fuente

La [Comisión Nacional de Energía](https://datos.gob.cl/dataset/netbilling) publicó el conjunto *Generación Distribuida, Netbilling* bajo licencia Creative Commons Atribución (CC BY). El respaldo de la [consulta regional](https://datos.gob.cl/api/3/action/datastore_search?resource_id=564d9030-c410-4633-b4d7-e67df8ca9d37&filters=%7B%22region%22%3A%22VII%22%7D&limit=5000&sort=_id+asc) corresponde al 17 de diciembre de 2026.

La aplicación excluye fechas inválidas, años fuera del período, comunas ajenas al Maule y potencias no positivas. Asigna las provincias según la [ficha de ODEPA](https://bibliotecadigital.odepa.gob.cl/server/api/core/bitstreams/cf0eadfe-7624-4475-9316-682040664414/content#page=15). La potencia se expresa en kW.

Con «Copia del informe» se obtienen 2.827 inscripciones y una potencia total de 44.288,94 kW. Si el portal actualiza los datos, la consulta en línea puede variar.
