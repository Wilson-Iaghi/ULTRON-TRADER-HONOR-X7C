#!/usr/bin/env bash
set -euo pipefail
# Uso: ./build_apk_linux.sh [debug|release]
# release = não-debug (debuggable=false); exige keystore configurada
# no buildozer.spec (android.release_keystore etc.) para assinar.
# Sem keystore, o build local continua debug e o APK NÃO deve ser
# distribuído como final. allow_backup=False já está no spec.
MODE="${1:-debug}"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip setuptools wheel
python -m pip install buildozer cython
buildozer android "$MODE"
echo "APK ($MODE) gerado em: bin/"
