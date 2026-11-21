"""setup_env.py —— siapkan lingkungan eksekusi dalam satu langkah (Python + frida + adb + koneksi perangkat/emulator)

Melakukan 4 tugas:
  1. Memeriksa versi Python
  2. Memasang frida 16.5.9 (wajib untuk inject script; 17.x menghapus Java bridge sehingga tidak kompatibel)
  3. Mencari adb: variabel lingkungan ADB_PATH → lokasi umum / PATH → jika tidak ada, unduh platform-tools otomatis
  4. Menyambungkan perangkat/emulator lalu menjalankan cek otomatis dengan ultra0.py --check

Cara pakai: jalankan ./Instal_lingkungan.sh, atau python3 setup_env.py
"""
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
IS_WINDOWS = platform.system() == "Windows"
IS_MAC = platform.system() == "Darwin"

ADB_CANDIDATES = [
    os.environ.get("ADB_PATH", ""),
    # Linux / macOS
    os.path.expanduser("~/Android/Sdk/platform-tools/adb"),
    os.path.expanduser("~/Library/Android/sdk/platform-tools/adb"),
    "/opt/homebrew/bin/adb",
    "/usr/local/bin/adb",
    "/usr/bin/adb",
    # Windows / MuMu
    r"C:\Program Files\Netease\MuMuPlayer-12.0\shell\adb.exe",
    r"C:\Program Files\Netease\MuMuPlayerGlobal-12.0\shell\adb.exe",
    r"C:\Program Files (x86)\Netease\MuMuPlayer-12.0\shell\adb.exe",
    r"D:\Program Files\Netease\MuMu\nx_main\adb.exe",
    r"D:\Program Files\Netease\MuMu\nx_device\12.0\shell\adb.exe",
    r"C:\Program Files\Netease\MuMu\nx_main\adb.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"),
    os.path.expandvars(r"%USERPROFILE%\AppData\Local\Android\Sdk\platform-tools\adb.exe"),
]

if IS_WINDOWS:
    PLATFORM_TOOLS_URL = "https://dl.google.com/android/repository/platform-tools-latest-windows.zip"
elif IS_MAC:
    PLATFORM_TOOLS_URL = "https://dl.google.com/android/repository/platform-tools-latest-darwin.zip"
else:
    PLATFORM_TOOLS_URL = "https://dl.google.com/android/repository/platform-tools-latest-linux.zip"


def step(msg):
    print(f"\n▶ {msg}", flush=True)


def ok(msg):
    print(f"   ✅ {msg}", flush=True)


def warn(msg):
    print(f"   ⚠️  {msg}", flush=True)


def die(msg):
    print(f"\n❌ {msg}", flush=True)
    sys.exit(1)


def check_python():
    step("Memeriksa Python")
    v = sys.version_info
    print(f"   {platform.python_version()}  ({platform.architecture()[0]})")
    if v < (3, 9):
        die("Versi Python terlalu rendah, harap pasang 3.10 atau lebih baru: https://www.python.org/downloads/")
    ok("Python memenuhi syarat")


def install_frida():
    step("Memasang frida 16.5.9 (wajib untuk inject)")
    try:
        import frida
        if frida.__version__.startswith("16."):
            ok(f"frida {frida.__version__} sudah terpasang")
            return
        warn(f"Saat ini terpasang frida {frida.__version__}, versi 17.x tidak kompatibel, sedang downgrade…")
    except Exception:
        pass

    cmds = [
        [sys.executable, "-m", "pip", "install", "--no-cache-dir", "frida==16.5.9"],
        [sys.executable, "-m", "pip", "install", "--no-cache-dir", "--break-system-packages", "frida==16.5.9"],
        [sys.executable, "-m", "pip", "install", "--no-cache-dir",
         "-i", "https://pypi.tuna.tsinghua.edu.cn/simple", "frida==16.5.9"],
    ]
    for c in cmds:
        print("   " + " ".join(c[2:]))
        r = subprocess.run(c, capture_output=True, text=True, errors="ignore")
        if r.returncode == 0:
            break
        err_lines = (r.stderr or r.stdout).strip().splitlines()
        if err_lines:
            print("   " + err_lines[-1][:160])
    try:
        import importlib
        import frida
        importlib.reload(frida)
        ok(f"Berhasil memasang frida {frida.__version__}")
    except Exception as e:
        die(f"Gagal memasang frida: {e}\n   Coba pasang manual: pip3 install frida==16.5.9")


