# -*- coding: utf-8 -*-
"""g1scan_new.py — Hanya query tanpa memesan: verifikasi apakah SKU baru tersedia pada akun/wilayah saat ini

Penggunaan:
    py g1scan_new.py              # Pindai NEW_SKUS
    py g1scan_new.py --all        # Pindai NEW_SKUS + seluruh PLAN_SPEC
    py g1scan_new.py --batch 12   # 12 item per batch (default 15)
"""
import sys, json, time, argparse
import ultra0_opt as U

# ---- Temuan SKU baru ----
NEW_SKUS = [
    # Lini harga lain / SKU baru Ultra 20TB
    "g1.20tb.v2",
    "g1.play.10tb",
    # Keluarga ai / subs_variant Ultra 30TB
    "g1.30tb.ai",
    "g1.30tb.ai.subs_variant",
    "g1.20tb.ai",
    "g1.20tb.ai.subs_variant",
    "g1.5tb.ai",
    "g1.5tb.ai.subs_variant",
    # Tingkat atas Ultra
    "g1.ai.ultra",
    "g1.ai.ultra.annual",
    "g1.ai.ultra.subs_variant",
    "g1.ai.pro.annual",
    "g1.ai.pro.subs_variant",
    "g1.ai.plus.subs_variant",
    # Tahunan / khusus uji coba
    "g1.20tb.12months_eft",
    "g1.30tb.12months_eft",
    "g1.20tb.1month_eft",
    "g1.30tb.1month_eft",
    # Paket diskon baru ip_83p
    "g1.30gb.3months_ip_83p.acq",
    "g1.100gb.3months_ip_83p.acq",
    "g1.200gb.3months_ip_83p.acq",
    "g1.helium.3months_ip_83p.acq",
    # Pemeriksaan ulang paket yang pernah dipakai
    "g1.20tb.3months_ip_90p.acq",
    "g1.20tb.3months_ip_75p.acq",
    "g1.ai.ultra.3months_ip_90p.acq",
    "g1.ai.ultra.3months_ip_75p.acq",
    # Penyimpanan subs_variant
    "g1.100gb.subs_variant",
    "g1.200gb.subs_variant",
    "g1.30gb.lite",
    # Keluarga awalan play
    "g1.play.100gb",
    "g1.play.200gb",
    "g1.play.30gb",
    "g1.play.2tb.ai.subs_variant",
    "g1.play.2tb.subs_variant",
]


def chunks(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def scan(skus, batch=15, wait=30):
    pid = U.launch_app()
    if not pid:
        print("!! Google One gagal dibuka")
        return {}
    found = {}
    total = 0
    for bi, part in enumerate(chunks(skus, batch), 1):
        total += 1
        print(f"\n===== Batch {bi} ({len(part)} item) =====")
        print("  " + ", ".join(part))
        U.SCAN_PRODUCTS = 'var PRODUCTS=' + json.dumps(part) + ';'
        try:
            r = U.run_trial(pid, wait=wait, plan="20x", list_only=True)
        except Exception as e:
            print("  Galat batch:", e)
            continue
        for o in r.get("offers", []):
            p = o.get("product")
            found.setdefault(p, []).append(o)
        codes = [e for e in r.get("events", []) if e.get("ev") == "pd"]
        print("  pd:", codes)
    return found


def bootstrap(serial=""):
    """Siapkan path ADB, pilih perangkat, pastikan root / frida-server / modul / jaringan"""
    U.ensure_adb()
    U.ensure_device(serial)
    U.ensure_root()
    U.ensure_network()
    U.ensure_frida_server()
    U.ensure_module_apk()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="Sertakan seluruh PLAN_SPEC")
    ap.add_argument("--batch", type=int, default=15)
    ap.add_argument("--wait", type=int, default=30)
    ap.add_argument("--serial", default="")
    ap.add_argument("--no-boot", action="store_true", help="Lewati pemeriksaan lingkungan awal")
    a = ap.parse_args()
    if not a.no_boot:
        bootstrap(a.serial)

    skus = list(dict.fromkeys(NEW_SKUS))
    if a.all:
        for spec in U.PLAN_SPEC.values():
            if spec[0] not in skus:
                skus.append(spec[0])

    print(f"Kandidat {len(skus)} item, Akun={U.current_account()}, Wilayah={U.current_play_account()}")
    found = scan(skus, a.batch, a.wait)

    print("\n\n########## Hasil ##########")
    if not found:
        print("Semua n=0 — daftar SKU ini tidak tersedia pada akun/wilayah saat ini")
        return
    for p, offs in sorted(found.items()):
        print(f"\n{p}")
        for o in offs:
            ph = " -> ".join(f"{x.get('fmt')}({x.get('period')})" for x in o.get("phases", []))
            print(f"   offer={o.get('id')}  {ph}")
    out = "g1scan_new_result.json"
    json.dump(found, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\nTersimpan di {out}: {len(found)} SKU memiliki offer")


if __name__ == "__main__":
    main()
