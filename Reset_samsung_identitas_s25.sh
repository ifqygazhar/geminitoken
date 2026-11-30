#!/system/bin/sh
# Reset Identitas Device + Play Integrity + Spoof Samsung Galaxy S25 Ultra (SM-S938N)
# Untuk Samsung Root Magisk (via Termux / ADB), tanpa Factory Reset.
# Referensi properti S25 Ultra: https://github.com/denny4-user/GalaxyS25-Spoof

set -u

SKIP_PIF=0
SKIP_SSAID=0
SKIP_SPOOF=0
REMOVE_SPOOF=0
AUTO_YES=0
REBOOT_MODE="ask"

show_help() {
    cat <<'EOF'
Pemakaian: sh Reset_samsung_identitas_s25.sh [opsi]

Opsi:
  -y, --yes           Lewati konfirmasi awal (langsung jalankan reset)
      --skip-pif      Lewati rotasi fingerprint PlayIntegrityFix (autopif4)
      --skip-ssaid    Lewati jadwal rotasi SSAID Google di reboot berikutnya
      --skip-spoof    Lewati pemasangan spoof Samsung Galaxy S25 Ultra (SM-S938N)
      --remove-spoof  Hapus spoof (/data/adb/post-fs-data.d/spoof_device.sh) lalu keluar
      --reboot        Otomatis reboot setelah selesai
      --no-reboot     Jangan tanya / jangan reboot setelah selesai
  -h, --help          Tampilkan bantuan ini

Jalankan di Termux pada HP Samsung yang sudah root Magisk:
  sh Reset_samsung_identitas_s25.sh
EOF
}

for arg in "$@"; do
    case "$arg" in
        -y|--yes) AUTO_YES=1 ;;
        --skip-pif) SKIP_PIF=1 ;;
        --skip-ssaid) SKIP_SSAID=1 ;;
        --skip-spoof) SKIP_SPOOF=1 ;;
        --remove-spoof) REMOVE_SPOOF=1 ;;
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
            -y|--yes|--skip-pif|--skip-ssaid|--skip-spoof|--remove-spoof|--reboot|--no-reboot|-h|--help)
                REBUILD_ARGS="$REBUILD_ARGS $arg"
                ;;
        esac
    done
    exec su -c "HOME=/data/local/tmp USER=root PATH=/data/adb/magisk:/sbin:/system/bin:/system/xbin:/vendor/bin:/data/data/com.termux/files/usr/bin /system/bin/sh \"$SCRIPT_PATH\"$REBUILD_ARGS"
fi

# Pastikan environment bersih dari path *termux* agar autopif4.sh tidak menolak
export HOME=/data/local/tmp
export USER=root
export PATH="/data/adb/magisk:/sbin:/system/bin:/system/xbin:/vendor/bin:${PATH:-/system/bin}"

SPOOF_FILE="/data/adb/post-fs-data.d/spoof_device.sh"

if [ "$REMOVE_SPOOF" -eq 1 ]; then
    if [ -e "$SPOOF_FILE" ]; then
        rm -f "$SPOOF_FILE"
        printf '✅ Spoof perangkat dihapus: %s\n' "$SPOOF_FILE"
    else
        printf 'ℹ️  Tidak ada spoof perangkat di %s\n' "$SPOOF_FILE"
    fi
    if [ "$REBOOT_MODE" = "yes" ]; then
        svc power reboot 2>/dev/null || reboot
    elif [ "$REBOOT_MODE" != "no" ]; then
        printf 'Reboot HP sekarang agar identitas Samsung asli aktif kembali? [y/N]: '
        IFS= read -r REB_ANS || REB_ANS=""
        case "$REB_ANS" in
            y|Y|yes|YES) svc power reboot 2>/dev/null || reboot ;;
        esac
    fi
    exit 0
fi

