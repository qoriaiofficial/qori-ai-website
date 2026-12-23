# QoriBot en 3D

Convierte la malla base (Hunyuan3D-2) y los 4 renders de Prime en `qoribot.glb`: modelo pintado, con esqueleto y 5 animaciones. **Todavía no está en el sitio**: espera la aprobación de Prime. Los `.glb` y los renders no se guardan en este repositorio (es público).

```bash
pip install bpy trimesh embreex manifold3d xatlas numba scipy opencv-python-headless pillow
```

```bash
npm i @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer sharp
```

```bash
./construir.sh malla_base.glb carpeta_renders carpeta_trabajo
```

La carpeta de renders lleva `1.webp` (tres cuartos), `2.png` (lado), `3.webp` (espalda) y `4.webp` (frente).

| Paso | Qué hace |
|---|---|
| `p1_cortar.py` | Suaviza la malla y la corta en piezas de robot |
| `p2_piezas.py` | Piezas nuevas según los renders: capa, borlas, mochila, manos (3 dedos y 1 pulgar), plumas, asa, brújula, brazos y muslos |
| `p3_junta.py`, `p4_uv.py` | Aligera, junta, crea ojos y boca y reparte la textura |
| `p5_pinta.py` | Pinta con detalles tomados de los renders |
| `p6_rig.py` | Esqueleto (65 huesos) y animaciones: `quieto`, `saluda`, `camina`, `habla`, `senala` |
| `revisa.py` | Mide pies en el suelo, bucles sin salto y dedos por mano |
| `comprime.mjs` | Versión normal y versión ligera para teléfono |
