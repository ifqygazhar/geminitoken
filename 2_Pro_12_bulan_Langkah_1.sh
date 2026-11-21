#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_common.sh"

set_title "Pro 12 bulan - langkah 1"
printf '%s\n' \
    "============================================" \
    "  Google AI Pro 5TB - 12 bulan gratis (langkah 1)" \
    "  Pastikan halaman pembayaran bertuliskan: uji coba gratis 12 bulan" \
    "  JANGAN konfirmasi jika tertulis 1 bulan atau ada nominal harga" \
    "============================================"
exec "$PYTHON" ultra0.py --account "current@device" --no-add --force --plan pro12 "$@"
