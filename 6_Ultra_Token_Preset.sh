#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_common.sh"

set_title "Ultra Token Preset (20TB / 30TB / YT)"

show_help() {
    printf '%s\n' \
        "Pemakaian:" \
        "  ./6_Ultra_Token_Preset.sh                       (menu interaktif)" \
        "  ./6_Ultra_Token_Preset.sh <preset> [opsi...]    (jalankan langsung)" \
        "" \
        "Daftar preset TOKENS/SKUS (token langsung):" \
        "   1. ultra20tb_12m    (g1.play.20tb)" \
        "   2. ultra20tb_6m     (g1.play.20tb)" \
        "   3. ultra20tb_3m     (g1.play.20tb)" \
        "   4. ultra20tb_1m     (g1.play.20tb)" \
        "   5. ultra30tb_12m    (g1.play.ai.pro)" \
        "   6. ultra30tb_6m     (g1.play.ai.pro)" \
        "   7. ultra30tb_3m     (g1.play.ai.pro)" \
        "   8. ultra30tb_1m     (g1.play.ai.pro)" \
        "   9. ultra20tb_1m_yt  (g1.play.20tb)" \
        "  10. ultra30tb_1m_yt  (g1.play.ai.pro)" \
        "  11. yt               (wajib tambah --sku <product_id>)" \
        "" \
        "Daftar preset Ultra Intro Price (dari proyek Gemini, bayar manual):" \
        "  12. ultra20_3m_90    (\$9.99 Ultra 5x 20TB 3 bulan)" \
        "  13. ultra20_3m_80    (\$19.99 Ultra 5x 20TB 3 bulan)" \
        "  14. ultra20_3m_75    (\$24.99 Ultra 5x 20TB 3 bulan)" \
        "  15. ultra_1m_90      (\$19.99 Ultra 20x 30TB 1 bulan)" \
        "  16. ultra_3m_90      (\$19.99 Ultra 20x 30TB 3 bulan)" \
        "  17. ultra_3m_80      (\$39.99 Ultra 20x 30TB 3 bulan)" \
        "  18. ultra_1m_75      (\$49.99 Ultra 20x 30TB 1 bulan)" \
        "  19. ultra_3m_75      (\$49.99 Ultra 20x 30TB 3 bulan)" \
        "  (Juga mendukung preset Pro/Plus/YT Gemini: pro_12m, pro_6m_ss, pro10_3m_85, plus_2tb_6m, helium_12m, dll.)" \
        "" \
        "Contoh:" \
        "  ./6_Ultra_Token_Preset.sh ultra20tb_12m" \
        "  ./6_Ultra_Token_Preset.sh ultra20_3m_90" \
        "  ./6_Ultra_Token_Preset.sh ultra20tb_6m --stack" \
        "  ./6_Ultra_Token_Preset.sh yt --sku com.google.android.youtube.pro"
}

if [ "$#" -gt 0 ]; then
    case "$1" in
        -h|--help|--list-presets)
            show_help
            exit 0
            ;;
        *)
            PRESET="$1"
            shift
            printf '%s\n' \
                "============================================" \
                "  Ultra Token Preset: $PRESET" \
                "============================================"
            exec "$PYTHON" ultra0.py --account "current@device" --no-add --force --plan "$PRESET" "$@"
            ;;
    esac
fi

