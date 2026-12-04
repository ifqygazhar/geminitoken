#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_common.sh"

set_title "Google One Ultra Multiline (Plan A)"

APP_DIR="$SCRIPT_DIR/google-one-multiline"
if [ ! -d "$APP_DIR" ]; then
    printf 'Error: folder %s tidak ditemukan.\n' "$APP_DIR" >&2
    exit 1
fi
cd "$APP_DIR"

show_help() {
    printf '%s\n' \
        "Pemakaian:" \
        "  ./9_Ultra_Multiline_PlanA.sh                  (menu interaktif)" \
        "  ./9_Ultra_Multiline_PlanA.sh <tahap> [opsi]   (jalankan langsung)" \
        "" \
        "Daftar tahap:" \
        "  envcheck    Cek & perbaiki lingkungan (ADB, root, frida, APK)" \
        "  inspect     Lihat Offer & langganan aktif (baca saja)" \
        "  auto        Jalankan 3 tahap lengkap (initial -> add-ultra -> strip-base)" \
        "  initial     Langkah 1: Penyimpanan Dasar + Gmail Add On" \
        "  add-ultra   Langkah 2: Pertahankan Dasar, ganti Gmail -> AI Ultra" \
        "  strip-base  Langkah 3: Lepas Dasar, sisakan AI Ultra" \
        "  menu        Buka menu multi-akun ringkas" \
        "  cleanup     Bersihkan proses Frida & cache sementara" \
        "  selftest    Cek mandiri offline (unit test + compile + APK)" \
        "" \
        "Contoh:" \
        "  ./9_Ultra_Multiline_PlanA.sh envcheck" \
        "  ./9_Ultra_Multiline_PlanA.sh inspect" \
        "  ./9_Ultra_Multiline_PlanA.sh auto --base-sku g1.100gb"
}

run_stage() {
    _stage="$1"
    shift
    case "$_stage" in
        envcheck)
            exec "$PYTHON" plan_a_envcheck.py --fix --prefetch-frida-server "$@"
            ;;
        inspect|auto|initial|add-ultra|strip-base|menu|cleanup|selftest|docs)
            exec "$PYTHON" plan_a_launcher.py --stage "$_stage" "$@"
            ;;
        *)
            printf 'Tahap tidak dikenal: %s\n' "$_stage" >&2
            show_help >&2
            exit 1
            ;;
    esac
}

if [ "$#" -gt 0 ]; then
    case "$1" in
        -h|--help)
            show_help
            exit 0
            ;;
        *)
            run_stage "$@"
            ;;
    esac
fi

printf '%s\n' \
    "============================================================" \
    "  Google One AI Ultra Multiline (Billing 9.1.0 - Plan A)" \
    "============================================================" \
    "  1) Cek & perbaiki lingkungan (envcheck)" \
    "  2) Lihat Offer & langganan aktif (inspect - baca saja)" \
    "  3) Jalankan 3 tahap lengkap (auto)" \
    "  4) Langkah 1 saja (initial: Dasar + Gmail)" \
    "  5) Langkah 2 saja (add-ultra: Ganti Gmail -> Ultra)" \
    "  6) Langkah 3 saja (strip-base: Lepas Dasar, sisa Ultra)" \
    "  7) Bersihkan proses Frida & cache (cleanup)" \
    "  8) Cek mandiri offline (selftest)" \
    "  9) Menu multi-akun ringkas (menu)" \
    "  0) Keluar" \
    "============================================================"

printf 'Pilih menu [0-9]: '
IFS= read -r choice || exit 1
case "$choice" in
    1) run_stage envcheck ;;
    2) run_stage inspect ;;
    3) run_stage auto ;;
    4) run_stage initial ;;
    5) run_stage add-ultra ;;
    6) run_stage strip-base ;;
    7) run_stage cleanup ;;
    8) run_stage selftest ;;
    9) run_stage menu ;;
    0) printf 'Keluar.\n'; exit 0 ;;
    *) printf 'Pilihan tidak valid.\n' >&2; exit 1 ;;
esac
