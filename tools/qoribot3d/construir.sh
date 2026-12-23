#!/bin/bash
# Construye qoribot.glb. Uso: construir.sh <malla_base.glb> <carpeta con los 4 renders> <carpeta de trabajo>
set -e
AQUI="$(cd "$(dirname "$0")" && pwd)"; export QB_BASE="$(realpath "$1")" QB_RENDERS="$(realpath "$2")/"; mkdir -p "$3"; cd "$3"
export PYTHONPATH="$AQUI"; PY="${PYTHON:-python3}"
for p in p0_base p1_cortar p2_piezas p3_junta p4_uv p5_pinta p6_rig revisa; do echo "== $p"; "$PY" "$AQUI/$p.py"; done
node "${QB_NODE:-$AQUI}/comprime.mjs" "$PWD/qoribot_raw.glb" "$PWD/qoribot.glb"
node "${QB_NODE:-$AQUI}/comprime.mjs" "$PWD/qoribot_raw.glb" "$PWD/qoribot-movil.glb" .45 movil
