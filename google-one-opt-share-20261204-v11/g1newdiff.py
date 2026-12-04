# -*- coding: utf-8 -*-
"""g1newdiff.py — Verifikasi batch SKU tambahan yang belum ada di PLAN_SPEC langsung di perangkat

Sumber: ekstraksi regex dari repositori komunitas yang diselisihkan dengan PLAN_SPEC,
lalu diverifikasi ke server Play.
"""
import json, argparse
import ultra0_opt as U

# Fokus: paket diskon persentase Ultra 30TB / 20TB + keluarga 12month + varian langganan
CANDIDATES = [
    # ---- Paket diskon Ultra yang belum pernah diverifikasi di perangkat ----
    "g1.30tb.3months_ip_90p.acq", "g1.30tb.3months_ip_80p.acq",
    "g1.30tb.3months_ip_75p.acq",
    "g1.ai.ultra.3months_ip_80p.acq", "g1.ai.ultra.3months_ip_85p.acq",
    "g1.20tb.3months_ip_80p.acq", "g1.20tb.3months_ip_85p.acq",
    "g1.play.20tb.3months_ip_90p.acq", "g1.play.20tb.3months_ip_75p.acq",
    "g1.play.ai.pro.3months_ip_90p.acq", "g1.play.ai.pro.3months_ip_75p.acq",
    # ---- Keluarga 12month ----
    "g1.play.20tb.12month", "g1.play.30tb.12month",
    "g1.play.5tb.12month", "g1.play.ai.pro.12month",
    "g1.2tb.12months_eft", "g1.20tb.12months_eft", "g1.30tb.12months_eft",
    "g1.20tb.1month_eft", "g1.30tb.1month_eft",
    # ---- Keluarga penuh ip_83p ----
    "g1.30gb.3months_ip_83p.acq", "g1.100gb.3months_ip_83p.acq",
    "g1.200gb.3months_ip_83p.acq", "g1.helium.3months_ip_83p.acq",
    # ---- Varian subs_variant ----
    "g1.100gb.subs_variant", "g1.200gb.subs_variant",
    "g1.2tb.ai.subs", "g1.2tb.ai.subs_variant.extra",
    "g1.play.2tb.ai.subs_variant", "g1.play.2tb.subs_variant",
    "g1.5tb.ai.subs_variant", "g1.30tb.ai.subs_variant",
    "g1.20tb.ai.subs_variant", "g1.ai.plus.subs_variant",
    "g1.ai.pro.subs_variant", "g1.ai.ultra.subs_variant",
    # ---- Keluarga awalan play ----
    "g1.play", "g1.play.ai", "g1.play.pro", "g1.play.plus",
    "g1.play.home", "g1.play.health", "g1.play.ai.plus", "g1.play.ai.ultra",
    "g1.play.2tb", "g1.play.5tb", "g1.play.30tb", "g1.play.10tb",
    "g1.play.30gb", "g1.play.100gb", "g1.play.200gb",
    # ---- Add-on / lini produk lainnya ----
    "g1.home_premium", "g1.health_premium",
    "g1.youtube_premium_family_add_on",
    "g1.30gb.lite", "g1.lite", "g1.student", "g1.trial",
    "g1.standard", "g1.promo", "g1.web", "g1.second", "g1.test",
    # ---- Tebakan tingkat atas ----
    "g1.ultra", "g1.ultra.20tb", "g1.ultra.30tb",
    "g1.pro", "g1.plus", "g1.premium", "g1.ai.plus",
    "g1.ai.pro.annual", "g1.ai.ultra.annual",
    # ---- Penyimpanan dasar (konfirmasi ketersediaan) ----
    "g1.30gb", "g1.100gb", "g1.200gb", "g1.2tb", "g1.5tb", "g1.10tb",
    "g1.2tb.ai", "g1.20tb.ai", "g1.30tb.ai", "g1.5tb.ai",
]


def chunks(s, n):
    for i in range(0, len(s), n):
        yield s[i:i + n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", type=int, default=24)
    ap.add_argument("--wait", type=int, default=18)
    ap.add_argument("--serial", default="")
    ap.add_argument("--out", default="g1newdiff_result.json")
    a = ap.parse_args()

    U.ensure_adb(); U.ensure_device(a.serial); U.ensure_root()
    U.ensure_network(); U.ensure_frida_server(); U.ensure_module_apk()
    # Tutup layar pembayaran Play yang mungkin menghalangi di latar depan
    U.sh("shell", "am force-stop com.android.vending")
    U.sh("shell", "input keyevent KEYCODE_HOME")

    skus = list(dict.fromkeys(CANDIDATES))
    nb = (len(skus) + a.batch - 1) // a.batch
    print(f"Akun={U.current_account()}  Kandidat={len(skus)}  {nb} batch", flush=True)
    pid = U.launch_app()
    if not pid:
        print("!! Aplikasi gagal dibuka"); return

    found = {}
    for bi, part in enumerate(chunks(skus, a.batch), 1):
        U.SCAN_PRODUCTS = 'var PRODUCTS=' + json.dumps(part) + ';'
        try:
            r = U.run_trial(pid, wait=a.wait, plan="20x", list_only=True)
        except Exception as e:
            print(f"[{bi}] Galat {e}", flush=True); continue
        got = r.get("offers", [])
        print(f"[{bi}/{nb}] {len(part)} item -> cocok {len({o.get('product') for o in got})}", flush=True)
        for o in got:
            found.setdefault(o.get("product"), []).append(o)
        if bi % 3 == 0:
            pid = U.launch_app() or pid

    print("\n########## Tersedia ##########")
    if not found:
        print("  0 item")
    for p in sorted(found):
        for o in found[p]:
            print(f"  {p:44s} offer={str(o.get('id')):18s} " +
                  " -> ".join(f"{x.get('fmt')}({x.get('period')})" for x in o.get("phases", [])))
    json.dump(found, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n{len(found)} SKU tersedia -> {a.out}")


if __name__ == "__main__":
    main()
