#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deteksi negara akun Play / perpindahan wilayah / verifikasi mata uang TRY

Penggunaan:
  python g1region.py detect        Baca negara akun saat ini + cek mata uang nyata via billing
  python g1region.py probe         Cek mata uang dan harga semua kandidat SKU
  python g1region.py switch TR     Ubah wilayah akun (tidak dapat dibatalkan, sekali per 12 bulan)
  python g1region.py watch         Polling mata uang hingga berubah ke wilayah target

Bergantung pada ultra0_opt.py di direktori yang sama.
"""
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import ultra0_opt as core

# Kandidat SKU 30TB Ultra — cek semua sekaligus untuk menemukan yang aktif
ULTRA_SKUS = [
    "g1.play.20tb", "g1.30tb", "g1.play.30tb",
    "g1.ai.ultra.30tb", "g1.play.ai.pro", "g1.ai.pro",
    "g1.2tb.ai.subs_variant",
]

PREFS_DIRS = [
    "/data/data/com.android.vending/shared_prefs",
    "/data/data/com.google.android.gms/shared_prefs",
    "/data/user/0/com.android.vending/shared_prefs",
    "/data/user/0/com.google.android.gms/shared_prefs",
]

COUNTRY_KEYS = ("country", "country_code", "play_country", "billing_country",
                "device_country", "account_country", "purchase_country")


def _su(cmd, timeout=30):
    """Jalankan dengan root; fallback ke shell biasa jika non-root"""
    if "uid=0" in core.sh("shell", "id"):
        return core.sh("shell", f"su -c '{cmd}'", timeout=timeout)
    return core.sh("shell", cmd, timeout=timeout)


# ---------- Pembacaan cache lokal ----------
def read_prefs_country():
    """Ekstrak kunci country dari shared_prefs Play / GMS, mengembalikan {key: value}"""
    out = {}
    for d in PREFS_DIRS:
        listing = _su(f"ls {d} 2>/dev/null")
        if not listing.strip():
            continue
        for f in listing.split():
            name = f.strip()
            if not name.endswith(".xml"):
                continue
            body = _su(f"cat {d}/{name} 2>/dev/null")
            if not body:
                continue
            for m in re.finditer(
                    r'name="([A-Za-z_]*country[A-Za-z_]*)"[^>]*>([^<]{1,24})<', body):
                key, val = m.group(1), m.group(2).strip()
                if val and val.lower() not in ("false", "true", "null"):
                    out.setdefault(key, val)
    return out


def read_props():
    """Petunjuk negara dari SIM / operator / lokal sistem"""
    keys = ("gsm.sim.operator.iso-country", "gsm.operator.iso-country",
            "ro.product.locale", "persist.sys.country", "ro.product.locale.region")
    out = {}
    for k in keys:
        v = core.sh("shell", f"getprop {k}").strip()
        if v:
            out[k] = v
    return out


def read_ip_country():
    """Lokasi IP keluar melalui Cloudflare trace"""
    try:
        r = core.sh("shell", "curl -s --max-time 8 https://www.cloudflare.com/cdn-cgi/trace")
        m = re.search(r"^loc=([A-Z]{2})$", r, re.M)
        if m:
            return m.group(1)
    except Exception:
        pass
    return None


# ---------- Pengujian billing ----------
def probe(cur_only=False):
    """Query semua SKU via billing, mengembalikan (setup_code, [offer...])"""
    pid = core.launch_app()
    if not pid:
        core.err("Gagal membuka Google One")
        return None, []
    plan = "20x" if cur_only else "20x"
    res = core.run_trial(pid, wait=40, plan=plan, list_only=True)
    return res.get("setup_code"), res.get("offers", [])


def summarize(offers):
    """Kelompokkan menurut mata uang untuk melihat wilayah akun dengan cepat"""
    by_cur = {}
    for o in offers:
        cur = o.get("cur") or "?"
        by_cur.setdefault(cur, []).append(o)
    for cur, items in sorted(by_cur.items()):
        print(f"\n  -- Mata uang {cur} ({len(items)} offer)")
        for o in items:
            micros = o.get("micros")
            try:
                amt = int(micros) / 1_000_000
            except Exception:
                amt = -1
            tag = "Gratis" if amt == 0 else f"{amt:,.2f}"
            print(f"     {o.get('product','?'):28s} {str(o.get('id')):24s} "
                  f"{str(o.get('period')):5s} {tag:>14s} {o.get('cur','')}")
    return by_cur


# ---------- Perpindahan wilayah ----------
def open_country_page():
    """Buka halaman pengaturan Negara/wilayah di Play Store"""
    core.sh("shell", "am start -n com.android.vending/"
                     "com.google.android.finsky.activities.MainActivity")
    time.sleep(4)
    # Avatar -> Pengaturan
    for label in ("账号", "Account", "设置", "Settings"):
        if core.tap_text(label):
            time.sleep(2)
    for label in ("通用", "General", "账号和设备偏好设置",
                  "Account and device preferences"):
        if core.tap_text(label):
            time.sleep(2)
    for label in ("国家/地区", "Country/region", "国家", "Country"):
        if core.tap_text(label):
            time.sleep(2)
            return True
    return False


def list_country_options():
    """Baca daftar opsi negara pada halaman saat ini"""
    xml = core.ui_xml()
    ns = [n for n in core.nodes(xml) if n["text"].strip()]
    return [n["text"] for n in ns]


def switch_country(target="TR"):
    """Ubah negara akun Play. Tidak dapat dibatalkan — hanya sekali setiap 12 bulan"""
    core.warn(f"Akan memindahkan negara akun Play ke {target}, tidak dapat diubah kembali selama 12 bulan")
    print()
    print("  Syarat sebelum berpindah wilayah:")
    print("    · Akun tidak memiliki langganan aktif dan tidak ada saldo tersisa")
    print("    · IP keluar sudah berada di negara target")
    print("    · Belum pernah berpindah negara dalam 12 bulan terakhir")
    print()
    if input("  Ketik yes untuk melanjutkan: ").strip().lower() != "yes":
        core.note("Dibatalkan")
        return False

    ipc = read_ip_country()
    core.note(f"Lokasi IP keluar saat ini: {ipc or 'tidak terbaca'}")
    if ipc and ipc != target:
        core.err(f"IP berada di {ipc}, bukan {target}. Hubungkan proxy negara target terlebih dahulu")
        return False

    if not open_country_page():
        core.err("Gagal membuka halaman Negara/wilayah, buka manual: Play Store -> Profil -> Setelan -> Umum -> "
                 "Preferensi akun dan perangkat -> Negara dan profil")
        core.dump_screen(with_index=True) if hasattr(core, "dump_screen") else None
        return False

    opts = list_country_options()
    core.note(f"Opsi di halaman: {opts[:12]}")
    names = {"TR": ("土耳其", "Türkiye", "Turkey"),
             "JP": ("日本", "Japan"),
             "US": ("美国", "United States")}.get(target, ())
    for label in names:
        if core.tap_text(label):
            time.sleep(3)
            core.ok(f"Terpilih {label}")
            break
    else:
        core.err(f"Tidak menemukan {names} di halaman, kemungkinan syarat pindah wilayah belum terpenuhi")
        return False

    # Halaman konfirmasi
    for label in ("继续", "Continue", "确认", "Confirm"):
        if core.tap_button_exact(label) or core.tap_text(label):
            time.sleep(4)
            break

    core.note("Permintaan pindah wilayah terkirim, tunggu berlaku di server (biasanya langsung, maks 48 jam)")
    core.note("Selanjutnya tambahkan metode pembayaran wilayah target agar layar pembayaran dapat digunakan")
    return True


# ---------- Titik masuk ----------
def cmd_detect():
    core.step("Membaca petunjuk negara akun")
    prefs = read_prefs_country()
    props = read_props()
    ipc = read_ip_country()

    print()
    core.note(f"Lokasi IP keluar : {ipc or 'tidak terbaca'}")
    for k, v in props.items():
        core.note(f"{k:28s}: {v}")
    if prefs:
        for k, v in prefs.items():
            core.note(f"prefs.{k:22s}: {v}")
    else:
        core.warn("Kunci country tidak ditemukan di prefs (mungkin perlu root atau nama kunci berbeda)")

    core.step("Menguji mata uang billing secara langsung (hasil paling akurat)")
    setup, offers = probe()
    if setup not in (0, None):
        core.err(f"setup code={setup} (3 = perangkat belum login akun Google)")
        return
    if not offers:
        core.warn("Tidak ada offer yang kembali, kemungkinan semua SKU tidak cocok")
        return
    by_cur = summarize(offers)
    print()
    for cur in by_cur:
        hint = {"TRY": "Wilayah Turki", "JPY": "Wilayah Jepang", "USD": "Wilayah AS",
                "EUR": "Wilayah Eropa", "GBP": "Wilayah Inggris", "HKD": "Wilayah Hong Kong"}.get(cur, "Wilayah tidak dikenal")
        core.ok(f"Mata uang tagihan akun = {cur} -> {hint}")


def cmd_probe():
    core.step("Memindai harga seluruh kandidat SKU")
    setup, offers = probe()
    if setup not in (0, None):
        core.err(f"setup code={setup}")
        return
    if not offers:
        core.warn("0 offer ditemukan, kandidat SKU tidak cocok dan perlu diperiksa ulang")
        return
    summarize(offers)
    zero = [o for o in offers if str(o.get("micros")) == "0"]
    print()
    core.ok(f"Total {len(offers)} offer, termasuk {len(zero)} offer gratis")
    for o in zero:
        core.note(f"  {o.get('product')} / {o.get('id')} / {o.get('period')} / "
                  f"{o.get('cur')}")


def cmd_switch(target):
    switch_country(target)


def cmd_watch(target="TR", minutes=10):
    core.step(f"Polling mata uang, menunggu berubah ke {target}")
    end = time.time() + minutes * 60
    while time.time() < end:
        setup, offers = probe()
        curs = {o.get("cur") for o in offers if o.get("cur")}
        core.note(f"[{time.strftime('%H:%M:%S')}] Mata uang={curs or 'kosong'}")
        want = {"TR": "TRY", "JP": "JPY", "US": "USD"}.get(target, target)
        if want in curs:
            core.ok(f"Sudah berlaku: {want}")
            return
        time.sleep(45)
    core.warn("Waktu habis, perpindahan wilayah mungkin masih diproses (maks 48 jam)")


def main():
    core.ADB = core.find_adb()
    core.ensure_device()
    core.ensure_root()

    arg = sys.argv[1:] or ["detect"]
    cmd = arg[0].lower()
    if cmd == "detect":
        cmd_detect()
    elif cmd == "probe":
        cmd_probe()
    elif cmd == "switch":
        cmd_switch((arg[1] if len(arg) > 1 else "TR").upper())
    elif cmd == "watch":
        cmd_watch((arg[1] if len(arg) > 1 else "TR").upper(),
                  int(arg[2]) if len(arg) > 2 else 10)
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