rand_hex16() {
    if [ -r /dev/urandom ] && command -v od >/dev/null 2>&1 && command -v tr >/dev/null 2>&1; then
        od -An -tx1 -N8 /dev/urandom | tr -d ' \n\r\t'
        return 0
    fi
    return 1
}

PIF_DIR="/data/adb/modules/playintegrityfix"
TS_DIR="/data/adb/tricky_store"
SSAID_FILE="/data/system/users/0/settings_ssaid.xml"
HOOK_DIR="/data/adb/post-fs-data.d"
HOOK_FILE="$HOOK_DIR/99_rotate_google_ssaid.sh"

MODEL="$(getprop ro.product.model 2>/dev/null || printf 'unknown')"
ANDROID_VER="$(getprop ro.build.version.release 2>/dev/null || printf 'unknown')"
CUR_ANDROID_ID="$(settings get secure android_id 2>/dev/null || printf 'unknown')"
GOOGLE_ACC_COUNT="$(dumpsys account 2>/dev/null | grep -c 'type=com.google' || true)"

printf '%s\n' \
    "============================================================" \
    "  Reset Identitas + Spoof Galaxy S25 Ultra (SM-S938N)" \
    "============================================================" \
    "  Perangkat       : $MODEL (Android $ANDROID_VER)" \
    "  android_id lama : $CUR_ANDROID_ID" \
    "  Akun Google     : $GOOGLE_ACC_COUNT terdeteksi di sistem" \
    "============================================================"

if [ -f "$PIF_DIR/custom.pif.prop" ]; then
    PIF_MODEL="$(grep -m1 '^MODEL=' "$PIF_DIR/custom.pif.prop" | cut -d= -f2-)"
    PIF_FP="$(grep -m1 '^FINGERPRINT=' "$PIF_DIR/custom.pif.prop" | cut -d= -f2-)"
    printf '  PIF saat ini    : %s (%s)\n' "${PIF_MODEL:-?}" "${PIF_FP:-?}"
fi

printf '\n%s\n' \
    "Yang akan dilakukan (TANPA menghapus foto/aplikasi lain/modul Magisk):" \
    "  1. Clear data: Play Store, Google One, GSF, dan Play Services (gms)" \
    "  2. Rotasi secure android_id + jadwalkan rotasi SSAID Google saat boot" \
    "  3. Rotasi fingerprint PlayIntegrityFix (autopif4) + security_patch Tricky Store" \
    "  4. Pasang spoof Samsung Galaxy S25 Ultra (SM-S938N / pa3q) ke post-fs-data.d" \
    "" \
    "Catatan: Proses ini akan mereset token/cache layanan Google." \
    "Disarankan hapus akun Google lama dulu lewat Settings -> Accounts sebelum lanjut."

if [ "$AUTO_YES" -ne 1 ]; then
    printf '\nLanjutkan reset identitas sekarang? [y/N]: '
    IFS= read -r ANS || ANS=""
    case "$ANS" in
        y|Y|yes|YES) ;;
        *)
            printf 'Dibatalkan.\n'
            exit 0
            ;;
    esac
fi

printf '\n▶ [1/4] Membersihkan data & cache layanan Google...\n'
for pkg in \
    com.android.vending \
    com.google.android.apps.subscriptions.red \
    com.google.android.gsf \
    com.google.android.gms
do
    if pm path "$pkg" >/dev/null 2>&1; then
        am force-stop "$pkg" >/dev/null 2>&1 || true
        if pm clear "$pkg" >/dev/null 2>&1; then
            printf '   ✅ Cleared: %s\n' "$pkg"
        else
            printf '   ⚠️  Gagal pm clear: %s\n' "$pkg"
        fi
    else
        printf '   ℹ️  Tidak terpasang: %s\n' "$pkg"
    fi
done

if [ -f "$PIF_DIR/killpi.sh" ]; then
    sh "$PIF_DIR/killpi.sh" >/dev/null 2>&1 || true
