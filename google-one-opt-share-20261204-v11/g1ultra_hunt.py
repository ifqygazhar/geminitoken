# -*- coding: utf-8 -*-
"""g1ultra_hunt.py — Pemindaian khusus paket diskon Ultra pada akun baru

Putaran pertama hanya memindai 3months (paket diskon Ultra umumnya di durasi 3 bulan), persentase 50p-100p.
Putaran kedua (--wide) memindai 1/6/12 bulan.
"""
import json, argparse, itertools
import ultra0_opt as U

ULTRA_BASE = ["g1.20tb", "g1.20tb.v2", "g1.30tb", "g1.play.20tb",
              "g1.ai.pro", "g1.play.ai.pro", "g1.30tb.ai", "g1.20tb.ai",
              "g1.ai.ultra", "g1.play.ai.ultra"]
PCT = ["40p", "45p", "50p", "55p", "60p", "65p", "70p", "75p",
       "80p", "83p", "85p", "88p", "90p", "95p", "97p", "100p"]
PERIOD_NARROW = ["3months"]
PERIOD_WIDE = ["1months", "6months", "12months"]


def candidates(wide=False):
    out = []
    for b, p, pct in itertools.product(ULTRA_BASE, PERIOD_NARROW, PCT):
        out.append(f"{b}.{p}_ip_{pct}.acq")
        out.append(f"{b}.{p}_ip_{pct}")
    if wide:
        for b, p, pct in itertools.product(ULTRA_BASE, PERIOD_WIDE, PCT):
            out.append(f"{b}.{p}_ip_{pct}.acq")
            out.append(f"{b}.{p}_ip_{pct}")
    return list(dict.fromkeys(out))


def chunks(s, n):
    for i in range(0, len(s), n):
        yield s[i:i + n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wide", action="store_true")
    ap.add_argument("--batch", type=int, default=24)
    ap.add_argument("--wait", type=int, default=20)
    ap.add_argument("--serial", default="")
    ap.add_argument("--out", default="g1ultra_hunt_result.json")
    a = ap.parse_args()
    U.ensure_adb(); U.ensure_device(a.serial); U.ensure_root()
    U.ensure_network(); U.ensure_frida_server(); U.ensure_module_apk()

    skus = candidates(a.wide)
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
        print(f"[{bi}/{nb}] {len(part)} item -> cocok {len(got)}", flush=True)
        for o in got:
            found.setdefault(o.get("product"), []).append(o)
            print("   *** HIT", o.get("product"), o.get("id"),
                  " -> ".join(x.get("fmt", "") for x in o.get("phases", [])), flush=True)
        if bi % 3 == 0:
            pid = U.launch_app() or pid

    print("\n########## Paket Diskon Ultra Ditemukan ##########")
    if not found:
        print("  0 item — tidak ada paket diskon Ultra ip_ pada akun ini")
    for p in sorted(found):
        for o in found[p]:
            print(f"  {p:46s} offer={str(o.get('id')):16s} " +
                  " -> ".join(f"{x.get('fmt')}({x.get('period')})" for x in o.get("phases", [])))
    json.dump(found, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
