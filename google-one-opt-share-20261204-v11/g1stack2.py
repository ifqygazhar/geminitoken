# -*- coding: utf-8 -*-
"""g1stack2.py — Menumpuk keempat offer gratis Pro secara berurutan (dengan penanganan verifikasi kata sandi)

Keunggulan dibanding g1stack.py:
  - Setelah klik tombol Langganan, terus memantau layar hingga ada hasil, tidak langsung kembali
  - Saat muncul kotak verifikasi akun Play, otomatis mengisi kata sandi (mengosongkan kolom input dulu)
  - Setelah tiap tahap, langsung membaca subs_valid_until_time di library.db untuk verifikasi
  - Otomatis memulai ulang aplikasi jika crash

Penggunaan:
    py g1stack2.py --password 'kata_sandi_anda'
    py g1stack2.py --password 'xxx' --start 2      # Mulai dari tahap 2
    py g1stack2.py --dry                            # Cek ketersediaan 4 tahap saja
"""
import argparse, os, sqlite3, subprocess, tempfile, time, datetime, json
import ultra0_opt as U

SKU = U.PRODUCT_PRO
CHAIN = [
    ("12months-eft",        "Gratis 12 bulan"),
    ("6months-eft",         "Gratis 6 bulan"),
    ("6months-eft-2",       "Gratis 6 bulan (cadangan 1)"),
    ("6months-eft-ss-2026", "Gratis 6 bulan (cadangan 2)"),
]
DB = "/data/data/com.android.vending/databases/library.db"


def expiry(retries=1, wait=6):
    """Membaca tanggal berakhir dari library.db.

    Saat Play baru mengubah langganan, library.db mungkin belum selesai ditulis ke disk,
    sehingga didukung retry. Jika retries=1, perilaku non-blocking seperti sebelumnya.
    """
    e = None
    for _ in range(max(1, retries)):
        e = _expiry_once()
        if e and e[2] != "-":
            return e
        if _ < retries - 1:
            time.sleep(wait)
    return e


def _expiry_once():
    tmp = os.path.join(tempfile.gettempdir(), "g1s2.db")
    try:
        subprocess.run([U.ADB, "-s", U.SERIAL, "pull", DB, tmp],
                       capture_output=True, timeout=60)
        con = sqlite3.connect(tmp)
        acc = (U.current_account() or "").strip().lower()
        best = None
        for a, doc, ar, vu, data in con.execute(
                "select account, doc_id, subs_auto_renewing, "
                "subs_valid_until_time, inapp_purchase_data from ownership "
                "where doc_id like 'subs:%'"):
            if acc and (a or "").strip().lower() != acc:
                continue
            try:
                j = json.loads(data or "{}")
            except Exception:
                j = {}
            try:
                d = datetime.datetime.fromtimestamp(
                    int(vu) / 1000, datetime.timezone.utc).strftime("%Y-%m-%d")
            except Exception:
                d = "-"
            best = (j.get("productId") or doc, j.get("orderId"), d, ar)
        con.close()
        return best
    except Exception:
        return None
    finally:
        try:
            os.unlink(tmp)
        except Exception:
            pass


def fmt(e):
    return f"{e[2]} (pesanan {e[1]})" if e else "Tidak terbaca"


def screen():
    return U.screen_text() or ""


def tap_subscribe():
    b = [n for n in U.nodes(U.ui_xml())
         if "Button" in n["cls"] and ("订阅" in n["text"] or "Subscribe" in n["text"])]
    if b:
        U.tap(b[0]["x"], b[0]["y"])
        return True
    return False


def do_auth(password):
    """Tangani dialog verifikasi akun Play: kosongkan kolom -> ketik kata sandi -> klik verifikasi"""
    eds = [n for n in U.nodes(U.ui_xml()) if "EditText" in n["cls"]]
    if not eds:
        return False
    e = eds[0]
    U.tap(e["x"], e["y"]); time.sleep(0.8)
    U.sh("shell", "input keyevent KEYCODE_MOVE_END")
    for _ in range(60):
        U.sh("shell", "input keyevent KEYCODE_DEL")
    time.sleep(0.5)
    U.sh("shell", f"input text '{password}'")
    time.sleep(1.2)
    btn = [n for n in U.nodes(U.ui_xml())
           if "Button" in n["cls"] and "验证" in n["text"]]
    if btn:
        U.tap(btn[0]["x"], btn[0]["y"])
        return True
    return False


