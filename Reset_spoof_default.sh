#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_waydroid_common.sh"

set_title "Reset Spoof Perangkat ke Default Waydroid"

RESTART_MODE="ask"
for arg in "$@"; do
    case "$arg" in
        --restart) RESTART_MODE="yes" ;;
        --no-restart) RESTART_MODE="no" ;;
        -h|--help)
            printf '%s\n' \
                "Pemakaian: ./Reset_spoof_default.sh [--restart | --no-restart]" \
                "  Menghapus script spoof perangkat agar kembali ke default Waydroid."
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
    "  Kembalikan Identitas Perangkat ke Default Waydroid" \
    "============================================================" \
    "  Menghapus: $SPOOF_SCRIPT_PATH" \
    "============================================================" \
    ""

REMOVED=0
for f in "$SPOOF_SCRIPT_PATH" "$SPOOF_POST_FS_DIR/spoof.sh"; do
    if run_as_root test -e "$f"; then
        run_as_root rm -f -- "$f"
        printf '%s\n' "   ✅ Dihapus: $f"
        REMOVED=1
    fi
done

if [ "$REMOVED" -eq 0 ]; then
    printf '%s\n' "   ℹ️  Tidak ada script spoof yang aktif (sudah default)."
fi

restart_waydroid_prompt "$RESTART_MODE"
