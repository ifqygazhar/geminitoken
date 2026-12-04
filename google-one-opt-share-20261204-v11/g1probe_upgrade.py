# -*- coding: utf-8 -*-
"""g1probe_upgrade.py — Pengujian upgrade berbasis langganan aktif: buka layar pembayaran upgrade satu per satu

Hanya membuka dan memeriksa, **tidak pernah mengklik langganan**. Setiap kali selesai langsung ditutup.
Klasifikasi hasil:
  PULLED  Layar pembayaran berhasil dibuka (menampilkan harga / tanggal mulai)
  REFUSED Play menolak perubahan paket langganan
  NOPROD  Hasil query produk kosong (SKU tidak ada)
  SILENT  launch code=0 tetapi halaman tidak berubah
"""
import argparse, json, time, re
import ultra0_opt as U

CANDIDATES = [
    # Variasi SKU Ultra harga normal
    "g1.20tb", "g1.20tb.v2", "g1.play.20tb",
    "g1.ai.pro", "g1.play.ai.pro", "g1.ai.ultra", "g1.30tb",
    # Paket diskon Ultra 20TB
    "g1.20tb.3months_ip_75p.acq", "g1.20tb.3months_ip_80p.acq",
    "g1.20tb.3months_ip_90p.acq",
    "g1.20tb.3months_ip_75p", "g1.20tb.3months_ip_80p",
    "g1.20tb.3months_ip_90p",
    # Paket diskon Ultra 30TB
    "g1.ai.ultra.3months_ip_75p.acq", "g1.ai.ultra.3months_ip_90p.acq",
    "g1.30tb.3months_ip_75p.acq", "g1.30tb.3months_ip_90p.acq",
    # Varian .ai
    "g1.20tb.ai", "g1.30tb.ai",
    # Ekstensi 12month / eft
    "g1.play.20tb.12month", "g1.play.30tb.12month", "g1.play.ai.pro.12month",
    "g1.20tb.12months_eft", "g1.30tb.12months_eft",
    "g1.20tb.1month_eft", "g1.30tb.1month_eft",
    # Kapasitas besar lainnya (kelompok pembanding)
    "g1.5tb", "g1.10tb", "g1.2tb.ai", "g1.2tb",
]


def classify(txt):
    if not txt:
        return "SILENT", ""
    if "无法更改" in txt or "无法变更" in txt:
        return "REFUSED", txt[:80]
    if ("开始日期" in txt and ("¥" in txt or "US$" in txt or "TRY" in txt
                               or "₹" in txt or "HK$" in txt or "£" in txt)):
        m = re.search(r"((?:US\$|JP¥|HK\$|TRY|₹|£)?\s?[\d,]+)\s*/?\s*(?:month|个月)?", txt)
        return "PULLED", txt[:120]
    if "错误" in txt:
        return "ERROR", txt[:80]
    return "SILENT", txt[:80]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--serial", default="")
    ap.add_argument("--wait", type=int, default=16)
    ap.add_argument("--mode", type=int, default=5,
                    help="Mode prorasi, default 5=CHARGE_FULL_PRICE (1/2/3/4 mungkin ditolak Play)")
    ap.add_argument("--out", default="g1probe_upgrade_result.json")
    a = ap.parse_args()

    U.ensure_adb(); U.ensure_device(a.serial); U.ensure_root()
    U.ensure_network(); U.ensure_frida_server(); U.ensure_module_apk()

    info = U.read_purchase_token()
    if not info:
        print("!! Tidak ada langganan aktif, tidak dapat melakukan probe upgrade"); return
    print(f"Akun={U.current_account()}  Langganan saat ini={info['productId']}  "
          f"Pesanan={info['orderId']}", flush=True)

    results = {}
    pid = U.launch_app()
    if not pid:
        print("!! Aplikasi gagal dibuka"); return

    for i, sku in enumerate(CANDIDATES, 1):
        print(f"\n[{i}/{len(CANDIDATES)}] {sku}", flush=True)

        # Pastikan Google One di latar depan agar getActivity() menemukan Activity
        U.sh("shell", "am force-stop com.android.vending")
        U.sh("shell", f"monkey -p {U.PKG} -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1")
        time.sleep(4)
        live = U.sh("shell", f"pidof {U.PKG}").strip()
        if not live.isdigit():
            pid = U.launch_app()
            if not pid:
                results[sku] = ("NOAPP", "Google One gagal dibuka")
                print("   NOAPP", flush=True)
                continue
        else:
            pid = int(live.split()[0])

        try:
            r = U.run_upgrade(pid, sku, info["token"], mode=a.mode,
                              offer_id="", wait=a.wait)
        except Exception as e:
            print(f"   Galat injeksi {e}", flush=True)
            results[sku] = ("EXC", str(e)[:60])
            continue

        lc = r.get("launched") or {}
        errs = r.get("errors", [])
        if lc.get("code") != 0:
            if any(e.get("ev") == "no_activity" for e in errs):
                kind = "NOACT"
            elif any(e.get("ev") == "no_prod" for e in errs):
                kind = "NOPROD"
            else:
                kind = "NOLAUNCH"
            results[sku] = (kind, str(lc or errs)[:80])
            print(f"   {kind}", flush=True)
        else:
            time.sleep(4)
            kind, txt = classify(U.screen_text())
            results[sku] = (kind, txt)
            print(f"   {kind}  {txt[:90]}", flush=True)
            # Jangan pernah klik langganan: langsung tutup paksa Play Store
            U.sh("shell", "am force-stop com.android.vending")
            time.sleep(1)

    print("\n########## Ringkasan ##########")
    for kind in ("PULLED", "REFUSED", "NOPROD", "SILENT", "ERROR", "NOLAUNCH", "EXC"):
        items = [k for k, v in results.items() if v[0] == kind]
        if not items:
            continue
        print(f"\n--- {kind} ({len(items)}) ---")
        for k in items:
            print(f"  {k:46s} {results[k][1][:70]}")
    json.dump(results, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nTersimpan di {a.out}")


if __name__ == "__main__":
    main()
