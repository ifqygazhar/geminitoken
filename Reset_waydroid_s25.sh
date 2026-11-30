#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_waydroid_common.sh"

set_title "Reset Waydroid + Spoof Samsung Galaxy S25 Ultra"

START_UI="ask"
for arg in "$@"; do
    case "$arg" in
        --start) START_UI="yes" ;;
        --no-start) START_UI="no" ;;
        -h|--help)
            printf '%s\n' \
                "Pemakaian: ./Reset_waydroid_s25.sh [--start | --no-start]" \
                "  1. Reset data Waydroid (mempertahankan system/vendor/Magisk/libndk)" \
                "  2. Pasang spoof Samsung Galaxy S25 Ultra (SM-S938N / pa3q) ke post-fs-data.d"
            exit 0
            ;;
        *)
            printf '%s\n' "Opsi tidak dikenal: $arg" >&2
            exit 1
            ;;
    esac
done

printf '%s\n' \
    "============================================================" \
    "  Reset Waydroid + Pasang Spoof Galaxy S25 Ultra (SM-S938N)" \
    "============================================================"

"$SCRIPT_DIR/Reset_waydroid_data.sh"
"$SCRIPT_DIR/Spoof_s25_ultra.sh" --no-restart

if [ "$START_UI" = "yes" ]; then
    restart_waydroid_prompt yes
elif [ "$START_UI" = "ask" ]; then
    printf 'Jalankan waydroid show-full-ui sekarang? [y/N]: '
    IFS= read -r _ans || _ans=""
    case "$_ans" in
        y|Y|yes|YES)
            run_as_user waydroid show-full-ui >/dev/null 2>&1 &
            printf '%s\n' "   ✅ Waydroid sedang dijalankan. Cek identitas nanti dengan: adb shell getprop ro.product.model"
            ;;
        *)
            printf '%s\n' "   Jalankan nanti saat siap: waydroid show-full-ui"
            ;;
    esac
fi
