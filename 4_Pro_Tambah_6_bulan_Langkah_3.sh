#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_common.sh"

set_title "Pro +6 bulan - langkah 3"
printf '%s\n' \
    "============================================" \
    "  Google AI Pro 5TB - tambah 6 bulan (langkah 3)" \
    "  Total akan menjadi 24 bulan" \
    "============================================"
exec "$PYTHON" ultra0.py --account "current@device" --no-add --force --stack --plan pro6b "$@"
