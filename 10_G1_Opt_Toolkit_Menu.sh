#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_common.sh"

set_title "Google One Opt Toolkit v11 (Menu & Scanner)"

APP_DIR="$SCRIPT_DIR/google-one-opt-share-20261204-v11"
if [ ! -d "$APP_DIR" ]; then
    printf 'Error: folder %s tidak ditemukan.\n' "$APP_DIR" >&2
    exit 1
fi
cd "$APP_DIR"
export PYTHONUTF8=1

show_help() {
    printf '%s\n' \
        "Pemakaian:" \
        "  ./10_G1_Opt_Toolkit_Menu.sh                    (buka menu interaktif g1menu.py)" \
        "  ./10_G1_Opt_Toolkit_Menu.sh <perintah> [opsi]  (jalankan tool tertentu)" \
        "" \
        "Perintah cepat:" \
        "  menu           Buka menu interaktif lengkap (g1menu.py)" \
        "  megacart-list  Lihat daftar SKU gratis megacart (baca saja, \$0)" \
        "  megacart-safe  Buka checkout bundel aman gratis (megacart.py --sheet --safe)" \
        "  sweep          Scan semua kandidat SKU aktif di akun (g1sweep.py, baca saja)" \
        "  stack          Tumpuk 4 offer gratis Pro 5TB (g1stack2.py)" \
        "  plan-a         Jalankan plan_a.py (Multi-line Ultra, berbayar di Langkah 1)" \
        "  region         Cek region penagihan Play Store (g1region.py)" \
        "  race           Eksperimen potong cepat Ultra (g1_race.py)" \
        "  18m-ultra      Eksperimen 18m trial -> Ultra (g1_18m_ultra.py)" \
        "  gpt            Eksperimen ChatGPT proration (gpt_promax.py)" \
        "" \
        "Contoh:" \
        "  ./10_G1_Opt_Toolkit_Menu.sh" \
        "  ./10_G1_Opt_Toolkit_Menu.sh megacart-list" \
        "  ./10_G1_Opt_Toolkit_Menu.sh sweep" \
        "  ./10_G1_Opt_Toolkit_Menu.sh plan-a --check"
}

if [ "$#" -eq 0 ]; then
    exec "$PYTHON" g1menu.py
fi

CMD="$1"
shift
case "$CMD" in
    -h|--help)
        show_help
        exit 0
        ;;
    menu)
        exec "$PYTHON" g1menu.py "$@"
        ;;
    megacart-list)
        exec "$PYTHON" megacart.py --list "$@"
        ;;
    megacart-safe)
        exec "$PYTHON" megacart.py --sheet --safe "$@"
        ;;
    sweep)
        exec "$PYTHON" g1sweep.py "$@"
        ;;
    stack)
        exec "$PYTHON" g1stack2.py "$@"
        ;;
    plan-a)
        exec "$PYTHON" plan_a.py "$@"
        ;;
    region)
        exec "$PYTHON" g1region.py "$@"
        ;;
    race)
        exec "$PYTHON" g1_race.py "$@"
        ;;
    18m-ultra)
        exec "$PYTHON" g1_18m_ultra.py "$@"
        ;;
    gpt)
        exec "$PYTHON" gpt_promax.py "$@"
        ;;
    *)
        printf 'Perintah tidak dikenal: %s\n' "$CMD" >&2
        show_help >&2
        exit 1
        ;;
esac
