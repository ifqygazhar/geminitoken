#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_common.sh"

set_title "Lihat daftar offer (tidak membeli)"
printf '%s\n' \
    "============================================" \
    "  Lihat semua offer Pro 5TB (TIDAK membeli)" \
    "============================================"
exec "$PYTHON" ultra0.py --account "current@device" --no-add --force --list --plan pro12 "$@"