else
    killall com.google.android.gms.unstable >/dev/null 2>&1 || true
    killall com.android.vending >/dev/null 2>&1 || true
fi

printf '\n▶ [2/4] Merotasi android_id & menjadwalkan rotasi SSAID Google...\n'
NEW_ANDROID_ID="$(rand_hex16 || true)"
if [ "${#NEW_ANDROID_ID}" -eq 16 ]; then
    if settings put secure android_id "$NEW_ANDROID_ID" >/dev/null 2>&1; then
        printf '   ✅ secure android_id baru: %s\n' "$NEW_ANDROID_ID"
    else
        printf '   ⚠️  Gagal mengubah secure android_id\n'
    fi
else
    printf '   ⚠️  Gagal membuat random hex untuk android_id\n'
fi

if [ "$SKIP_SSAID" -eq 1 ]; then
    printf '   ℹ️  Rotasi SSAID dilewati (--skip-ssaid)\n'
elif [ ! -f "$SSAID_FILE" ]; then
    printf '   ⚠️  File SSAID tidak ditemukan (%s), dilewati.\n' "$SSAID_FILE"
elif ! command -v abx2xml >/dev/null 2>&1 || ! command -v xml2abx >/dev/null 2>&1; then
    printf '   ⚠️  abx2xml / xml2abx tidak tersedia, rotasi SSAID dilewati.\n'
else
    mkdir -p "$HOOK_DIR"
    cat <<'EOF' > "$HOOK_FILE"
#!/system/bin/sh
# One-shot SSAID rotation untuk paket Google sebelum system_server menyala

SSAID_FILE="/data/system/users/0/settings_ssaid.xml"
BACKUP_FILE="/data/adb/settings_ssaid.xml.bak"
TMP_XML="/data/local/tmp/ssaid_orig.xml"
TMP_NEW_XML="/data/local/tmp/ssaid_new.xml"
TMP_NEW_ABX="/data/local/tmp/ssaid_new.abx"
TMP_VERIFY="/data/local/tmp/ssaid_verify.xml"
LOG_FILE="/data/adb/ssaid_rotate.log"

cleanup() {
    rm -f "$TMP_XML" "$TMP_NEW_XML" "$TMP_NEW_ABX" "$TMP_VERIFY"
}

finish_and_self_delete() {
    cleanup
    rm -f "$0"
}

exec > "$LOG_FILE" 2>&1
echo "[ssaid-rotate] Start $(date 2>/dev/null || true)"

if [ ! -f "$SSAID_FILE" ] || [ ! -x /system/bin/abx2xml ] || [ ! -x /system/bin/xml2abx ]; then
    echo "[ssaid-rotate] Prasyarat tidak terpenuhi, skip"
    finish_and_self_delete
    exit 0
fi

# Simpan backup hanya jika belum ada backup asli agar backup awal tidak tertimpa
[ -f "$BACKUP_FILE" ] || cp -f "$SSAID_FILE" "$BACKUP_FILE" || true

if ! /system/bin/abx2xml "$SSAID_FILE" "$TMP_XML"; then
    echo "[ssaid-rotate] Gagal abx2xml"
    finish_and_self_delete
    exit 0
fi

NEW_SSAID="$(od -An -tx1 -N8 /dev/urandom 2>/dev/null | tr -d ' \n\r\t')"
if [ "${#NEW_SSAID}" -ne 16 ]; then
    echo "[ssaid-rotate] Random hex tidak valid: $NEW_SSAID"
    finish_and_self_delete
    exit 0
fi

OLD_GOOGLE_SSAID="$(grep -E 'package="(com\.android\.vending|com\.google\.android\.gms|com\.google\.android\.gsf)"' "$TMP_XML" \
    | sed -n 's/.*value="\([0-9a-fA-F]\{16\}\)".*/\1/p' | head -n1)"

