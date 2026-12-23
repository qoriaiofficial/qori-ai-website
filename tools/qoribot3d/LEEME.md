# QoriBot en 3D (versión 2)

Modelo original: cada pieza se construye por programa con las medidas tomadas de los 4 renders de Prime. Los resultados van a `assets/3d/qoribot.glb` (escritorio, texturas 2K en KTX2) y `assets/3d/qoribot-movil.glb` (teléfono, texturas en WebP). Si cambian, sube `V` en `assets/js/qoribot-3d.js`.

En la página: `assets/js/guia.js` decide dónde está y qué hace; `assets/js/qoribot-3d.js` tiene su luz, sus movimientos y el cristal dorado. Para revisar: `/?mapa=3d` (fuerza el 3D) y `/?mapa=foto` (imagen fija).

```bash
pip install numpy scipy numba trimesh embreex manifold3d xatlas triangle shapely opencv-python-headless
```

```bash
npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer sharp ktx2-encoder
```

```bash
./construir.sh carpeta_de_trabajo
```

| Archivo | Qué hace |
|---|---|
| `m1_piezas.py` | 99 piezas propias: placas con canto biselado, torso con peto, abdomen y costillas apiladas, casco, manos de 3 dedos y 1 pulgar, capa, mochila, brújula, botas. Unidad: 1 píxel de los renders |
| `m2_uv.py` | Reparte la textura de 2048; las piezas repetidas o en espejo comparten su trozo |
| `m3_pinta.py` | Color, relieve (mapa de normales), brillo, metal, luz propia y oclusión |
| `m4_rig.py` | Esqueleto (65 huesos), animaciones `quieto`, `saluda`, `camina`, `habla`, `senala` y GLB |
| `revisa.py` | Mide pies en el suelo, bucles sin salto y dedos por mano |
| `ktx2.mjs`, `comprime.mjs` | Texturas KTX2 y malla comprimida: versión de escritorio y versión ligera |

## La cara no se apaga nunca

Regla de Prime: los dos ojos y la sonrisa se ven completos y con brillo pleno en cada cuadro, en escritorio y en teléfono.

- Ojos y boca son una pieza aparte (`Cara`): color puro, sin textura ni luces. No entran en el recorte de caras ocultas (`m4_rig.py`).
- `assets/js/qoribot-3d.js` los dibuja al final, encima del visor, sin prueba de profundidad. No hay parpadeo.
- La cabeza tiene un tope de giro (`tope`): camine, señale o mire a un lado, los dos ojos quedan a la vista.
- `assets/js/guia.js` no lo desvanece al entrar ni al salir: cruza caminando el borde de la pantalla.
- El menú de arriba es opaco, para que la cara no se vea apagada detrás de él.
