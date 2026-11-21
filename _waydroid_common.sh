# Helper bersama untuk script reset Waydroid (di-source oleh Reset_waydroid_*.sh).

. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_common.sh"

if ! command -v waydroid >/dev/null 2>&1; then
    printf '%s\n' "Error: waydroid tidak ditemukan di sistem." >&2
    exit 1
fi

if [ "$(id -u)" -eq 0 ] && [ -n "${SUDO_USER:-}" ] && [ "${SUDO_USER}" != "root" ]; then
    REAL_USER="$SUDO_USER"
else
    REAL_USER="$(id -un)"
fi

REAL_HOME="$(getent passwd "$REAL_USER" | cut -d: -f6)"
if [ -z "$REAL_HOME" ] || [ ! -d "$REAL_HOME" ]; then
    printf '%s\n' "Error: direktori home untuk user '$REAL_USER' tidak valid." >&2
    exit 1
fi

run_as_user() {
    if [ "$(id -u)" -eq 0 ] && [ "$REAL_USER" != "root" ]; then
        sudo -u "$REAL_USER" "$@"
    else
        "$@"
    fi
}

run_as_root() {
    if [ "$(id -u)" -eq 0 ]; then
        "$@"
    else
        sudo "$@"
    fi
}

stop_waydroid() {
    printf '%s\n' "▶ Menghentikan session dan container Waydroid..."
    run_as_user waydroid session stop >/dev/null 2>&1 || true
    run_as_root systemctl stop waydroid-container
}

clean_dir_contents() {
    _target="$1"
    if [ -n "$_target" ] && [ -d "$_target" ]; then
        run_as_root find "$_target" -mindepth 1 -maxdepth 1 -exec rm -rf -- {} +
    fi
}

install_waydroid_addon() {
    _ws_dir="$SCRIPT_DIR/waydroid_script"
    if [ -x "$_ws_dir/venv/bin/python3" ] && [ -f "$_ws_dir/main.py" ]; then
        printf '%s\n' "▶ Memasang $* lewat waydroid_script..."
        (
            cd "$_ws_dir"
            run_as_root "$_ws_dir/venv/bin/python3" main.py install "$@"
        )
    else
        printf '%s\n' "⚠️  waydroid_script/venv belum siap, lewati instalasi otomatis: $*"
    fi
}

set_waydroid_phone_size() {
    _cfg="/var/lib/waydroid/waydroid.cfg"
    if [ -f "$_cfg" ]; then
        printf '%s\n' "▶ Mengatur ukuran layar portrait Pixel 7 (387x860, 200 dpi)..."
        run_as_root "$PYTHON" -c '
import configparser
cfg = configparser.ConfigParser()
cfg.read("/var/lib/waydroid/waydroid.cfg")
if not cfg.has_section("properties"):
    cfg.add_section("properties")
cfg.set("properties", "persist.waydroid.width", "387")
cfg.set("properties", "persist.waydroid.height", "860")
cfg.set("properties", "persist.waydroid.dpi", "200")
with open("/var/lib/waydroid/waydroid.cfg", "w") as f:
    cfg.write(f)
'
        run_as_root waydroid upgrade -o >/dev/null 2>&1 || run_as_root waydroid upgrade -o
    fi
}

SPOOF_POST_FS_DIR="$REAL_HOME/.local/share/waydroid/data/adb/post-fs-data.d"
SPOOF_SCRIPT_PATH="$SPOOF_POST_FS_DIR/spoof_device.sh"

restart_waydroid_prompt() {
    _do_restart="${1:-ask}"
    if [ "$_do_restart" = "no" ]; then
        return 0
    fi
    if [ "$_do_restart" = "ask" ]; then
        printf 'Restart session Waydroid sekarang agar perubahan aktif? [y/N]: '
        IFS= read -r _ans || _ans=""
        case "$_ans" in
            y|Y|yes|YES) ;;
            *)
                printf '%s\n' "   Jalankan manual nanti: waydroid session stop && waydroid show-full-ui"
                return 0
                ;;
        esac
    fi
    printf '%s\n' "▶ Merestart session Waydroid..."
    run_as_user waydroid session stop >/dev/null 2>&1 || true
    sleep 1
    run_as_user waydroid show-full-ui >/dev/null 2>&1 &
    printf '%s\n' "   ✅ Waydroid sedang dinyalakan ulang. Cek identitas dengan: adb shell getprop ro.product.model"
}
