# Créditos y licencias

## QoriBot en 3D
- **Modelo original de QORI AI**, construido a partir de los renders propios de QoriBot (frente, espalda, lado y tres cuartos).
- Todas las piezas, texturas, relieves, esqueleto y animaciones se generan con los programas de `tools/qoribot3d/`. No usa mallas ni modelos de terceros.

## Mapa 3D, tipografías y código
- Datos del mapa: `assets/3d/FUENTES.md` (dominio público).
- Tipografías: `assets/fonts/LICENCIAS.md` (SIL Open Font License 1.1).
- three.js 0.188 (licencia MIT), con el lector de texturas Basis Universal (Apache 2.0) y meshoptimizer (MIT).

## Sonido opcional (assets/audio)

Música y efectos entregados por el equipo (Q) el 29 de diciembre de 2026, commit 7738d8a. Origen: ElevenLabs, con un plan de pago que cubre el uso comercial en línea. Confirmado por Prime el 31 de diciembre de 2026.
En el sitio están en AAC (.m4a): de la música, de 3:00, se usa un lazo de 76.8 s (48 compases, del segundo 7.1 al 83.9); a los efectos se les quitó el silencio y se les igualó el volumen. Los MP3 originales quedan en ese commit. Las cuatro voces de QoriBot (sfx-qoribot-1 a 4) llegaron el mismo día, commit 1422711, con el mismo tratamiento; qué voz suena en cada parada se elige en `_data/guia.yml`. A las voces 2 y 3 se les quitó el subgrave y se les dio presencia para que se oigan en el altavoz de un teléfono (`tools/sonido/voces.py`); tono y ritmo son los mismos.
