#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Frontend CLI interaktif Plan A (Bahasa Indonesia).

Menyediakan panduan berbahasa Indonesia, manajemen alias akun, penjadwalan tahap,
cek lingkungan, selftest offline, dan pembersihan Frida.

Penggunaan:
  python3 plan_a_launcher.py --stage menu
  python3 plan_a_launcher.py --stage envcheck
  python3 plan_a_launcher.py --stage inspect | auto | initial | add-ultra | strip-base
  python3 plan_a_launcher.py --stage selftest
  python3 plan_a_launcher.py --stage cleanup
  python3 plan_a_launcher.py --stage docs
"""

import argparse
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
REPORT = BASE / "multiline-ultra-report"
MAIN = BASE / "multiline_ultra.py"
MENU = BASE / "plan_a_menu.py"
ENVCHECK = BASE / "plan_a_envcheck.py"
MODULE_APK = BASE / "modules" / "module_910.apk"
GUIDE = BASE / "PANDUAN_PENGGUNAAN.md"

ALIAS_RULE = r"[A-Za-z0-9_-]+"
DEFAULT_ALIAS = "acc1"


def console():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def rule(char="=", width=64):
    print(char * width)


def banner(title, lines=()):
    rule()
    print("  " + title)
    if lines:
        rule("-", 64)
        for line in lines:
            print("  " + line)
    rule()


def existing_states():
    if not REPORT.is_dir():
        return []
    return sorted(path.name for path in REPORT.glob("*.json"))


def run_py(args):
    # Flush buffer proses ini agar urutan stdout subproses rapi
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except (AttributeError, ValueError):
        pass
    rc = subprocess.call([sys.executable] + [str(item) for item in args], cwd=str(BASE))
    try:
        sys.stdout.flush()
    except (AttributeError, ValueError):
        pass
    return rc


def ask_alias(require_existing=False):
    """Alias = kode pendek akun untuk memisahkan file state."""
    print("  Apa itu alias: kode pendek untuk akun Google ini guna memisahkan file state.")
    print("    Contoh: acc1, acc2, work-01 (hanya huruf, angka, garis bawah, atau tanda hubung).")
    print("    Gunakan alias yang sama saat melanjutkan tahap; ganti alias jika berganti akun.")
    print("    Tekan Enter langsung = memakai alias default %s." % DEFAULT_ALIAS)
    names = existing_states()
    if names:
        print("  File state yang sudah ada: %s" % ", ".join(names))
    else:
        print("  Belum ada file state (belum pernah menjalankan tahap order di folder ini).")
    print()

    for _ in range(3):
        try:
            answer = input("Masukkan alias: ").strip()
        except EOFError:
            answer = ""
        if not answer:
            answer = DEFAULT_ALIAS
            print("  (Enter -> menggunakan alias default %s)" % answer)
        if re.fullmatch(ALIAS_RULE, answer):
            state = REPORT / (answer + ".json")
            if require_existing and not state.is_file():
                print("  [X] File %s tidak ditemukan; langkah sebelumnya belum dijalankan atau alias salah." % state.name)
                print("      Selesaikan langkah sebelumnya dulu, atau gunakan alias yang sama.")
                return ""
            return answer
        print("  [!] Alias hanya boleh huruf, angka, garis bawah, tanda hubung, dan tidak boleh kosong.")
    print("  [X] Terlalu banyak input salah, keluar.")
    return ""


# --------------------------------------------------------------------------- Tahapan

def stage_envcheck():
    banner("01 Cek & Perbaiki Lingkungan", [
        "Memeriksa Python / frida / adb / perangkat / ROOT / Play Store / Google One / modul Billing",
        "Perbaikan otomatis: versi frida, ADB_PATH, pra-unduh frida-server, direktori state",
    ])
    rc = run_py([ENVCHECK, "--fix", "--prefetch-frida-server"])
    print()
    if rc == 0:
        print("  [OK] Lingkungan siap. Lanjutkan ke cek baca-saja (inspect) untuk melihat Offer.")
    else:
        print("  [!] Masih ada item yang gagal, ikuti petunjuk [X] di atas lalu jalankan ulang.")
    return rc


def stage_selftest():
    banner("07 Cek Mandiri Offline (Tanpa Perangkat)", [
        "Unit test + kompilasi sintaks + keutuhan APK modul Billing",
        "Jalankan ini saat pindah komputer atau memverifikasi integritas file",
    ])
    print("[1/3] Unit test")
    rc = run_py(["-m", "unittest", "discover", "-s", "tests", "-v"])
    if rc != 0:
        print("\n  [X] Unit test gagal.")
        return rc

    print("\n[2/3] Kompilasi sintaks")
    rc = run_py(["-m", "py_compile", "multiline_ultra.py", "plan_a_device.py",
                 "plan_a_menu.py", "plan_a_envcheck.py", "plan_a_launcher.py"])
    if rc != 0:
        print("\n  [X] Kompilasi sintaks gagal, lihat nama file dan nomor baris di atas.")
        return rc
    print("      [OK] Kelima file .py berhasil dikompilasi")

    print("\n[3/3] Keutuhan APK modul Billing")
    if not MODULE_APK.is_file():
        print("  [X] File %s tidak ditemukan" % MODULE_APK)
        return 1
    try:
        with zipfile.ZipFile(MODULE_APK) as archive:
            broken = archive.testzip()
    except Exception as exc:  # noqa: BLE001
        print("  [X] APK tidak dapat dibaca: %s" % exc)
        return 1
    if broken:
        print("  [X] Entri di dalam APK rusak: %s" % broken)
        return 1
    print("      [OK] modules/module_910.apk utuh (%d byte)" % MODULE_APK.stat().st_size)

    print()
    print("  [OK] Cek offline berhasil semua. Untuk cek perangkat, jalankan: python3 plan_a_launcher.py --stage envcheck")
    return 0


def stage_cleanup():
    banner("99 Pembersihan Proses & Cache", [
        "Menghentikan frida di perangkat, hapus library.db sementara di /data/local/tmp, bersihkan cache lokal",
        "File state akun (multiline-ultra-report/*.json) TIDAK dihapus",
        "Gunakan jika skrip sebelumnya terhenti paksa atau frida-server gagal dijalankan",
    ])
    import plan_a_envcheck as env

    adb = env.find_adb()
    if adb:
        env.ADB = adb
        env.SERIAL = None
        code, out, _err = env.run([adb, "devices"], timeout=30)
        serials = []
        if code == 0:
            for line in out.splitlines()[1:]:
                parts = line.split()
                if len(parts) >= 2 and parts[1] == "device":
                    serials.append(parts[0])
        if not serials:
            print("  [!] Tidak ada perangkat aktif, melewati pembersihan sisi perangkat.")
        for serial in serials:
            print("  Perangkat %s" % serial)
            env.run([adb, "-s", serial, "shell",
                     "ps -A | grep frida | awk '{print $2}' | xargs -r kill -9"], timeout=30)
            env.run([adb, "-s", serial, "shell",
                     "rm -f /data/local/tmp/plan_a_library_live.db"], timeout=30)
            print("      [OK] Proses frida dihentikan & library.db sementara dihapus")
    else:
        print("  [!] adb tidak ditemukan, hanya membersihkan cache lokal.")

    print()
    print("  Membersihkan cache lokal:")
    import shutil as _shutil
    for path in (BASE / "__pycache__", BASE / "tests" / "__pycache__"):
        _shutil.rmtree(path, ignore_errors=True)
    for name in ("library-live.db",):
        target = REPORT / name
        if target.exists():
            target.unlink()
    print("      [OK] __pycache__ & library-live.db lokal dibersihkan (cache .runtime dipertahankan)")
    print()
    names = existing_states()
    print("  File state yang dipertahankan: %s" % (", ".join(names) if names else "(tidak ada)"))
    print()
    print("  [OK] Pembersihan selesai.")
    return 0


def stage_docs():
    if not GUIDE.is_file():
        print("  [X] File PANDUAN_PENGGUNAAN.md tidak ditemukan.")
        return 1
    try:
        os.startfile(str(GUIDE))  # type: ignore[attr-defined]
    except Exception as exc:  # noqa: BLE001
        print("  [!] Gagal membuka otomatis (%s), buka manual file ini: %s" % (exc, GUIDE))
        return 1
    print("  PANDUAN_PENGGUNAAN.md dibuka dengan aplikasi default")
    return 0


def stage_menu(base_sku=""):
    banner("Menu Utama Plan A", [
        "Penyimpanan Dasar + Gmail -> Dasar + AI Ultra -> AI Ultra",
        "Langkah 1 mengecek paket dasar tersedia; hanya membuka checkout Play, tidak menekan beli",
    ])
    cmd = [MENU]
    if base_sku:
        cmd.extend(["--base-sku", base_sku])
    return run_py(cmd)


def stage_inspect(base_sku=""):
    banner("02 Cek Baca-Saja: Daftar Offer + Langganan Aktif", [
        "Tidak membeli & tidak membuka checkout, hanya melihat paket dasar, Gmail & Ultra Offer akun saat ini",
        "Jika Offer muncul, artinya perangkat, ROOT, frida, dan modul Billing sudah siap",
    ])
    cmd = [MAIN, "--stage", "inspect", "--state", REPORT / "_inspect.json"]
    if base_sku:
        cmd.extend(["--base-sku", base_sku])
    rc = run_py(cmd)
    print()
    if rc == 0:
        print("  [OK] Pengecekan selesai. Untuk mulai: akun baru jalankan 04 -> 05 -> 06, atau langsung auto (03).")
    else:
        print("  [!] Pengecekan gagal. Penyebab umum:")
        print("      - Perangkat belum terpasang Google One atau belum login akun target")
        print("      - ROOT belum aktif / frida-server terblokir")
        print("      - Versi Play Store terlalu lama untuk Offer Billing 9.1.0")
        print("      Jalankan python3 plan_a_launcher.py --stage envcheck untuk melihat detailnya.")
    return rc


STAGE_TEXT = {
    "initial": {
        "title": "04 Langkah 1: Penyimpanan Dasar + Gmail Add On",
        "lines": [
            "Skrip mengecek paket penyimpanan dasar yang tersedia (mis. g1.30gb / g1.100gb / g1.200gb / g1.2tb) untuk dipilih",
            "Checkout akan memuat: paket dasar pilihan + g1.workspace_addon",
            "Periksa: tagihan hari ini, promo masing-masing item, dan total tagihan berikutnya",
            "Setelah beli manual, ketik y di terminal agar skrip memeriksa pesanan dan menyimpan state",
            "Gunakan langkah ini hanya pada akun yang belum memiliki langganan Google One",
        ],
        "prompt": "Masukkan alias akun ini (mis. acc1):",
    },
    "add-ultra": {
        "title": "05 Langkah 2: Pertahankan Dasar, Ganti Gmail ke AI Ultra",
        "lines": [
            "Checkout akan memuat: paket dasar dari Langkah 1 + ganti g1.workspace_addon menjadi g1.ai.pro",
            "Mode penggantian: WITHOUT_PRORATION (penggantian tingkat Item)",
            "Periksa: paket dasar tetap ada, Gmail diganti, tanggal aktif Ultra, total hari ini & berikutnya",
            "Syarat: alias yang sama sudah menyelesaikan Langkah 1 (atau punya langganan gabungan di perangkat)",
        ],
        "prompt": "Masukkan alias akun (sama dengan Langkah 1):",
    },
    "strip-base": {
        "title": "06 Langkah 3: Lepas Penyimpanan Dasar, Sisakan AI Ultra",
        "lines": [
            "Checkout hanya menyertakan g1.ai.pro (paket dasar dari Langkah 1 dilepas)",
            "Periksa: paket dasar dihapus, total hari ini, harga lanjutan, tanggal berlaku",
            "Setelah selesai, cek Play Store -> Langganan bahwa tagihan berikutnya hanya berisi Ultra",
            "Syarat: alias yang sama sudah menyelesaikan Langkah 2",
        ],
        "prompt": "Masukkan alias akun (sama dengan Langkah 2):",
    },
    "auto": {
        "title": "03 Alur Lengkap 3 Tahap: Dasar+Gmail -> Dasar+Ultra -> Ultra Saja",
        "lines": [
            "Menjalankan berurutan: initial -> add-ultra -> strip-base",
            "Langkah 1 menampilkan paket dasar yang tersedia untuk dipilih, lalu dipakai di langkah berikutnya",
            "Setiap tahap membuka checkout; setelah konfirmasi manual, ketik y di terminal untuk lanjut",
            "Skrip tidak menekan tombol beli otomatis; gunakan pada akun tanpa langganan Google One",
        ],
        "prompt": "Masukkan alias untuk akun ini (mis. acc1):",
    },
}


def _recorded_base_sku(state_path):
    try:
        import multiline_ultra as mu
        return mu.resolve_base_sku_from_state(mu.StateStore(state_path).load())
    except Exception:
        return ""


def run_stage(stage, base_sku=""):
    text = STAGE_TEXT[stage]
    banner(text["title"], text["lines"])
    print()
    print(text["prompt"])

    need_exist = stage in ("add-ultra", "strip-base")
    alias = ask_alias(require_existing=False)
    if not alias:
        return 1
    state = REPORT / (alias + ".json")
    if stage == "initial" and state.is_file():
        print("  [!] Alias ini sudah punya file state; mengulang initial akan menimpa token terbaru: %s" % state.name)
    print("  File state: multiline-ultra-report/%s.json" % alias)
    if need_exist:
        recorded = _recorded_base_sku(state)
        if recorded:
            print("  Paket dasar tercatat: %s" % recorded)
        elif not state.is_file():
            print("  [i] Belum ada file state lokal, akan memulihkan otomatis dari langganan aktif di perangkat.")
    print()

    cmd = [MAIN, "--stage", stage, "--state", state]
    if base_sku:
        cmd.extend(["--base-sku", base_sku])
    rc = run_py(cmd)
    print()
    if rc == 0:
        if stage == "auto":
            print("  [OK] Ketiga tahap selesai diverifikasi dan disimpan.")
            print("       Cek Play Store -> Langganan: pastikan tagihan berikutnya hanya berisi Ultra.")
        elif stage == "initial":
            print("  [OK] Langkah 1 selesai. Lanjut: python3 plan_a_launcher.py --stage add-ultra (alias %s)." % alias)
        elif stage == "add-ultra":
            print("  [OK] Langkah 2 selesai. Lanjut: python3 plan_a_launcher.py --stage strip-base (alias %s)." % alias)
        elif stage == "strip-base":
            print("  [OK] Langkah 3 selesai, seluruh alur Plan A untuk akun ini rampung.")
    elif rc == 2:
        print("  [!] Anda tidak mengetik y (atau membatalkan pilihan paket), proses dihentikan.")
        print("      Tahap yang sudah dibeli tetap tersimpan dan bisa dilanjutkan dengan alias %s." % alias)
    else:
        print("  [!] Keluar dengan kode %d, pesanan baru yang cocok tidak ditemukan; tidak lanjut ke tahap berikutnya." % rc)
        if stage == "strip-base":
            print("      Pelepasan paket dasar kadang baru efektif saat periode berjalan berakhir; cek halaman langganan Play Store.")
        else:
            print("      Jika state tidak cocok, pastikan langkah sebelumnya selesai dengan alias yang sama.")
    return rc


STAGES = {
    "menu": lambda base_sku="": stage_menu(base_sku),
    "envcheck": lambda base_sku="": stage_envcheck(),
    "inspect": lambda base_sku="": stage_inspect(base_sku),
    "auto": lambda base_sku="": run_stage("auto", base_sku),
    "initial": lambda base_sku="": run_stage("initial", base_sku),
    "add-ultra": lambda base_sku="": run_stage("add-ultra", base_sku),
    "strip-base": lambda base_sku="": run_stage("strip-base", base_sku),
    "selftest": lambda base_sku="": stage_selftest(),
    "cleanup": lambda base_sku="": stage_cleanup(),
    "docs": lambda base_sku="": stage_docs(),
}


def main(argv=None):
    console()
    parser = argparse.ArgumentParser(description="Frontend interaktif Plan A")
    parser.add_argument("--stage", required=True, choices=sorted(STAGES))
    parser.add_argument("--base-sku", default="",
                        help="Opsional: langsung tentukan SKU penyimpanan dasar (mis. g1.100gb)")
    args = parser.parse_args(argv)
    try:
        return STAGES[args.stage](args.base_sku.strip())
    except KeyboardInterrupt:
        print("\n  Dibatalkan oleh pengguna.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
