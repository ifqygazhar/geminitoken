#!/system/bin/sh
_SELF="$(readlink -f -- "$0" 2>/dev/null || printf '%s' "$0")"
. "$(CDPATH= cd -- "$(dirname -- "$_SELF")" && pwd)/_termux_common.sh"
ensure_root_termux "$_SELF" "$@"

printf '%s\n' \
    "============================================" \
    "  Google AI Pro 5TB - tambah 6 bulan cadangan (ss-2026)" \
    "============================================"
run_ultra_termux --stack --plan pro6c "$@"
