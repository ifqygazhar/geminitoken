# -*- coding: utf-8 -*-
"""g1stack.py — Menumpuk keempat offer gratis g1.2tb.ai.subs_variant secara berurutan

Urutan: 12months-eft -> 6months-eft -> 6months-eft-2 -> 6months-eft-ss-2026
Tahap pertama adalah "langganan baru", tiga tahap berikutnya adalah "upgrade tumpuk" (SubscriptionUpdateParams, mode 5).

Pengaman: hanya menggunakan core.confirm_zero() untuk konfirmasi — hanya mengklik tombol langganan
saat total bayar = 0 atau halaman menyatakan uji coba gratis tanpa tagihan hari ini;
nominal selain 0 tidak akan pernah diklik.

Setelah tiap tahap, langsung membaca subs_valid_until_time di library.db untuk memverifikasi tanggal kedaluwarsa.

Penggunaan:
    py g1stack.py                # Mulai dari tahap 1
    py g1stack.py --start 2      # Mulai dari tahap 2 (jika tahap 1 sudah aktif)
    py g1stack.py --dry          # Hanya cek ketersediaan keempat offer tanpa mengubah apa pun
"""
import argparse, os, sqlite3, subprocess, tempfile, time, datetime, json
import ultra0_opt as U

SKU = U.PRODUCT_PRO          # g1.2tb.ai.subs_variant
CHAIN = [
    ("12months-eft",        "Gratis 12 bulan"),
    ("6months-eft",         "Gratis 6 bulan"),
    ("6months-eft-2",       "Gratis 6 bulan (cadangan 1)"),
    ("6months-eft-ss-2026", "Gratis 6 bulan (cadangan 2)"),
]
DB = "/data/data/com.android.vending/databases/library.db"


def expiry():
    """Baca langsung library.db: mengembalikan (productId, orderId, tanggal_berakhir, auto_renew) atau None"""
    tmp = os.path.join(tempfile.gettempdir(), "g1stack.db")
    try:
        subprocess.run([U.ADB, "-s", U.SERIAL, "pull", DB, tmp],
                       capture_output=True, timeout=60)
        con = sqlite3.connect(tmp)
        acc = (U.current_account() or "").strip().lower()
        for a, doc, ar, vu, data in con.execute(
                "select account, doc_id, subs_auto_renewing, subs_valid_until_time, "
                "inapp_purchase_data from ownership where doc_id like 'subs:%'"):
            if acc and (a or "").strip().lower() != acc:
                continue
            try:
                j = json.loads(data or "{}")
            except Exception:
                j = {}
            d = "-"
            try:
                d = datetime.datetime.fromtimestamp(
                    int(vu) / 1000, datetime.timezone.utc).strftime("%Y-%m-%d")
            except Exception:
                pass
            con.close()
            return (j.get("productId") or doc, j.get("orderId"), d, ar)
        con.close()
    except Exception as e:
        print("   Gagal membaca database:", e)
    finally:
        try:
            os.unlink(tmp)
        except Exception:
            pass
    return None


def fmt_exp(e):
    return f"{e[2]} ({e[1]})" if e else "Tidak terbaca"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--serial", default="")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--wait", type=int, default=35)
    ap.add_argument("--password", default="", help="Kata sandi akun saat Play meminta verifikasi ulang")
    a = ap.parse_args()

    U.ensure_adb(); U.ensure_device(a.serial); U.ensure_root()
    U.ensure_network(); U.ensure_frida_server(); U.ensure_module_apk()

    acc = U.current_account()
    print(f"\nAkun    : {acc}")
    cur = expiry()
    print(f"Saat ini: {fmt_exp(cur)}")
    if cur and cur[2] == "-":
        print("(Belum ada langganan aktif, tahap 1 menggunakan langganan baru)")
    print()

    if a.dry:
        pid = U.launch_app()
        U.SCAN_PRODUCTS = 'var PRODUCTS=["' + SKU + '"];'
        r = U.run_trial(pid, wait=a.wait, plan="20x", list_only=True)
        seen = {o.get("id") for o in r.get("offers", [])}
        print("Offer yang tersedia pada SKU ini:")
        for o in r.get("offers", []):
            ph = " -> ".join(f"{x.get('fmt')}({x.get('period')})" for x in o.get("phases", []))
            print(f"  {str(o.get('id')):24s} {ph}")
        print("\nKetersediaan 4 tahap:")
        for off, desc in CHAIN:
            print(f"  {'✅' if off in seen else '❌'} {off:24s} {desc}")
        return

    for i, (off, desc) in enumerate(CHAIN, 1):
        if i < a.start:
            print(f"[{i}] {off} — dilewati")
            continue
        cur = expiry()
        print(f"\n{'='*56}\n[{i}/4] {off} · {desc}\n{'='*56}")
        print(f"  Berakhir sebelum eksekusi: {fmt_exp(cur)}")

        pid = U.launch_app()
        if not pid:
            print("  !! Google One gagal dibuka"); return

        if i == 1 or not cur:
            # Tahap pertama: langganan baru
            res = U.run_trial(pid, wait=a.wait, plan="pro12" if off == "12months-eft" else "auto",
                              list_only=False)
            # run_trial memilih offer sesuai PLAN_SPEC; di sini dipaksa ke offer tertentu
            if off != "12months-eft":
                res = U.run_upgrade(pid, SKU, (cur and cur[1]) or "", mode=5, offer_id=off)
        else:
            tok = U.read_purchase_token()
            if not tok:
                print("  !! Token tidak terbaca, tidak bisa menumpuk"); return
            res = U.run_upgrade(pid, SKU, tok["token"], mode=5, offer_id=off)

        lc = res.get("launched") or {}
        if lc.get("code") != 0:
            print(f"  Layar pembayaran tidak terbuka code={lc.get('code')} msg={lc.get('msg')}")
            print("  Tahap ini dilewati")
            continue

        time.sleep(5)
        z = U.confirm_zero(wait=45, password=a.password)
        print(f"  Hasil konfirmasi: confirmed={z.get('confirmed')} price={z.get('price')}")
        if not z.get("confirmed"):
            print("  Tidak dikonfirmasi (nominal bukan 0 atau syarat tidak terpenuhi), tahap ini dilewati")
            U.tap_button_exact("知道了", "OK", "Got it", "取消", "Cancel")
            continue

        time.sleep(8)
        U.handle_verify()
        time.sleep(4)
        new = expiry()
        print(f"  Berakhir setelah eksekusi: {fmt_exp(new)}")
        if new and cur and new[2] != cur[2]:
            print(f"  ✅ Berhasil, berakhir {cur[2]} -> {new[2]}")
        else:
            print("  ⚠ Tanggal berakhir tidak berubah, kemungkinan belum berlaku")

    print(f"\n{'='*56}")
    final = expiry()
    print(f"Status akhir: {final[0] if final else '?'}  berakhir {fmt_exp(final)}")
    print("=" * 56)


if __name__ == "__main__":
    main()