def drive(password, timeout=150):
    """Klik langganan -> tangani verifikasi -> tunggu hasil. Mengembalikan (status, teks_layar)"""
    t0txt = screen()
    # Jika layar pembayaran gagal terbuka, Play menampilkan dialog error tanpa tombol Langganan;
    # klasifikasikan dulu agar penyebab sebenarnya terlihat.
    if "无法更改" in t0txt:
        return "refused", t0txt[:200]
    if "无法购买" in t0txt:
        return "refused", t0txt[:200]
    if "出了点问题" in t0txt or ("错误" in t0txt and "知道了" in t0txt):
        return "error", t0txt[:200]
    if not tap_subscribe():
        return "no_button", t0txt[:200]
    t0 = time.time()
    authed = 0
    while time.time() - t0 < timeout:
        time.sleep(2.5)
        t = screen()
        if not t:
            continue
        if any(k in t for k in ("订阅成功", "已订阅", "感谢您", "以后再说", "Play 积分")):
            if "以后再说" in t:
                U.tap_text("以后再说", "Not now"); time.sleep(2); continue
            return "ok", t[:200]
        if "验证" in t and "忘记" in t:
            if not password:
                return "need_password", t[:200]
            if authed < 3:
                authed += 1
                do_auth(password)
                time.sleep(6)
                continue
            return "auth_failed", t[:200]
        if "无法购买" in t or "无法更改" in t:
            return "refused", t[:200]
        if "错误" in t and "知道了" in t:
            return "error", t[:200]
        # Masih tertahan di layar pembayaran -> klik sekali lagi
        if "免费试用" in t and "订阅" in t:
            if time.time() - t0 > 25:
                tap_subscribe()
    return "timeout", screen()[:200]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--password", default="")
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--serial", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    U.ensure_adb(); U.ensure_device(a.serial); U.ensure_root()
    U.ensure_network(); U.ensure_frida_server(); U.ensure_module_apk()

    print(f"\nAkun    : {U.current_account()}")
    cur = expiry(retries=3, wait=5)
    print(f"Saat ini: {fmt(cur)}")

    if a.dry:
        pid = U.launch_app()
        U.SCAN_PRODUCTS = 'var PRODUCTS=["' + SKU + '"];'
        r = U.run_trial(pid, wait=22, plan="20x", list_only=True)
        seen = {o.get("id") for o in r.get("offers", [])}
        print("\nKetersediaan 4 tahap:")
        for off, desc in CHAIN:
            print(f"  {'✅' if off in seen else '❌'} {off:24s} {desc}")
        return

    for i, (off, desc) in enumerate(CHAIN, 1):
        if i < a.start:
            print(f"[{i}] {off} — dilewati"); continue
        cur = expiry(retries=3, wait=5)
        print(f"\n{'='*58}\n[{i}/4] {off} · {desc}\n{'='*58}")
        print(f"  Sebelum: {fmt(cur)}")

        U.sh("shell", "am force-stop com.android.vending; "
                      "am force-stop com.google.android.apps.subscriptions.red")
        U.sh("shell", "input keyevent KEYCODE_HOME"); time.sleep(3)
        pid = U.launch_app()
        if not pid:
            print("  !! Google One gagal dibuka, dilewati"); continue

        if i == 1:
            # Tahap 1 selalu langganan baru, bukan upgrade
            res = U.run_trial(pid, wait=26, plan="pro12" if off == "12months-eft" else "auto",
                              list_only=False)
        else:
            # Tahap 2 dst wajib menggunakan upgrade tumpuk.
            # Retry membaca token karena library.db mungkin belum sempat sinkron.
            tok = None
            for attempt in range(4):
                tok = U.read_purchase_token()
                if tok:
                    break
                print(f"  Token belum terbaca, percobaan ulang {attempt+1}/4...")
                time.sleep(8)
            if not tok:
                print("  !! Token tidak terbaca, tahap ini dilewati")
                continue
            res = U.run_upgrade(pid, SKU, tok["token"], mode=5, offer_id=off, wait=18)

        lc = res.get("launched") or {}
        if lc.get("code") != 0:
            print(f"  Layar pembayaran tidak terbuka code={lc.get('code')}  {res.get('errors')}")
            continue

        time.sleep(5)
        status, txt = drive(a.password)
        print(f"  Hasil  : {status}   {txt[:120]}")

        if status in ("ok", "refused", "error", "auth_failed"):
            U.tap_button_exact("知道了", "OK", "Got it")
            U.sh("shell", "am force-stop com.android.vending")
            time.sleep(2)

        if status != "ok":
            print("  Tahap ini gagal, lanjut ke tahap berikutnya")
            continue

        time.sleep(6)
        new = expiry(retries=5, wait=6)
        print(f"  Sesudah: {fmt(new)}")
        if new and cur and new[2] != cur[2]:
            print(f"  ✅ {cur[2]} -> {new[2]}")
        elif new and not cur:
            print(f"  ✅ Langganan dibuat, berakhir {new[2]}")
        else:
            print("  ⚠ Tanggal berakhir tidak berubah, kemungkinan belum berlaku")

    print(f"\n{'='*58}")
    print(f"Hasil akhir: {fmt(expiry(retries=3, wait=5))}")
    print("=" * 58)


if __name__ == "__main__":
    main()
