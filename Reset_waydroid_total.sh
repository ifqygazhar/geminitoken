#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_waydroid_common.sh"

set_title "Reset Waydroid Total (Opsi B)"

WAYDROID_USER_DIR="$REAL_HOME/.local/share/waydroid"
FORCE_FLAG=""
ASK_REDOWNLOAD=1

for arg in "$@"; do
    case "$arg" in
        --redownload)
            FORCE_FLAG="-f"
            ASK_REDOWNLOAD=0
            ;;
        --keep-images)
            FORCE_FLAG=""
            ASK_REDOWNLOAD=0
            ;;
        -h|--help)
            printf '%s\n' \
                "Pemakaian: ./Reset_waydroid_total.sh [--keep-images | --redownload]" \
                "  --keep-images  Pakai ulang image lokal di /var/lib/waydroid/images (default jika jawab N)" \
                "  --redownload   Unduh ulang system.img & vendor.img (~3 GB) dengan waydroid init -f"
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
    "  ⚠️  PERINGATAN: RESET TOTAL WAYDROID (OPSI B)  ⚠️" \
    "============================================================" \
    "  Tindakan ini akan MENGHAPUS PERMANEN:" \
    "  1. Seluruh data user Android, akun Google, dan aplikasi:" \
    "     $WAYDROID_USER_DIR" \
    "  2. Seluruh instalasi Magisk, libndk, dan overlay:" \
    "     /var/lib/waydroid/{overlay,overlay_rw,overlay_work}" \
    "  3. Seluruh konfigurasi & LXC container Waydroid:" \
    "     /var/lib/waydroid/{lxc,waydroid.cfg,waydroid.prop,waydroid_base.prop}" \
    "" \
    "  Data yang sudah dihapus TIDAK BISA dikembalikan!" \
    "============================================================" \
    ""

printf 'Ketik RESET untuk melanjutkan (atau tekan Enter untuk batal): '
IFS= read -r confirm || confirm=""
if [ "$confirm" != "RESET" ]; then
    printf '%s\n' "Dibatalkan. Tidak ada data yang diubah."
    exit 0
fi

if [ "$ASK_REDOWNLOAD" -eq 1 ]; then
    printf 'Unduh ulang system.img & vendor.img (~3 GB)? [y/N]: '
    IFS= read -r redl || redl=""
    case "$redl" in
        y|Y|yes|YES)
            FORCE_FLAG="-f"
            ;;
    esac
fi

INSTALL_MODS="y"
if [ -x "$SCRIPT_DIR/waydroid_script/venv/bin/python3" ]; then
    printf 'Pasang ulang Magisk & libndk otomatis setelah init? [Y/n]: '
    IFS= read -r ans_mods || ans_mods=""
    case "$ans_mods" in
        n|N|no|NO)
            INSTALL_MODS="n"
            ;;
    esac
else
    INSTALL_MODS="n"
fi

stop_waydroid

printf '%s\n' "▶ Menghapus data user dan seluruh overlay/konfigurasi Waydroid..."
if [ -d "$WAYDROID_USER_DIR" ]; then
    run_as_root rm -rf -- "$WAYDROID_USER_DIR"
fi
clean_dir_contents "/var/lib/waydroid/overlay"
clean_dir_contents "/var/lib/waydroid/overlay_rw"
clean_dir_contents "/var/lib/waydroid/overlay_work"
run_as_root rm -rf -- \
    /var/lib/waydroid/lxc \
    /var/lib/waydroid/waydroid.cfg \
    /var/lib/waydroid/waydroid.prop \
    /var/lib/waydroid/waydroid_base.prop

printf '%s\n' "▶ Menjalankan waydroid init -s GAPPS ${FORCE_FLAG}..."
if [ -n "$FORCE_FLAG" ]; then
    run_as_root waydroid init -s GAPPS -f
else
    run_as_root waydroid init -s GAPPS
fi

if [ "$INSTALL_MODS" = "y" ]; then
    install_waydroid_addon magisk
    install_waydroid_addon libndk
fi
set_waydroid_phone_size

printf '%s\n' "▶ Menyalakan kembali waydroid-container..."
run_as_root systemctl start waydroid-container

printf '\n%s\n' \
    "============================================================" \
    "  ✅ Reset total Waydroid selesai!" \
    "  Langkah selanjutnya:" \
    "  1. Jalankan: waydroid show-full-ui" \
    "  2. Set bahasa Android ke English & aktifkan USB debugging" \
    "  3. Buka Magisk -> tab Superuser -> aktifkan Shell" \
    "  4. Hubungkan ADB: adb connect <IP_WAYDROID>:5555" \
    "============================================================"
