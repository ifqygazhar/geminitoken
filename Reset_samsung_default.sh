#!/system/bin/sh
# Kembalikan Identitas HP Samsung ke Default (via Termux / ADB)
# Membalikkan perubahan dari Reset_samsung_identitas.sh:
#   1. Hapus spoof Xiaomi (/data/adb/post-fs-data.d/spoof_device.sh)
#   2. Hapus hook pending & jadwalkan restore SSAID dari backup (jika ada)
#   3. Opsional: kembalikan custom.pif.prop.bak (--restore-pif) / clear Play cache (--clear-google)

set -u

AUTO_YES=0
SKIP_SSAID=0
RESTORE_PIF=0
CLEAR_GOOGLE=0
REBOOT_MODE="ask"

show_help() {
    cat <<'EOF'
Pemakaian: sh Reset_samsung_default.sh [opsi]

Opsi:
  -y, --yes           Lewati konfirmasi awal
      --skip-ssaid    Jangan kembalikan backup SSAID (/data/adb/settings_ssaid.xml.bak)
      --restore-pif   Kembalikan PlayIntegrityFix custom.pif.prop.bak (jika ada)
      --clear-google  Clear data Play Store & Google One agar cache ikut segar
      --reboot        Otomatis reboot setelah selesai
      --no-reboot     Jangan tanya / jangan reboot setelah selesai
  -h, --help          Tampilkan bantuan ini

Jalankan di Termux pada HP Samsung:
  ./Reset_samsung_default.sh
EOF
}

for arg in "$@"; do
    case "$arg" in
        -y|--yes) AUTO_YES=1 ;;
        --skip-ssaid) SKIP_SSAID=1 ;;
        --restore-pif) RESTORE_PIF=1 ;;
        --clear-google) CLEAR_GOOGLE=1 ;;
        --reboot) REBOOT_MODE="yes" ;;
        --no-reboot) REBOOT_MODE="no" ;;
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            printf 'Opsi tidak dikenal: %s\n' "$arg" >&2
            show_help >&2
            exit 1
            ;;
    esac
done

# Auto-elevasi ke root jika dijalankan dari shell Termux biasa
if [ "$(id -u)" -ne 0 ]; then
    SCRIPT_PATH="$(readlink -f -- "$0" 2>/dev/null || printf '%s' "$0")"
    if ! command -v su >/dev/null 2>&1; then
        printf 'Error: akses root (su) tidak ditemukan.\n' >&2
        exit 1
    fi
    REBUILD_ARGS=""
    for arg in "$@"; do
        case "$arg" in
            -y|--yes|--skip-ssaid|--restore-pif|--clear-google|--reboot|--no-reboot|-h|--help)
                REBUILD_ARGS="$REBUILD_ARGS $arg"
                ;;
        esac
    done
    exec su -c "HOME=/data/local/tmp USER=root PATH=/data/adb/magisk:/sbin:/system/bin:/system/xbin:/vendor/bin:/data/data/com.termux/files/usr/bin /system/bin/sh \"$SCRIPT_PATH\"$REBUILD_ARGS"
fi

export HOME=/data/local/tmp
export USER=root
export PATH="/data/adb/magisk:/sbin:/system/bin:/system/xbin:/vendor/bin:${PATH:-/system/bin}"

HOOK_DIR="/data/adb/post-fs-data.d"
SPOOF_FILE="$HOOK_DIR/spoof_device.sh"
PENDING_ROTATE_HOOK="$HOOK_DIR/99_rotate_google_ssaid.sh"
RESTORE_HOOK="$HOOK_DIR/99_restore_google_ssaid.sh"
SSAID_FILE="/data/system/users/0/settings_ssaid.xml"
SSAID_BAK="/data/adb/settings_ssaid.xml.bak"
PIF_DIR="/data/adb/modules/playintegrityfix"

CUR_MODEL="$(getprop ro.product.model 2>/dev/null || printf 'unknown')"
CUR_BRAND="$(getprop ro.product.brand 2>/dev/null || printf 'unknown')"

printf '%s\n' \
    "============================================================" \
    "  Kembalikan Identitas Samsung ke Default" \
    "============================================================" \
    "  Identitas aktif : $CUR_BRAND / $CUR_MODEL" \
    "  Spoof file      : $SPOOF_FILE" \
    "  Backup SSAID    : $([ -f "$SSAID_BAK" ] && printf 'tersedia' || printf 'tidak ada')" \
    "============================================================" \
    "" \
    "Yang akan dilakukan:" \
    "  1. Hapus script spoof Xiaomi ($SPOOF_FILE) & hook rotasi pending" \
    "  2. $([ "$SKIP_SSAID" -eq 1 ] && printf 'Lewati pemulihan backup SSAID' || printf 'Jadwalkan pemulihan SSAID dari backup (jika ada) saat reboot')" \
    "  3. $([ "$RESTORE_PIF" -eq 1 ] && printf 'Kembalikan custom.pif.prop.bak -> custom.pif.prop' || printf 'Biarkan PlayIntegrityFix tetap aktif (aman untuk penggunaan normal)')" \
    "  4. Bersihkan log/file sementara sisa reset"

if [ "$AUTO_YES" -ne 1 ]; then
    printf '\nLanjutkan mengembalikan ke default Samsung? [y/N]: '
    IFS= read -r ANS || ANS=""
    case "$ANS" in
        y|Y|yes|YES) ;;
        *)
            printf 'Dibatalkan.\n'
            exit 0
            ;;
    esac
fi