if [ "${#OLD_GOOGLE_SSAID}" -ne 16 ]; then
    echo "[ssaid-rotate] SSAID Google lama tidak ditemukan"
    finish_and_self_delete
    exit 0
fi

if [ "$OLD_GOOGLE_SSAID" = "$NEW_SSAID" ]; then
    echo "[ssaid-rotate] Kebetulan sama, skip"
    finish_and_self_delete
    exit 0
fi

sed \
    -e "s/value=\"$OLD_GOOGLE_SSAID\"/value=\"$NEW_SSAID\"/g" \
    -e "s/defaultValue=\"$OLD_GOOGLE_SSAID\"/defaultValue=\"$NEW_SSAID\"/g" \
    "$TMP_XML" > "$TMP_NEW_XML"

if ! /system/bin/xml2abx "$TMP_NEW_XML" "$TMP_NEW_ABX"; then
    echo "[ssaid-rotate] Gagal xml2abx"
    finish_and_self_delete
    exit 0
fi

if [ ! -s "$TMP_NEW_ABX" ] || ! /system/bin/abx2xml "$TMP_NEW_ABX" "$TMP_VERIFY" || ! grep -q "$NEW_SSAID" "$TMP_VERIFY"; then
    echo "[ssaid-rotate] Verifikasi ABX gagal, batal menimpa"
    finish_and_self_delete
    exit 0
fi

cat "$TMP_NEW_ABX" > "$SSAID_FILE"
echo "[ssaid-rotate] Sukses: $OLD_GOOGLE_SSAID -> $NEW_SSAID"

finish_and_self_delete
exit 0
EOF
    chmod 0755 "$HOOK_FILE"
    printf '   ✅ Hook rotasi SSAID terjadwal di %s (aktif setelah reboot)\n' "$HOOK_FILE"
fi

printf '\n▶ [3/4] Memperbarui Play Integrity Fix (autopif4)...\n'
if [ "$SKIP_PIF" -eq 1 ]; then
    printf '   ℹ️  Rotasi PIF dilewati (--skip-pif)\n'
elif [ -f "$PIF_DIR/action.sh" ]; then
    if sh "$PIF_DIR/action.sh"; then
        printf '   ✅ Play Integrity Fix berhasil diperbarui\n'
    else
        printf '   ⚠️  Gagal memperbarui PIF (cek koneksi internet). Step lain tetap selesai.\n'
    fi
elif [ -f "$PIF_DIR/autopif4.sh" ]; then
    if sh "$PIF_DIR/autopif4.sh" -m; then
        printf '   ✅ autopif4.sh berhasil diperbarui\n'
    else
        printf '   ⚠️  Gagal menjalankan autopif4.sh (cek koneksi internet).\n'
    fi
else
    printf '   ⚠️  Modul playintegrityfix tidak ditemukan di %s\n' "$PIF_DIR"
fi

printf '\n▶ [4/4] Memasang spoof Samsung Galaxy S25 Ultra (SM-S938N / pa3q)...\n'
if [ "$SKIP_SPOOF" -eq 1 ]; then
    printf '   ℹ️  Spoof S25 Ultra dilewati (--skip-spoof)\n'
else
    mkdir -p "$HOOK_DIR"
    cat <<'EOF' > "$SPOOF_FILE"
#!/system/bin/sh
# ==============================================================
# Spoof Identity: Samsung Galaxy S25 Ultra (SM-S938N / pa3q)
# Referensi: https://github.com/denny4-user/GalaxyS25-Spoof
# ==============================================================

RESETPROP="$(command -v resetprop 2>/dev/null || printf '/product/bin/resetprop')"
[ -x "$RESETPROP" ] || RESETPROP="/data/adb/magisk/magisk resetprop"

BRAND="samsung"
MANUFACTURER="samsung"
MODEL="SM-S938N"
MARKETNAME="Galaxy S25 Ultra"
DEVICE="pa3q"
PRODUCT_NAME="pa3q"
SOC_MODEL="SM8750"