printf '%s\n' \
    "============================================" \
    "  Google AI Ultra - Pilih Token Preset" \
    "============================================" \
    "   1) ultra20tb_12m    (g1.play.20tb)" \
    "   2) ultra20tb_6m     (g1.play.20tb)" \
    "   3) ultra20tb_3m     (g1.play.20tb)" \
    "   4) ultra20tb_1m     (g1.play.20tb)" \
    "   5) ultra30tb_12m    (g1.play.ai.pro)" \
    "   6) ultra30tb_6m     (g1.play.ai.pro)" \
    "   7) ultra30tb_3m     (g1.play.ai.pro)" \
    "   8) ultra30tb_1m     (g1.play.ai.pro)" \
    "   9) ultra20tb_1m_yt  (g1.play.20tb)" \
    "  10) ultra30tb_1m_yt  (g1.play.ai.pro)" \
    "  11) yt               (butuh SKU manual)" \
    "  --- Ultra Intro Price (Gemini, konfirmasi manual) ---" \
    "  12) ultra20_3m_90    (\$9.99  Ultra 5x 20TB - 3 bln)" \
    "  13) ultra20_3m_80    (\$19.99 Ultra 5x 20TB - 3 bln)" \
    "  14) ultra20_3m_75    (\$24.99 Ultra 5x 20TB - 3 bln)" \
    "  15) ultra_1m_90      (\$19.99 Ultra 20x 30TB - 1 bln)" \
    "  16) ultra_3m_90      (\$19.99 Ultra 20x 30TB - 3 bln)" \
    "  17) ultra_3m_80      (\$39.99 Ultra 20x 30TB - 3 bln)" \
    "  18) ultra_1m_75      (\$49.99 Ultra 20x 30TB - 1 bln)" \
    "  19) ultra_3m_75      (\$49.99 Ultra 20x 30TB - 3 bln)" \
    "  20) Lainnya          (ketik nama preset, mis. pro_6m_ss / pro10_3m_85)" \
    "============================================"

printf 'Pilih nomor preset [1-20]: '
IFS= read -r choice || exit 1
case "$choice" in
    1) PRESET="ultra20tb_12m" ;;
    2) PRESET="ultra20tb_6m" ;;
    3) PRESET="ultra20tb_3m" ;;
    4) PRESET="ultra20tb_1m" ;;
    5) PRESET="ultra30tb_12m" ;;
    6) PRESET="ultra30tb_6m" ;;
    7) PRESET="ultra30tb_3m" ;;
    8) PRESET="ultra30tb_1m" ;;
    9) PRESET="ultra20tb_1m_yt" ;;
    10) PRESET="ultra30tb_1m_yt" ;;
    11) PRESET="yt" ;;
    12) PRESET="ultra20_3m_90" ;;
    13) PRESET="ultra20_3m_80" ;;
    14) PRESET="ultra20_3m_75" ;;
    15) PRESET="ultra_1m_90" ;;
    16) PRESET="ultra_3m_90" ;;
    17) PRESET="ultra_3m_80" ;;
    18) PRESET="ultra_1m_75" ;;
    19) PRESET="ultra_3m_75" ;;
    20)
        printf 'Masukkan nama preset (mis. pro_6m_ss, pro10_3m_85, plus_2tb_6m): '
        IFS= read -r PRESET || exit 1
        [ -n "$PRESET" ] || { printf '%s\n' "Nama preset tidak boleh kosong." >&2; exit 1; }
        ;;
    *)
        printf '%s\n' "Pilihan tidak valid." >&2
        exit 1
        ;;
esac

SKU_OPT=""
if [ "$PRESET" = "yt" ]; then
    printf 'Masukkan SKU/productId untuk yt: '
    IFS= read -r SKU_OPT || exit 1
    if [ -z "$SKU_OPT" ]; then
        printf '%s\n' "SKU tidak boleh kosong untuk preset yt." >&2
        exit 1
    fi
fi

printf 'Mode: 1=Normal (baru), 2=Stack (--stack), 3=List offer (--list) [1]: '
IFS= read -r mode_choice || mode_choice="1"

set -- --account "current@device" --no-add --force --plan "$PRESET"
if [ -n "$SKU_OPT" ]; then
    set -- "$@" --sku "$SKU_OPT"
fi
case "$mode_choice" in
    2) set -- "$@" --stack ;;
    3) set -- "$@" --list ;;
esac

printf '%s\n' "Menjalankan: $PYTHON ultra0.py $*"
exec "$PYTHON" ultra0.py "$@"