printf '\n▶ [1/3] Menghapus spoof perangkat & hook rotasi pending...\n'
REMOVED=0
for f in "$SPOOF_FILE" "$PENDING_ROTATE_HOOK"; do
    if [ -e "$f" ]; then
        rm -f "$f"
        printf '   ✅ Dihapus: %s\n' "$f"
        REMOVED=1
    fi
done
if [ "$REMOVED" -eq 0 ]; then
    printf '   ℹ️  Tidak ada script spoof/hook yang aktif.\n'
fi

rm -f /data/local/tmp/ssaid_* /data/local/tmp/lib_read_termux.db 2>/dev/null || true

printf '\n▶ [2/3] Mengatur pemulihan SSAID & PlayIntegrityFix...\n'
if [ "$SKIP_SSAID" -eq 1 ]; then
    printf '   ℹ️  Pemulihan SSAID dilewati (--skip-ssaid)\n'
elif [ ! -f "$SSAID_BAK" ]; then
    printf '   ℹ️  Backup SSAID (%s) tidak ditemukan, tidak perlu dipulihkan.\n' "$SSAID_BAK"
elif ! command -v abx2xml >/dev/null 2>&1; then
    printf '   ⚠️  abx2xml tidak ditemukan, lewati pemulihan SSAID demi keamanan.\n'
elif ! /system/bin/abx2xml "$SSAID_BAK" /data/local/tmp/ssaid_bak_check.xml >/dev/null 2>&1; then
    rm -f /data/local/tmp/ssaid_bak_check.xml
    printf '   ⚠️  Backup SSAID (%s) tidak valid, batal memulihkan.\n' "$SSAID_BAK"
else
    rm -f /data/local/tmp/ssaid_bak_check.xml
    mkdir -p "$HOOK_DIR"
    cat <<'EOF' > "$RESTORE_HOOK"
#!/system/bin/sh
# One-shot restore SSAID dari backup sebelum system_server menyala

SSAID_FILE="/data/system/users/0/settings_ssaid.xml"
SSAID_BAK="/data/adb/settings_ssaid.xml.bak"
TMP_CHECK="/data/local/tmp/ssaid_restore_check.xml"
LOG_FILE="/data/adb/ssaid_restore.log"

exec > "$LOG_FILE" 2>&1
echo "[ssaid-restore] Start $(date 2>/dev/null || true)"

if [ -f "$SSAID_BAK" ] && [ -f "$SSAID_FILE" ] && /system/bin/abx2xml "$SSAID_BAK" "$TMP_CHECK" >/dev/null 2>&1; then
    cat "$SSAID_BAK" > "$SSAID_FILE"
    rm -f "$SSAID_BAK"
    echo "[ssaid-restore] Sukses mengembalikan $SSAID_FILE dari backup"
else
    echo "[ssaid-restore] Backup tidak tersedia atau tidak valid, skip"
fi

rm -f "$TMP_CHECK" "$0"
exit 0
EOF
    chmod 0755 "$RESTORE_HOOK"
    printf '   ✅ Pemulihan SSAID dijadwalkan di %s (aktif saat reboot)\n' "$RESTORE_HOOK"
fi

if [ "$RESTORE_PIF" -eq 1 ]; then
    if [ -f "$PIF_DIR/custom.pif.prop.bak" ]; then
        cp -f "$PIF_DIR/custom.pif.prop.bak" "$PIF_DIR/custom.pif.prop"
        printf '   ✅ custom.pif.prop dikembalikan dari custom.pif.prop.bak\n'
        [ -f "$PIF_DIR/killpi.sh" ] && sh "$PIF_DIR/killpi.sh" >/dev/null 2>&1 || true
    else
        printf '   ℹ️  custom.pif.prop.bak tidak ditemukan.\n'
    fi
fi

printf '\n▶ [3/3] Pembersihan opsional cache Google...\n'
if [ "$CLEAR_GOOGLE" -eq 1 ]; then
    for pkg in com.android.vending com.google.android.apps.subscriptions.red; do
        if pm path "$pkg" >/dev/null 2>&1; then
            am force-stop "$pkg" >/dev/null 2>&1 || true
            pm clear "$pkg" >/dev/null 2>&1 && printf '   ✅ Cleared: %s\n' "$pkg"
        fi
    done
    [ -f "$PIF_DIR/killpi.sh" ] && sh "$PIF_DIR/killpi.sh" >/dev/null 2>&1 || true
else
    printf '   ℹ️  Akun & cache Play Store dibiarkan utuh (pakai --clear-google jika ingin clear).\n'
fi

rm -f /data/adb/ssaid_rotate.log 2>/dev/null || true

printf '\n%s\n' \
    "============================================================" \
    "  ✅ Pengaturan Kembalikan Default Selesai!" \
    "============================================================" \
    "  Setelah reboot, cek identitas perangkat kembali Samsung:" \
    "    getprop ro.product.model   (harus kembali SM-G780G)" \
    "    getprop ro.product.brand   (harus kembali samsung)" \
    "============================================================"

if [ "$REBOOT_MODE" = "no" ]; then
    exit 0
elif [ "$REBOOT_MODE" = "yes" ]; then
    printf '▶ Melakukan reboot dalam 3 detik...\n'
    sleep 3
    svc power reboot 2>/dev/null || reboot
    exit 0
else
    printf 'Reboot HP sekarang agar identitas Samsung asli aktif kembali? [y/N]: '
    IFS= read -r REB_ANS || REB_ANS=""
    case "$REB_ANS" in
        y|Y|yes|YES)
            printf '▶ Melakukan reboot...\n'
            svc power reboot 2>/dev/null || reboot
            ;;
        *)
            printf 'Silakan reboot HP manual nanti agar properti Samsung asli aktif.\n'
            ;;
    esac
fi
