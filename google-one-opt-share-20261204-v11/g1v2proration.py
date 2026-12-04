# -*- coding: utf-8 -*-
"""g1v2proration.py — Menguji hasil prorata g1.20tb.v2 dari langganan Pro yang aktif

Hanya membuka layar pembayaran dan membaca teks halaman, tidak pernah mengklik tombol Langganan.
mode 1 = TIME_PRORATION (prorata berdasarkan sisa waktu langganan lama)

Penggunaan:
    py g1v2proration.py                 # Default g1.20tb.v2, mode 1
    py g1v2proration.py --sku g1.30tb   # Ganti target SKU
    py g1v2proration.py --mode 5        # Ganti mode prorata
"""
import argparse, json, time, re
import ultra0_opt as U


def sheet_text():
    ns = [n["text"] for n in U.nodes(U.ui_xml()) if n["text"].strip()]
    return " | ".join(ns)


def parse(txt):
    out = {"raw": txt}
    CUR = r"(US\$|JP\$|JP¥|NT\$|HK\$|TRY|₺|₹|£|€)"
    m = re.search(r"今天[^|]{0,40}?" + CUR + r"\s?([\d,]+\.?\d*)", txt)
    if not m:
        m = re.search(CUR + r"\s?([\d,]+\.?\d*)\s*\|?\s*\d+\s*天", txt)
    if m:
        out["first_price"] = m.group(0).strip().rstrip("|").strip()
    else:
        c = re.findall(CUR + r"\s?([\d,]+\.?\d*)", txt)
        if c:
            out["first_price"] = min(c, key=lambda x: float(x[1].replace(",", "")))[0] + \
                                 min(c, key=lambda x: float(x[1].replace(",", "")))[1]
    m = re.search(r"(\d+)\s*天（包含[^）]*?折算出的\s*(\d+)\s*天", txt)
    if m:
        out["total_days"] = int(m.group(1))
        out["prorated_days"] = int(m.group(2))
    else:
        m = re.search(r"(\d+)\s*天", txt)
        if m:
            out["total_days"] = int(m.group(1))
    out["dates"] = re.findall(r"开始日期：(\d{4}年\d{1,2}月\d{1,2}日)", txt)
    out["prices"] = re.findall(CUR + r"\s?[\d,]+\.?\d*/month", txt)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sku", default="g1.20tb.v2")
    ap.add_argument("--mode", type=int, default=1)
    ap.add_argument("--serial", default="")
    ap.add_argument("--wait", type=int, default=45)
    a = ap.parse_args()

    U.ensure_adb(); U.ensure_device(a.serial); U.ensure_root()
    U.ensure_network(); U.ensure_frida_server(); U.ensure_module_apk()

    info = U.read_purchase_token()
    if not info:
        print("!! purchaseToken tidak terbaca, akun ini belum memiliki langganan aktif"); return
    print()
    print(f"  Langganan saat ini : {info.get('productId')}")
    print(f"  Nomor pesanan      : {info.get('orderId')}")
    print(f"  token              : {(info.get('token') or '')[:36]}... ({len(info.get('token') or '')}B)")
    print(f"  Produk target      : {a.sku}")
    print(f"  Mode prorata       : {a.mode} " +
          {1: "TIME_PRORATION (prorata waktu)", 2: "CHARGE_PRORATED_PRICE (bayar selisih)",
           3: "WITHOUT_PRORATION (tanpa prorata)", 4: "DEFERRED (berlaku setelah lama berakhir)",
           5: "CHARGE_FULL_PRICE (tagih penuh langsung)"}.get(a.mode, "?"))
    print()

    pid = U.launch_app()
    if not pid:
        print("!! Google One gagal dibuka"); return

    res = U.run_upgrade(pid, a.sku, info["token"], mode=a.mode, offer_id="", wait=a.wait)
    lc = res.get("launched") or {}
    print()
    if lc.get("code") != 0:
        print(f"!! Layar pembayaran tidak terbuka code={lc.get('code')} msg={lc.get('msg')}")
        for e in res.get("errors", [])[:6]:
            print("   ", e)
        return

    q = {}
    for _ in range(5):
        time.sleep(2)
        q = parse(sheet_text())
        if q.get("first_price"):
            break

    print("-- Ringkasan Layar Pembayaran --")
    if not q.get("first_price"):
        print("  Harga belum terbaca, halaman mungkin masih dimuat")
    else:
        print(f"  Tagihan awal   : {q['first_price']}")
    if q.get("total_days"):
        t = q["total_days"]; p = q.get("prorated_days", 0)
        print(f"  Masa berlaku   : {t} hari")
        if p:
            print(f"  Prorata        : termasuk {p} hari dari langganan Pro saat ini")
            print(f"  Siklus baru    : {t - p} hari ({a.sku} itu sendiri)")
            print(f"  Tambahan bersih: {p} hari")
    for i, d in enumerate(q.get("dates") or [], 1):
        pr = (q.get("prices") or [""] * 9)[i - 1] if q.get("prices") else ""
        print(f"  Tahap ke-{i}     : {d}  {pr}")
    print()
    print("-- Teks Asli Layar Pembayaran --")
    print("  " + (q.get("raw") or "")[:900])
    print()
    print("Skrip tidak mengklik tombol Langganan. Silakan konfirmasi sendiri setelah mengecek.")
    json.dump(q, open("g1v2proration_result.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
