#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_common.sh"

set_title "Google One Plus / Helium / YouTube Add-on & Pro"

show_help() {
    printf '%s\n' \
        "Pemakaian:" \
        "  ./7_Plus_Helium_YT_Addon.sh                       (menu interaktif)" \
        "  ./7_Plus_Helium_YT_Addon.sh <preset> [opsi...]    (jalankan langsung)" \
        "" \
        "Google One Plus / Helium (400GB):" \
        "   1. helium_12m    (g1.play.helium / eft-12mo   - Gratis 12 bulan)" \
        "   2. helium_6m     (g1.play.helium / eft-6mo    - Gratis 6 bulan)" \
        "   3. helium_3m     (g1.play.helium / eft-3mo    - Gratis 3 bulan)" \
        "   4. helium_1m     (g1.play.helium / eft-1mo    - Gratis 1 bulan)" \
        "   5. helium_3m_75  (g1.helium.3months_ip_75p.acq - \$1.29 / 3 bulan)" \
        "" \
        "Google One Plus (2TB):" \
        "   6. plus_6m       (g1.2tb.subs_variant / 6months-eft - Gratis 6 bulan)" \
        "   7. plus_3m       (g1.2tb.subs_variant / 3months-eft - Gratis 3 bulan)" \
        "   8. plus_2tb_6m   (g1.2tb.6months_eft / freetrial    - Gratis 6 bulan)" \
        "   9. plus_2tb_85   (g1.2tb.3months_ip_85p.acq         - \$1.49 / 3 bulan)" \
        "" \
        "YouTube Premium Add-on (bisa mandiri atau gabung --addon):" \
        "  10. yt_1m         (g1.youtube_premium_individual_add_on - Gratis 1 bulan)" \
        "  11. yt_family     (g1.youtube_premium_family_add_on     - Gratis 1 bulan)" \
        "  12. yt_lite       (g1.youtube_premium_lite_add_on       - Gratis 1 bulan)" \
        "" \
        "Pro & Pro 10TB Tambahan (dari proyek Gemini):" \
        "  13. pro_12m       (g1.2tb.ai.subs_variant / 12months-eft)" \
        "  14. pro_6m        (g1.2tb.ai.subs_variant / 6months-eft)" \
        "  15. pro_6m_2      (g1.2tb.ai.subs_variant / 6months-eft-2)" \
        "  16. pro_6m_ss     (g1.2tb.ai.subs_variant / 6months-eft-ss-2026)" \
        "  17. pro_play_3m   (g1.play.2tb.ai / eft-3mo)" \
        "  18. pro_3m_75     (g1.2tb.ai.3months_ip_75p.acq - \$4.99 / 3 bulan)" \
        "  19. pro10_1m_90   (g1.10tb.1month_ip_90p        - \$4.99 / 1 bulan)" \
        "  20. pro10_3m_85   (g1.10tb.3months_ip_85p       - \$7.49 / 3 bulan)" \
        "" \
        "Contoh:" \
        "  ./7_Plus_Helium_YT_Addon.sh helium_12m --list" \
        "  ./7_Plus_Helium_YT_Addon.sh plus_2tb_6m --addon yt_1m" \
        "  ./7_Plus_Helium_YT_Addon.sh pro_6m_ss --stack"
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
                "  Plus / Helium / YT / Pro Preset: $PRESET" \
                "============================================"
            exec "$PYTHON" ultra0.py --account "current@device" --no-add --force --plan "$PRESET" "$@"
            ;;
    esac
fi

printf '%s\n' \
    "============================================" \
    "  Google One Plus / Helium / YouTube / Pro" \
    "============================================" \
    "  --- Google One Plus / Helium (400GB) ---" \
    "   1) helium_12m    (Gratis 12 bulan)" \
    "   2) helium_6m     (Gratis 6 bulan)" \
    "   3) helium_3m     (Gratis 3 bulan)" \
    "   4) helium_1m     (Gratis 1 bulan)" \
    "   5) helium_3m_75  (\$1.29 / 3 bulan - intro)" \
    "  --- Google One Plus (2TB) ---" \
    "   6) plus_6m       (Gratis 6 bulan)" \
    "   7) plus_3m       (Gratis 3 bulan)" \
    "   8) plus_2tb_6m   (Gratis 6 bulan - freetrial)" \
    "   9) plus_2tb_85   (\$1.49 / 3 bulan - intro)" \
    "  --- YouTube Premium Add-on ---" \
    "  10) yt_1m         (Individual gratis 1 bulan)" \
    "  11) yt_family     (Family gratis 1 bulan)" \
    "  12) yt_lite       (Lite gratis 1 bulan)" \
    "  --- Pro & Pro 10TB Tambahan ---" \
    "  13) pro_12m       (Pro 5TB gratis 12 bulan)" \
    "  14) pro_6m        (Pro 5TB gratis 6 bulan)" \
    "  15) pro_6m_2      (Pro 5TB gratis 6 bulan tier 2)" \
    "  16) pro_6m_ss     (Pro 5TB gratis 6 bulan SS 2026)" \
    "  17) pro_play_3m   (Pro 5TB gratis 3 bulan)" \
    "  18) pro_3m_75     (\$4.99 Pro 5TB 3 bulan - intro)" \
    "  19) pro10_1m_90   (\$4.99 Pro 10TB 1 bulan - intro)" \
    "  20) pro10_3m_85   (\$7.49 Pro 10TB 3 bulan - intro)" \
    "============================================"

printf 'Pilih nomor preset [1-20]: '
IFS= read -r choice || exit 1
case "$choice" in
    1) PRESET="helium_12m" ;;
    2) PRESET="helium_6m" ;;
    3) PRESET="helium_3m" ;;
    4) PRESET="helium_1m" ;;
    5) PRESET="helium_3m_75" ;;
    6) PRESET="plus_6m" ;;
    7) PRESET="plus_3m" ;;
    8) PRESET="plus_2tb_6m" ;;
    9) PRESET="plus_2tb_85" ;;
    10) PRESET="yt_1m" ;;
    11) PRESET="yt_family" ;;
    12) PRESET="yt_lite" ;;
    13) PRESET="pro_12m" ;;
    14) PRESET="pro_6m" ;;
    15) PRESET="pro_6m_2" ;;
    16) PRESET="pro_6m_ss" ;;
    17) PRESET="pro_play_3m" ;;
    18) PRESET="pro_3m_75" ;;
    19) PRESET="pro10_1m_90" ;;
    20) PRESET="pro10_3m_85" ;;
    *)
        printf '%s\n' "Pilihan tidak valid." >&2
        exit 1
        ;;
esac

ADDON_OPT=""
case "$PRESET" in
    yt_*) ;;
    *)
        printf 'Tambahkan YouTube Add-on? [0=Tidak, 1=yt_1m, 2=yt_family, 3=yt_lite] [0]: '
        IFS= read -r addon_choice || addon_choice="0"
        case "$addon_choice" in
            1) ADDON_OPT="yt_1m" ;;
            2) ADDON_OPT="yt_family" ;;
            3) ADDON_OPT="yt_lite" ;;
        esac
        ;;
esac

printf 'Mode: 1=Normal (baru), 2=Stack (--stack), 3=List offer (--list) [1]: '
IFS= read -r mode_choice || mode_choice="1"

set -- --account "current@device" --no-add --force --plan "$PRESET"
if [ -n "$ADDON_OPT" ]; then
    set -- "$@" --addon "$ADDON_OPT"
fi
case "$mode_choice" in
    2) set -- "$@" --stack ;;
    3) set -- "$@" --list ;;
esac

printf '%s\n' "Menjalankan: $PYTHON ultra0.py $*"
exec "$PYTHON" ultra0.py "$@"
