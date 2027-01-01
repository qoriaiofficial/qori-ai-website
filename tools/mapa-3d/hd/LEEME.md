# Terreno en alta definición (assets/3d/hd)

Todo sale de datos reales y públicos (ver `assets/3d/FUENTES.md`). Los pasos se corren en orden, en una carpeta de trabajo vacía fuera del repo:

1. `1-baja.py`: relieve de la NASA (mosaicos "terrarium" zoom 10) en `t10/`.
2. En `jrc/`, los mosaicos de ocurrencia de agua `80W_0N`, `70W_0N`, `80W_10S` y `70W_10S` (Global Surface Water 2021); `2-agua.py <mosaico>` reduce cada uno.
3. En `ne/`, Natural Earth 1:10m: ríos, lagos y países.
4. `3-relieve.py`, `4-rios.py`, `5-color.py <datos de generar_terreno.py> <json> .`, `6-masc.py`, `7-luz.py`, `8-compone.py`.
5. `9-exporta.py <salida> 70 62`: las imágenes finales y su peso. Tope: 1.5 MB en computadora.

Necesita numpy, scipy, numba, scikit-image, pillow con AVIF, pyshp, shapely y tifffile con imagecodecs.
Quién las usa: `assets/js/mapa-hd.js`. Si se cambian las imágenes, subir su `?v=` allí.
