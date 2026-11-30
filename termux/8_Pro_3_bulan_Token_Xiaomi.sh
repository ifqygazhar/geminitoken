#!/system/bin/sh
_SELF="$(readlink -f -- "$0" 2>/dev/null || printf '%s' "$0")"
. "$(CDPATH= cd -- "$(dirname -- "$_SELF")" && pwd)/_termux_common.sh"
ensure_root_termux "$_SELF" "$@"

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    printf '%s\n' \
        "Pemakaian (Termux Android tanpa Python):" \
        "  sh 8_Pro_3_bulan_Token_Xiaomi.sh [opsi...]" \
        "" \
        "Preset:" \
        "  plan : pro_3m_eft2" \
        "  sku  : g1.2tb.ai.3months_eft.2" \
        "" \
        "Contoh:" \
        "  sh 8_Pro_3_bulan_Token_Xiaomi.sh" \
        "  sh 8_Pro_3_bulan_Token_Xiaomi.sh --list" \
        "  sh 8_Pro_3_bulan_Token_Xiaomi.sh --stack" \
        "  sh 8_Pro_3_bulan_Token_Xiaomi.sh --addon yt_1m"
    exit 0
fi

printf '%s\n' \
    "============================================" \
    "  Google AI Pro - 3 bulan (Token 3.txt)" \
    "  SKU: g1.2tb.ai.3months_eft.2 (pro_3m_eft2)" \
    "  Pastikan halaman pembayaran bertuliskan gratis / 0" \
    "============================================"
run_ultra_termux --plan pro_3m_eft2 "$@"
