#!/system/bin/sh
_SELF="$(readlink -f -- "$0" 2>/dev/null || printf '%s' "$0")"
. "$(CDPATH= cd -- "$(dirname -- "$_SELF")" && pwd)/_termux_common.sh"
ensure_root_termux "$_SELF" "$@"

printf '%s\n' \
    "============================================" \
    "  Google AI Pro 5TB - tambah 6 bulan (langkah 2)" \
    "  Total akan menjadi 18 bulan" \
    "  Pastikan halaman pembayaran bertuliskan: hari ini 0 dan tanggal mundur" \
    "============================================"
run_ultra_termux --stack --plan pro6 "$@"
