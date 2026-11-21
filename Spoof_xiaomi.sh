#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_waydroid_common.sh"

set_title "Spoof Perangkat Xiaomi 15 Ultra (25010PN30G)"

RESTART_MODE="ask"
for arg in "$@"; do
    case "$arg" in
        --restart) RESTART_MODE="yes" ;;
        --no-restart) RESTART_MODE="no" ;;
        -h|--help)
            printf '%s\n' \
                "Pemakaian: ./Spoof_xiaomi.sh [--restart | --no-restart]" \
                "  Memasang script resetprop Xiaomi 15 Ultra (25010PN30G / xuanyuan) ke:" \
                "  $SPOOF_SCRIPT_PATH"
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
    "  Spoof Waydroid → Xiaomi 15 Ultra (Global) - 25010PN30G" \
    "============================================================" \
    "  Target: $SPOOF_SCRIPT_PATH" \
    "  Model : 25010PN30G (Xiaomi 15 Ultra) | Device: xuanyuan" \
    "============================================================" \
    ""

TMP_SCRIPT="$(mktemp)"
trap 'rm -f -- "$TMP_SCRIPT"' EXIT

cat > "$TMP_SCRIPT" << 'EOF'
#!/system/bin/sh
# ==============================================================
# Spoof Identity: Xiaomi 15 Ultra (Global) - 25010PN30G
# ==============================================================

BRAND="Xiaomi"
MANUFACTURER="Xiaomi"
MODEL="25010PN30G"
MARKETNAME="Xiaomi 15 Ultra"
DEVICE="xuanyuan"
PRODUCT_NAME="xuanyuan_global"
BOARD="sun"
PLATFORM="sun"

# HyperOS Global Official Build Info (15 Ultra)
BUILD_ID="AQ3A.240912.001"
INCREMENTAL="OS2.0.6.0.VOAMIXM"
RELEASE_VERSION="15"
SDK_INT="35"
SECURITY_PATCH="2025-02-01"
FINGERPRINT="Xiaomi/xuanyuan_global/xuanyuan:15/AQ3A.240912.001/OS2.0.6.0.VOAMIXM:user/release-keys"
DESCRIPTION="xuanyuan_global-user 15 AQ3A.240912.001 OS2.0.6.0.VOAMIXM release-keys"

for prefix in ro.product ro.product.system ro.product.system_ext ro.product.vendor ro.product.odm ro.product.product; do
    resetprop -n ${prefix}.brand "$BRAND"
    resetprop -n ${prefix}.manufacturer "$MANUFACTURER"
    resetprop -n ${prefix}.model "$MODEL"
    resetprop -n ${prefix}.device "$DEVICE"
    resetprop -n ${prefix}.name "$PRODUCT_NAME"
    resetprop -n ${prefix}.marketname "$MARKETNAME"
    # Jangan ubah ${prefix}.board -> "sun": dibutuhkan HAL Waydroid (gatekeeper.waydroid.so, dll.)
done

for prefix in ro.build ro.system.build ro.system_ext.build ro.vendor.build ro.odm.build ro.product.build; do
    resetprop -n ${prefix}.fingerprint "$FINGERPRINT"
    resetprop -n ${prefix}.id "$BUILD_ID"
    resetprop -n ${prefix}.version.incremental "$INCREMENTAL"
    # Jangan ubah version.release/version.sdk -> 15/35 di image Waydroid Android 13 (SDK 33)
    resetprop -n ${prefix}.version.security_patch "$SECURITY_PATCH"
done

resetprop -n ro.build.product "$DEVICE"
resetprop -n ro.build.device "$DEVICE"
resetprop -n ro.build.description "$DESCRIPTION"
resetprop -n ro.build.tags "release-keys"
# Jangan ubah ro.build.type -> "user" saat post-fs-data:
# Build.IS_USER=true memicu VintfObject.verifyWithoutAvb() yang gagal di kernel host Waydroid
# sehingga memunculkan popup "There's an internal problem with your device."
# Jangan ubah ro.board.platform / ro.hardware -> "sun":
# /vendor/lib64/hw/ memakai *.waydroid.so (gatekeeper.waydroid.so, hwcomposer.waydroid.so, audio.primary.waydroid.so)

resetprop -n ro.miui.ui.version.name "V816"
resetprop -n ro.miui.ui.version.code "2"
resetprop -n ro.rom.zone "2"
resetprop -n ro.product.mod_device "xuanyuan_global"
EOF

run_as_root install -d -m 0755 -o 0 -g 0 "$SPOOF_POST_FS_DIR"
run_as_root install -m 0755 -o 0 -g 0 "$TMP_SCRIPT" "$SPOOF_SCRIPT_PATH"

printf '%s\n' "   ✅ Script spoof Xiaomi 15 Ultra berhasil dipasang."
restart_waydroid_prompt "$RESTART_MODE"
