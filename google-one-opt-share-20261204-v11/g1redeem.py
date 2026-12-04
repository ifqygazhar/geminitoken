# -*- coding: utf-8 -*-
"""g1redeem.py — Membuka masa uji coba panjang melalui tautan promo penukaran Google One

Catatan: Paket uji coba 18 bulan bukan SKU Play, sehingga queryProductDetailsAsync tidak akan menemukannya.
Promo ini berasal dari mitra Google (Jio / Pixel / Chromebook / Samsung, dll.) berupa tautan:

    https://one.google.com/offer/XXXX
    https://one.google.com/redeem/XXXX

Tautan dibuka pada akun yang sudah masuk agar promo terpasang ke akun sebelum membuka layar pembayaran.

Penggunaan:
    py g1redeem.py --url "https://one.google.com/redeem/XXXX"
    py g1redeem.py --url "..." --to-cashier      # Buka layar pembayaran setelah penukaran
    py g1redeem.py --check                        # Periksa promo yang sudah terpasang pada akun
"""
import argparse, re, time
import ultra0_opt as U

PRO_UNITS = ["g1.2tb.ai.subs_variant", "g1.2tb.ai", "g1.5tb", "g1.5tb.ai"]
PROMO_PAT = re.compile(r"one\.google\.com/(?:offer|redeem)/[A-Za-z0-9_\-]+")


def dump(tag=""):
    ns = U.nodes(U.ui_xml())
    txt = " | ".join(n["text"].strip() for n in ns if n["text"].strip())
    if tag:
        print(f"  [{tag}] {txt[:400]}")
    return txt


def read_months(txt):
    """Ekstrak durasi uji coba dari teks halaman"""
    out = {}
    m = re.search(r"免费试用\s*(\d+)\s*(个月|年)", txt)
    if m:
        n = int(m.group(1))
        out["months"] = n * 12 if m.group(2) == "年" else n
        out["raw"] = m.group(0)
    m = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日", txt)
    if m:
        out["end_date"] = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    m = re.search(r"((?:US\$|JP¥|HK\$|TRY|₹|£)\s?[\d,]+)\s*/?\s*month", txt)
    if m:
        out["renew_price"] = m.group(1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", help="Tautan penukaran one.google.com/offer/... atau /redeem/...")
    ap.add_argument("--to-cashier", action="store_true", help="Buka layar pembayaran setelah penukaran untuk melihat durasi uji coba")
    ap.add_argument("--check", action="store_true", help="Hanya periksa promo yang sudah terpasang pada akun saat ini")
    ap.add_argument("--serial", default="")
    a = ap.parse_args()

    U.ensure_adb(); U.ensure_device(a.serial); U.ensure_root()
    U.ensure_network(); U.ensure_frida_server(); U.ensure_module_apk()

    print(f"\nAkun: {U.current_account()}")

    if a.check or not a.url:
        # Tampilkan semua offer keluarga Pro untuk melihat apakah ada yang lebih dari 12 bulan
        pid = U.launch_app()
        if not pid:
            print("!! Google One gagal dibuka"); return
        import json
        U.SCAN_PRODUCTS = 'var PRODUCTS=' + json.dumps(PRO_UNITS) + ';'
        r = U.run_trial(pid, wait=24, plan="20x", list_only=True)
        print("\nSemua offer keluarga AI Pro pada akun saat ini:")
        best = 0
        for o in r.get("offers", []):
            ph = " -> ".join(f"{p.get('fmt')}({p.get('period')})" for p in o.get("phases", []))
            print(f"  {o.get('product'):26s} {str(o.get('id')):26s} {ph}")
            for p in o.get("phases", []):
                if p.get("period") == "P1Y":
                    best = max(best, 12)
        print(f"\nMasa gratis terlama: {best} bulan" + (" (tidak ada paket 18 bulan, diperlukan tautan penukaran promo)"
                                             if best < 18 else ""))
        return

    if not PROMO_PAT.search(a.url):
        print("!! Format tautan tidak sesuai, bukan tautan one.google.com/offer atau /redeem")
        print("   Format yang benar: https://one.google.com/redeem/XXXX")
        return

    print(f"\nTautan penukaran: {a.url}")
    U.sh("shell", "am force-stop com.android.chrome")
    U.sh("shell", f"am start -n com.android.chrome/com.google.android.apps.chrome.Main "
                  f"-a android.intent.action.VIEW -d '{a.url}'")
    print("  Dibuka di Chrome, menunggu halaman dimuat...")

    seen = set()
    for i in range(20):
        time.sleep(3)
        t = dump()
        key = t[:120]
        if key and key not in seen:
            seen.add(key)
            info = read_months(t)
            if info:
                print(f"  +{(i+1)*3}s terbaca: {info}")
            else:
                print(f"  +{(i+1)*3}s {t[:220]}")
        if any(k in t for k in ("已兑换", "兑换成功", "领取成功", "已加入", "激活成功")):
            print("  ✅ Penukaran berhasil")
            break
        if any(k in t for k in ("无效", "已过期", "无法兑换", "不适用", "已使用")):
            print("  ❌ Penukaran gagal (lihat teks halaman di atas)")
            return

    if not a.to_cashier:
        print("\nTambahkan --to-cashier untuk langsung membuka layar pembayaran setelah penukaran")
        return

    print("\nProses penukaran selesai, membuka layar pembayaran untuk memeriksa durasi uji coba...")
    U.sh("shell", "am force-stop com.android.chrome; am force-stop com.android.vending")
    pid = U.launch_app()
    if not pid:
        print("!! Google One gagal dibuka"); return
    res = U.run_trial(pid, wait=28, plan="pro12", list_only=False)
    print("  launched:", (res.get("launched") or {}).get("code"))
    time.sleep(6)
    t = dump("Layar Pembayaran")
    info = read_months(t)
    print("\n  ── Ringkasan Layar Pembayaran ──")
    for k, v in info.items():
        print(f"    {k:12s} {v}")
    print("\n  Skrip tidak mengklik tombol langganan, silakan konfirmasi secara manual.")


if __name__ == "__main__":
    main()
