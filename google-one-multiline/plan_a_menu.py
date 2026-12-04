"""Menu interaktif multi-akun Plan A (Bahasa Indonesia)."""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

from multiline_ultra import configure_console

STAGES = {
    "1": "inspect",
    "2": "auto",
    "3": "initial",
    "4": "add-ultra",
    "5": "strip-base",
}


def main(argv=None):
    configure_console()
    parser = argparse.ArgumentParser(description="Menu interaktif multi-akun Plan A")
    parser.add_argument("--base-sku", default="",
                        help="Opsional: langsung tentukan SKU penyimpanan dasar (mis. g1.100gb), kosongkan untuk memilih manual")
    args = parser.parse_args(argv)
    if os.name == "nt":
        os.system("title Menu Multi-Akun Plan A")
    base = Path(__file__).resolve().parent
    print("=" * 60)
    print("  Penyimpanan Dasar + Gmail -> Dasar + AI Ultra -> AI Ultra")
    print("  Langkah 1 cek paket dasar tersedia; tidak otomatis beli")
    print("=" * 60)
    print("\n  1. Lihat Offer dan langganan aktif (baca saja)")
    print("  2. Jalankan 3 tahap lengkap")
    print("  3. Lanjutkan dari Langkah 1 (initial)")
    print("  4. Lanjutkan dari Langkah 2 (add-ultra)")
    print("  5. Lanjutkan dari Langkah 3 (strip-base)")
    print("  0. Keluar\n")
    try:
        alias = input("Masukkan alias akun saat ini (huruf/angka/_/-): ").strip()
        if not re.fullmatch(r"[A-Za-z0-9_-]+", alias):
            print("Alias tidak valid: hanya boleh huruf, angka, garis bawah, atau tanda hubung, dan tidak boleh kosong.")
            return 1
        choice = input("Pilih menu [0-5]: ").strip()
        if choice == "0":
            print("Dibatalkan.")
            return 0
        if choice not in STAGES:
            print("Pilihan tidak valid, masukkan 0-5.")
            return 1
        state = Path("multiline-ultra-report") / (alias + ".json")
        print("File state: %s" % state)
        command = [
            sys.executable,
            str(base / "multiline_ultra.py"),
            "--stage", STAGES[choice],
            "--state", str(state),
        ]
        if args.base_sku.strip():
            command.extend(["--base-sku", args.base_sku.strip()])
        return subprocess.call(command, cwd=str(base))
    except (EOFError, KeyboardInterrupt):
        print("\nDibatalkan.")
        return 130
    finally:
        if sys.stdin.isatty():
            try:
                input("\nTekan Enter untuk keluar...")
            except (EOFError, KeyboardInterrupt):
                pass


if __name__ == "__main__":
    sys.exit(main())
