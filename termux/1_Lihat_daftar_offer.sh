#!/system/bin/sh
_SELF="$(readlink -f -- "$0" 2>/dev/null || printf '%s' "$0")"
. "$(CDPATH= cd -- "$(dirname -- "$_SELF")" && pwd)/_termux_common.sh"
ensure_root_termux "$_SELF" "$@"

printf '%s\n' \
    "============================================" \
    "  Lihat semua offer Pro 5TB (TIDAK membeli)" \
    "============================================"
run_ultra_termux --list --plan pro12 "$@"
