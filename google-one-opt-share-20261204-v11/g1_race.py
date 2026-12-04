# -*- coding: utf-8 -*-
"""g1_race.py — Peralihan cepat paket langganan ke Ultra via polling library.db

Cara kerja: Setelah menekan tombol Langganan pertama, skrip melakukan polling library.db
setiap 300ms. Begitu purchaseToken muncul, langsung mengirim permintaan pembaruan paket
dengan mode yang dipilih, lalu menekan tombol Langganan kedua.

Penggunaan:
    py g1_race.py --serial 127.0.0.1:<PORT>
    py g1_race.py --trial g1.2tb.ai.3months_eft --offer eft-3months --mode 2
    py g1_race.py --ultra g1.ai.pro --mode 5
"""
import argparse
import re
import subprocess
import sys
import time

import ultra0_opt as U

SERIAL = ""
PKG = U.PKG
LIB = U.LIBRARY_DB


def log(*a):
    print(*a, flush=True)


def raw(cmd, t=30):
    return subprocess.run(["adb", "-s", SERIAL, "shell", cmd],
                          capture_output=True, text=True, timeout=t).stdout


def tap_xy(x, y):
    """MuMu Android 15: hanya touchscreen tap yang berfungsi, dengan offset y - 24"""
    raw(f"input touchscreen tap {x} {y - 24}")


def find_sub_btn():
    for n in U.nodes(U.ui_xml()):
        if n["text"].strip() in ("订阅", "Subscribe"):
            return n["x"], n["y"]
    return None


def poll_token(account, deadline_s=90):
    """Polling library.db, mengembalikan (token, productId, durasi_detik)"""
    t0 = time.time()
    while time.time() - t0 < deadline_s:
        q = raw(f"sqlite3 {LIB} \"select doc_id, inapp_purchase_data from ownership "
                f"where doc_id like 'subs:%' and account like '{account}%'\"", t=15)
        for line in (q or "").splitlines():
            if "|" not in line:
                continue
            doc, data = line.split("|", 1)
            m = re.search(r'"purchaseToken":"([^"]+)"', data)
            if m:
                return m.group(1), doc.split(":")[-1], time.time() - t0
        time.sleep(0.3)
    return None, None, time.time() - t0


def main():
    global SERIAL
    ap = argparse.ArgumentParser()
    ap.add_argument("--trial", default="g1.2tb.ai.3months_eft")
    ap.add_argument("--offer", default="eft-3months")
    ap.add_argument("--ultra", default="g1.20tb.v2")
    ap.add_argument("--mode", type=int, default=2)
    ap.add_argument("--serial", default="127.0.0.1:<PORT>")
    ap.add_argument("--password", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()

    SERIAL = a.serial
    U.ensure_adb()
    U.SERIAL = SERIAL
    U.ensure_device(SERIAL)
    U.ensure_root()
    U.ensure_frida_server()

    acct = U.current_account()
    log(f"Akun       : {acct}")
    log(f"Paket coba : {a.trial} / {a.offer}")
    log(f"Target     : {a.ultra}  mode={a.mode}")
    log("")

    # -- 1. Buka layar pembayaran uji coba --
    pid = U.launch_app()
    if not pid:
        log("!! Aplikasi gagal dibuka")
        return 2
    import g1_18m_ultra as G
    js = (G.COMBO_JS
          .replace("__TRIAL_SKU__", a.trial)
          .replace("__TRIAL_OFFER__", a.offer)
          .replace("__ULTRA_SKU__", a.ultra)
          .replace("__MODE__", str(a.mode)))

    import frida
    dev = frida.get_usb_device(timeout=10)
    sess = dev.attach(pid)
    st = {"new": False, "up": False, "tok": None}

    def on_msg(m, _):
        p = m.get("payload") or {}
        ev = p.get("ev")
        if ev == "offer":
            log(f"  offer {p.get('oid')} free={p.get('free')}")
        elif ev == "launched":
            log(f"  Layar pembayaran [{p.get('tag')}] code={p.get('code')}")
            if p.get("tag") == "new":
                st["new"] = True
            if p.get("tag") == "upgrade":
                st["up"] = True
        elif ev == "trial_token":
            st["tok"] = p.get("token")
            log(f"  * Callback JS memperoleh token {p.get('len')}B")

    sc = sess.create_script(js)
    sc.on("message", on_msg)
    sc.load()

    for _ in range(30):
        time.sleep(1)
        if st["new"]:
            break
    time.sleep(3)

    t = U.screen_text() or ""
    log(f"  Layar pembayaran: {t[:110]}")
    if "验证" in t and a.password:
        U.handle_verify(a.password)
        time.sleep(6)

    btn = find_sub_btn()
    if not btn:
        log("!! Tombol Langganan tidak ditemukan")
        log((U.screen_text() or "")[:300])
        return 3

    if a.dry:
        log(f"  DRY: tombol di {btn}, tidak diklik")
        return 0

    # -- 2. Klik Langganan pertama dan mulai polling --
    log(f"\n> Klik Langganan {btn}")
    tap_xy(*btn)
    t_tap = time.time()

    tok, prod, dt = poll_token(acct, 90)
    if not tok:
        log(f"!! Token tidak muncul dalam {dt:.1f} dtk")
        log((U.screen_text() or "")[:300])
        return 4
    log(f"* token {len(tok)}B  produk={prod}  diperoleh dalam {dt:.1f} dtk")

    # -- 3. Segera kirim permintaan upgrade --
    log(f"> Segera kirim permintaan upgrade mode {a.mode}")
    pid2 = int((raw(f"pidof {PKG}").strip() or "0").split()[0] or 0) or U.launch_app()
    r = U.run_upgrade(pid2, a.ultra, tok, mode=a.mode, offer_id="", wait=15)
    code = (r.get("launched") or {}).get("code")
    log(f"  Upgrade code={code}  selang waktu {time.time() - t_tap:.1f} dtk")

    time.sleep(4)
    t = U.screen_text() or ""
    log(f"\n  Layar pembayaran upgrade: {t[:420]}")

    btn2 = find_sub_btn()
    log(f"  Tombol Langganan 2: {btn2}")
    if btn2:
        tap_xy(*btn2)
        log("  Tombol Langganan kedua diklik")
        for _ in range(14):
            time.sleep(2)
            t2 = U.screen_text() or ""
            if any(k in t2 for k in ("已订阅", "处理", "错误", "无法", "完成", "验证")):
                break
        log(f"\n  Hasil: {t2[:420]}")

    try:
        sess.detach()
    except Exception:
        pass

    log("\n--- library.db ---")
    log(raw(f"sqlite3 {LIB} \"select account, doc_id from ownership "
            f"where doc_id like 'subs:%'\"") or "(kosong)")
    log(f"\nTotal waktu {time.time() - t_tap:.1f} dtk")
    return 0


if __name__ == "__main__":
    sys.exit(main())
