# -*- coding: utf-8 -*-
"""g1aipro_matrix.py — Matriks diskon ip_ untuk keluarga AI Pro / AI Plus

Latar belakang: AI Plus 2TB ($9.99) memiliki paket diskon 90% ip_90p ($0.99).
Skrip ini memindai seri ip_ pada lini AI Pro / AI Plus untuk mengecek ketersediaan paket serupa.
"""
import argparse, json, itertools
import ultra0_opt as U

BASES = [
    "g1.2tb.ai.subs_variant", "g1.2tb.ai", "g1.2tb.subs_variant", "g1.2tb",
    "g1.5tb", "g1.5tb.ai", "g1.5tb.ai.subs_variant", "g1.10tb",
    "g1.20tb.ai", "g1.30tb.ai", "g1.play.2tb.ai", "g1.play.2tb.ai.subs_variant",
    "g1.play.5tb", "g1.play.2tb", "g1.ai.pro",
]
PCT = ["60p", "70p", "75p", "80p", "83p", "85p", "88p", "90p", "95p"]
PER = ["1months", "3months", "6months", "12months"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch", type=int, default=24)
    ap.add_argument("--wait", type=int, default=17)
    ap.add_argument("--serial", default="")
    ap.add_argument("--out", default="g1aipro_matrix.json")
    a = ap.parse_args()
    U.ensure_adb(); U.ensure_device(a.serial); U.ensure_root()
    U.ensure_network(); U.ensure_frida_server(); U.ensure_module_apk()
    U.sh("shell", "am force-stop com.android.vending; input keyevent KEYCODE_HOME")

    cand = []
    for b, p, pct in itertools.product(BASES, PER, PCT):
        cand.append(f"{b}.{p}_ip_{pct}.acq")
        cand.append(f"{b}.{p}_ip_{pct}")
    cand = list(dict.fromkeys(cand))
    nb = (len(cand) + a.batch - 1) // a.batch
    print(f"Akun={U.current_account()}  Kandidat={len(cand)}  {nb} batch", flush=True)

    pid = U.launch_app()
    if not pid:
        print("!! Aplikasi gagal dibuka"); return
    hits = {}
    for bi in range(0, len(cand), a.batch):
        part = cand[bi:bi + a.batch]
        U.SCAN_PRODUCTS = 'var PRODUCTS=' + json.dumps(part) + ';'
        try:
            r = U.run_trial(pid, wait=a.wait, plan="20x", list_only=True)
        except Exception as e:
            print(f"[{bi//a.batch+1}] Galat {e}", flush=True); continue
        got = [o for o in r.get("offers", []) if o.get("id")]
        print(f"[{bi//a.batch+1}/{nb}] {len(part)} item -> dengan offerId: {len(got)}", flush=True)
        for o in got:
            hits.setdefault(o.get("product"), []).append(o)
            print("   *** HIT", o.get("product"), o.get("id"),
                  " -> ".join(x.get("fmt", "") for x in o.get("phases", [])), flush=True)
        pid = U.launch_app() or pid

    print("\n########## Ditemukan ##########")
    if not hits:
        print("  0 item — tidak ada paket diskon ip_ pada keluarga AI Pro/Plus")
    for p in sorted(hits):
        for o in hits[p]:
            print(f"  {p:34s} {str(o.get('id')):16s} " +
                  " -> ".join(f"{x.get('fmt')}({x.get('period')})" for x in o.get("phases", [])))
    json.dump(hits, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nTersimpan di {a.out}")


if __name__ == "__main__":
    main()
