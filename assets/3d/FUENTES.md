# Fuentes del mapa 3D (todas de dominio público)

| Dato | Fuente | Licencia |
|---|---|---|
| Relieve de tierra | NASA/USGS SRTM y USGS GMTED2010 | Dominio público (Gobierno de EE. UU.) |
| Fondo del Pacífico | NOAA ETOPO1 | Dominio público (Gobierno de EE. UU.) |
| Cobertura del suelo (bosque, desierto, puna, hielo) | Natural Earth I, 1:10m (NE1_HR_LC), naturalearthdata.com | Dominio público |
| Frontera del Perú, ríos y lagos | Natural Earth 1:10m | Dominio público |

El relieve se descargó como mosaicos "terrarium" (zoom 8, 266 mosaicos) del registro Open Data de AWS (`elevation-tiles-prod`). Cada mosaico declara sus fuentes en la cabecera `x-amz-meta-x-imagery-sources`: en los 266 solo aparecen `srtm`, `gmted` y `etopo1`.

Los colores del terreno son propios: los datos dicen qué hay en cada lugar y `tools/mapa-3d/generar_terreno.py` lo pinta, con un sol cálido del oeste y sombras suaves. No es una foto satelital.
El relieve está exagerado unas 15 veces para que se lea en pantalla. Costa, Sierra y Selva son una guía visual, no un límite oficial.

- `terreno.webp` y `terreno-movil.webp`: color con luz. `alturas.webp`: relieve. `frontera.webp`: distancia a la frontera. `mascara.webp`: agua y bosque.
- `tools/mapa-3d/generar_curvas.py` hace las curvas grabadas de las tarjetas de Planes.
- Código 3D: three.js 0.188 (licencia MIT), guardado en `assets/js/vendor/three-qori.min.js`.
