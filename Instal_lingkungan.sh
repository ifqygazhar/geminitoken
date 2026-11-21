#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_common.sh"

set_title "Instalasi lingkungan satu klik"
printf '%s\n' \
    "============================================================" \
    "  Google Ultra / Pro instalasi lingkungan satu klik" \
    "  - cek versi Python" \
    "  - pasang frida 16.5.9" \
    "  - cari atau unduh adb" \
    "  - sambungkan perangkat/emulator dan cek otomatis" \
    "============================================================" \
    ""

"$PYTHON" setup_env.py "$@"

printf '\n%s\n' \
    "------------------------------------------------------------" \
    "  Selesai. Jika semua hijau, jalankan ./2_Pro_12_bulan_Langkah_1.sh" \
    "------------------------------------------------------------"
