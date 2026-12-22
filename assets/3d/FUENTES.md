# Fuentes del mapa 3D (todas de dominio público)

| Dato | Fuente | Licencia |
|---|---|---|
| Frontera del Perú, ríos y lagos | Natural Earth 1:10m, naturalearthdata.com | Dominio público |
| Relieve de tierra | NASA/USGS SRTM y USGS GMTED2010 | Dominio público (Gobierno de EE. UU.) |
| Fondo del Pacífico | NOAA ETOPO1 | Dominio público (Gobierno de EE. UU.) |

El relieve se descargó como mosaicos "terrarium" (zoom 7, 48 mosaicos) del registro Open Data de AWS (`elevation-tiles-prod`). Cada mosaico declara sus fuentes en la cabecera `x-amz-meta-x-imagery-sources`: en los 48 solo aparecen `srtm`, `gmted` y `etopo1`.

Las regiones Costa, Sierra y Selva se calcularon por altura y vertiente; son una guía visual, no un límite oficial.
El relieve está exagerado unas 23 veces para que se lea en pantalla.

Se generan con `tools/mapa-3d/generar_mapa.py` (modelo) y `tools/mapa-3d/generar_curvas.py` (curvas de las tarjetas).
Código 3D: three.js 0.188 (licencia MIT), guardado en `assets/js/vendor/three-qori.min.js`.
