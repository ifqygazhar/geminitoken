#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_common.sh"

set_title "Pro 3 bulan Token Xiaomi (g1.2tb.ai.3months_eft.2)"

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
    printf '%s\n' \
        "Pemakaian:" \
        "  ./8_Pro_3_bulan_Token_Xiaomi.sh [opsi...]" \
        "" \
        "Preset:" \
        "  plan : pro_3m_eft2" \
        "  sku  : g1.2tb.ai.3months_eft.2" \
        "" \
        "Contoh:" \
        "  ./8_Pro_3_bulan_Token_Xiaomi.sh" \
        "  ./8_Pro_3_bulan_Token_Xiaomi.sh --list" \
        "  ./8_Pro_3_bulan_Token_Xiaomi.sh --stack" \
        "  ./8_Pro_3_bulan_Token_Xiaomi.sh --addon yt_1m"
    exit 0
fi

printf '%s\n' \
    "============================================" \
    "  Google AI Pro - 3 bulan (Token 3.txt)" \
    "  SKU: g1.2tb.ai.3months_eft.2 (pro_3m_eft2)" \
    "  Pastikan halaman pembayaran bertuliskan gratis / 0" \
    "============================================"
exec "$PYTHON" ultra0.py --account "current@device" --no-add --force --plan pro_3m_eft2 "$@"
