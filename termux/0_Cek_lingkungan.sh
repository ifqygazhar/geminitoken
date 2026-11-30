#!/system/bin/sh
_SELF="$(readlink -f -- "$0" 2>/dev/null || printf '%s' "$0")"
. "$(CDPATH= cd -- "$(dirname -- "$_SELF")" && pwd)/_termux_common.sh"
ensure_root_termux "$_SELF" "$@"

printf '%s\n' \
    "============================================" \
    "  Cek lingkungan Android / Termux (tanpa Python)" \
    "============================================"
printf '   Perangkat : %s (%s) | ABI: %s\n' \
    "$(getprop ro.product.model 2>/dev/null || echo '?')" \
    "$(getprop ro.product.brand 2>/dev/null || echo '?')" \
    "$(getprop ro.product.cpu.abi 2>/dev/null || echo '?')"
printf '   Root      : %s\n' "$(id)"

ensure_network_clean
ensure_frida_inject
ensure_module_apk
ensure_vending_running

if pm path "$PKG" >/dev/null 2>&1; then
    printf '   ✅ Google One terpasang (%s)\n' "$PKG"
else
    printf '   ❌ Google One (%s) belum terpasang\n' "$PKG"
    exit 1
fi

printf '   ✅ Pengecekan lingkungan berhasil, siap digunakan dari Termux\n'
