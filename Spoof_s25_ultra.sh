#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_waydroid_common.sh"

set_title "Spoof Perangkat Samsung Galaxy S25 Ultra (SM-S938N)"

RESTART_MODE="ask"
for arg in "$@"; do
    case "$arg" in
        --restart) RESTART_MODE="yes" ;;
        --no-restart) RESTART_MODE="no" ;;
        -h|--help)
            printf '%s\n' \
                "Pemakaian: ./Spoof_s25_ultra.sh [--restart | --no-restart]" \
                "  Memasang script resetprop Galaxy S25 Ultra (SM-S938N / pa3q) ke:" \
                "  $SPOOF_SCRIPT_PATH" \
                "  Referensi: https://github.com/denny4-user/GalaxyS25-Spoof"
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
    "  Spoof Waydroid -> Samsung Galaxy S25 Ultra (SM-S938N)" \
    "============================================================" \
    "  Target : $SPOOF_SCRIPT_PATH" \
    "  Model  : SM-S938N (Galaxy S25 Ultra) | Device: pa3q" \
    "  SoC    : SM8750 (Snapdragon 8 Elite)" \
    "============================================================" \
    ""

TMP_SCRIPT="$(mktemp)"
trap 'rm -f -- "$TMP_SCRIPT"' EXIT

cat > "$TMP_SCRIPT" << 'EOF'
#!/system/bin/sh
# ==============================================================
# Spoof Identity: Samsung Galaxy S25 Ultra (SM-S938N / pa3q)
# Referensi properti: https://github.com/denny4-user/GalaxyS25-Spoof
# ==============================================================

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
    resetprop -n ${prefix}.brand "$BRAND"
    resetprop -n ${prefix}.manufacturer "$MANUFACTURER"
    resetprop -n ${prefix}.model "$MODEL"
    resetprop -n ${prefix}.device "$DEVICE"
    resetprop -n ${prefix}.name "$PRODUCT_NAME"
    resetprop -n ${prefix}.marketname "$MARKETNAME"
    # Jangan ubah ${prefix}.board -> dibutuhkan HAL Waydroid (gatekeeper.waydroid.so, dll.)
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
resetprop -n ro.soc.model "$SOC_MODEL"
# Jangan ubah ro.build.type -> "user" saat post-fs-data (mencegah gagal VintfObject.verifyWithoutAvb)
# Jangan ubah ro.board.platform / ro.hardware / ro.hardware.gpu -> driver *.waydroid.so membutuhkannya
EOF

run_as_root install -d -m 0755 -o 0 -g 0 "$SPOOF_POST_FS_DIR"
run_as_root install -m 0755 -o 0 -g 0 "$TMP_SCRIPT" "$SPOOF_SCRIPT_PATH"

printf '%s\n' "   ✅ Script spoof Samsung Galaxy S25 Ultra (SM-S938N) berhasil dipasang."
restart_waydroid_prompt "$RESTART_MODE"