BUILD_ID="AP38.245"
INCREMENTAL="S938NKSU1AYF6"
SECURITY_PATCH="2025-01-01"
FINGERPRINT="samsung/pa3q/pa3q:15/AP38.245/S938NKSU1AYF6:user/release-keys"
DESCRIPTION="pa3q-user 15 AP38.245 S938NKSU1AYF6 release-keys"

for prefix in ro.product ro.product.system ro.product.system_ext ro.product.vendor ro.product.odm ro.product.product; do
    $RESETPROP -n ${prefix}.brand "$BRAND"
    $RESETPROP -n ${prefix}.manufacturer "$MANUFACTURER"
    $RESETPROP -n ${prefix}.model "$MODEL"
    $RESETPROP -n ${prefix}.device "$DEVICE"
    $RESETPROP -n ${prefix}.name "$PRODUCT_NAME"
    $RESETPROP -n ${prefix}.marketname "$MARKETNAME"
done

for prefix in ro.build ro.system.build ro.system_ext.build ro.vendor.build ro.odm.build ro.product.build; do
    $RESETPROP -n ${prefix}.fingerprint "$FINGERPRINT"
    $RESETPROP -n ${prefix}.id "$BUILD_ID"
    $RESETPROP -n ${prefix}.version.incremental "$INCREMENTAL"
    $RESETPROP -n ${prefix}.version.security_patch "$SECURITY_PATCH"
done

$RESETPROP -n ro.build.product "$DEVICE"
$RESETPROP -n ro.build.device "$DEVICE"
$RESETPROP -n ro.build.description "$DESCRIPTION"
$RESETPROP -n ro.build.tags "release-keys"
$RESETPROP -n ro.soc.model "$SOC_MODEL"
EOF
    chmod 0755 "$SPOOF_FILE"
    printf '   ✅ Spoof Galaxy S25 Ultra (SM-S938N) dipasang di %s (aktif setelah reboot)\n' "$SPOOF_FILE"
fi

if [ -d "$TS_DIR" ]; then
    printf '\nℹ️  Info Tricky Store (%s):\n' "$TS_DIR"
    if [ -f "$TS_DIR/security_patch.txt" ]; then
        printf '   security_patch.txt: %s\n' "$(tr '\n' ' ' < "$TS_DIR/security_patch.txt")"
    fi
    if [ -f "$TS_DIR/target.txt" ]; then
        printf '   target.txt        : %s entri\n' "$(grep -c '.' "$TS_DIR/target.txt" 2>/dev/null || printf '0')"
    fi
fi

printf '\n%s\n' \
    "============================================================" \
    "  ✅ Reset Identitas + Spoof S25 Ultra Selesai!" \
    "============================================================" \
    "  Langkah wajib setelah ini:" \
    "  1. Reboot HP (agar SSAID Google & identitas SM-S938N aktif)" \
    "  2. Verifikasi setelah reboot: getprop ro.product.model" \
    "  3. Pastikan hanya akun Google target yang login di Play Store" \
    "  4. Buka Play Store & Google One sekali sebelum menjalankan script" \
    "============================================================"

if [ "$REBOOT_MODE" = "no" ]; then
    exit 0
elif [ "$REBOOT_MODE" = "yes" ]; then
    printf '▶ Melakukan reboot dalam 3 detik...\n'
    sleep 3
    svc power reboot 2>/dev/null || reboot
    exit 0
else
    printf 'Reboot HP sekarang agar SSAID & spoof S25 Ultra aktif? [y/N]: '
    IFS= read -r REB_ANS || REB_ANS=""
    case "$REB_ANS" in
        y|Y|yes|YES)
            printf '▶ Melakukan reboot...\n'
            svc power reboot 2>/dev/null || reboot
            ;;
        *)
            printf 'Silakan reboot HP manual nanti sebelum login ulang akun baru.\n'
            ;;
    esac
fi
