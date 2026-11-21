#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_common.sh"

set_title "Cek lingkungan"
printf '%s\n' \
    "============================================" \
    "  Cek emulator / frida / modul pembayaran" \
    "============================================"
exec "$PYTHON" ultra0.py --check "$@"
