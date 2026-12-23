#!/bin/bash
# Construye qoribot.glb (escritorio) y qoribot-movil.glb (teléfono). Uso: construir.sh <carpeta de trabajo>
set -e
AQUI="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$1"; cd "$1"; W="$PWD"; export PYTHONPATH="$AQUI"; PY="${PYTHON:-python3}"; N="${QB_NODE:-$AQUI}"
for p in m1_piezas m2_uv m3_pinta m4_rig revisa; do echo "== $p"; "$PY" -W ignore "$AQUI/$p.py"; done
B='"generateMipmap":true,"compressionLevel":2,"isUASTC":false'; S='"isPerceptual":true,"isSetKTX2SRGBTransferFunc":true'; L='"isPerceptual":false,"isSetKTX2SRGBTransferFunc":false'
k(){ node "$N/ktx2.mjs" "$W/t_$1.png" "$2" "{$B,$3}" "$W/$4.ktx2" | grep KB; }
k color 2048 "$S,\"qualityLevel\":170" color & k normal 2048 "$L,\"isNormalMap\":true,\"qualityLevel\":235" normal &
(k orm 1024 "$L,\"qualityLevel\":110" orm; k emi 1024 "$S,\"qualityLevel\":128" emi; k orm 512 "$L,\"qualityLevel\":110" orm-movil; k emi 512 "$S,\"qualityLevel\":128" emi-movil) &
(k color 1024 "$S,\"qualityLevel\":128" color-movil; k normal 1024 "$L,\"isNormalMap\":true,\"qualityLevel\":170" normal-movil) & wait
node "$N/comprime.mjs" "$W/qoribot_raw.glb" "$W/qoribot.glb" .615 "$W" | grep KB; node "$N/comprime.mjs" "$W/qoribot_raw.glb" "$W/qoribot-movil.glb" .36 "$W" -movil | grep KB