def download_platform_tools():
    dest = BASE / "platform-tools"
    print(f"   Mengunduh platform-tools ke {dest}")
    tmp = Path(tempfile.gettempdir()) / "platform-tools.zip"
    with urllib.request.urlopen(PLATFORM_TOOLS_URL, timeout=180) as r, open(tmp, "wb") as f:
        f.write(r.read())
    with zipfile.ZipFile(tmp) as z:
        z.extractall(BASE)
    tmp.unlink(missing_ok=True)
    adb = dest / ("adb.exe" if IS_WINDOWS else "adb")
    if adb.exists():
        if not IS_WINDOWS:
            adb.chmod(0o755)
        ok(f"platform-tools siap digunakan: {adb}")
        return str(adb)
    die(f"platform-tools sudah diekstrak tetapi {adb.name} tidak ditemukan")


def find_adb():
    step("Mencari adb")
    w = shutil.which("adb")
    if w:
        ok(f"Menggunakan {w} dari PATH")
        return w
    for c in ADB_CANDIDATES:
        if not c or c in ("adb", "adb.exe"):
            continue
        if Path(c).exists():
            ok(f"Menggunakan {c}")
            return c
    warn("adb tidak ditemukan, mulai mengunduh otomatis")
    return download_platform_tools()


def connect_emulator(adb):
    step("Menyambungkan perangkat / emulator")
    ports = ["16384", "7555", "16416", "21503", "62001"]
    for p in ports:
        subprocess.run([adb, "connect", f"127.0.0.1:{p}"], capture_output=True, text=True, errors="ignore")
    out = subprocess.run([adb, "devices"], capture_output=True, text=True, errors="ignore").stdout
    devices = [l.split("\t")[0] for l in out.splitlines()[1:] if "\tdevice" in l]
    if not devices:
        warn("Belum ada perangkat yang terhubung. Pastikan perangkat/emulator sudah menyala dan debugging ADB aktif di Pengaturan")
        print("   " + out.strip().replace("\n", "\n   "))
        return None
    ok(f"Terhubung ke: {', '.join(devices)}")
    return devices[0]


def run_check(adb, serial):
    step("Menjalankan cek otomatis lingkungan (ultra0.py --check)")
    env = dict(os.environ)
    env["ADB_PATH"] = adb
    env["PYTHONIOENCODING"] = "utf-8"
    r = subprocess.run([sys.executable, "ultra0.py", "--check"], cwd=str(BASE),
                       env=env, capture_output=True, encoding="utf-8", errors="ignore")
    print(r.stdout.strip() or r.stderr.strip())
    return r.returncode == 0


def main():
    print("=" * 60)
    print("  Google Ultra / Pro Satu Klik · Pengaturan Lingkungan")
    print("=" * 60)
    check_python()
    install_frida()
    adb = find_adb()
    serial = connect_emulator(adb)

    if serial:
        good = run_check(adb, serial)
        print("\n" + "=" * 60)
        if good:
            print("  ✅ Lingkungan sudah siap, silakan jalankan ./2_Pro_12_bulan_Langkah_1.sh untuk mulai aktivasi")
        else:
            print("  ⚠️  Pengecekan otomatis belum lolos semua, lihat saran di atas (biasanya karena Play Store belum dibuka)")
        print("=" * 60)
    else:
        print("\nPastikan perangkat/emulator menyala dan debugging ADB aktif, lalu jalankan script ini lagi.")


if __name__ == "__main__":
    main()
