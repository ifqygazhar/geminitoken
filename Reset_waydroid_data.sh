#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_waydroid_common.sh"

set_title "Reset Waydroid (Opsi A - Data Saja)"

WAYDROID_DATA="$REAL_HOME/.local/share/waydroid/data"

printf '%s\n' \
    "============================================================" \
    "  Waydroid Fresh Container - Opsi A (Reset Data Android)" \
    "============================================================" \
    "  Yang dilakukan:" \
    "  - Hapus data user Android ($WAYDROID_DATA)" \
    "  - Hapus overlay_rw (system & vendor)" \
    "  - Mempertahankan system.img, vendor.img, Magisk & libndk" \
    "  - Refresh file Magisk di /data/adb/magisk" \
    "============================================================" \
    ""

stop_waydroid

printf '%s\n' "▶ Menghapus data Android lama..."
clean_dir_contents "$WAYDROID_DATA"
clean_dir_contents "/var/lib/waydroid/overlay_rw/system"
clean_dir_contents "/var/lib/waydroid/overlay_rw/vendor"

install_waydroid_addon magisk
set_waydroid_phone_size

printf '%s\n' "▶ Menyalakan kembali waydroid-container..."
run_as_root systemctl start waydroid-container

printf '\n%s\n' \
    "============================================================" \
    "  ✅ Selesai! Fresh userdata Waydroid siap dijalankan." \
    "  Langkah selanjutnya:" \
    "  1. Jalankan: waydroid show-full-ui" \
    "  2. Set bahasa Android ke English" \
    "  3. Aktifkan USB debugging di Developer options" \
    "  4. Buka Magisk -> tab Superuser -> aktifkan Shell" \
    "  5. Hubungkan ADB: adb connect <IP_WAYDROID>:5555" \
    "============================================================"
