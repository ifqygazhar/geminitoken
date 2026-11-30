#!/system/bin/sh
_SELF="$(readlink -f -- "$0" 2>/dev/null || printf '%s' "$0")"
. "$(CDPATH= cd -- "$(dirname -- "$_SELF")" && pwd)/_termux_common.sh"
ensure_root_termux "$_SELF" "$@"

printf '%s\n' \
    "============================================" \
    "  Google AI Pro 5TB - 12 bulan gratis (langkah 1)" \
    "  Pastikan halaman pembayaran bertuliskan: uji coba gratis 12 bulan" \
    "  JANGAN konfirmasi jika tertulis 1 bulan atau ada nominal harga" \
    "============================================"
run_ultra_termux --plan pro12 "$@"
