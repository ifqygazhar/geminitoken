#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Google One Toolkit — Menu Interaktif (Mode Manual Penuh)

Semua aksi dipicu manual oleh Anda lewat menu, script tidak berjalan sendiri:
  · Cek offer tidak membuka layar checkout
  · Buka checkout hanya membaca nominal, tidak mengklik
  · Order wajib melihat layar dulu dan konfirmasi 'y' sebelum script klik 'Langganan'

Bergantung pada ultra0_opt.py di direktori yang sama (memakai ulang modul adb / frida / billing).
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

try:
    import ultra0_opt as core
except Exception as e:
    print(f"❌ ultra0_opt.py tidak ditemukan di direktori yang sama: {e}")
    sys.exit(1)

# 菜单顺序：常用的排前面，其余自动从 ultra0_opt.PLAN_SPEC 补在后面。
# 以前这里是写死的 12 条，PLAN_SPEC 加了新 SKU 菜单不会跟着变 —— 现在改成自动派生。
_PLAN_ORDER = [
    # 最长免费期放最前面
    "pro18eft", "pro15eft", "pro12eft2",
    "pro12", "pro6", "pro6b", "pro6c", "pro5tb",
    "tb5", "tb10", "tb20",
    "ultra30", "ultra20", "ultra20v2", "ultra20ip", "aipro",
]

_RAW_PLANS = [(k, core.PLAN_SPEC[k][3]) for k in _PLAN_ORDER if k in core.PLAN_SPEC]
_RAW_PLANS += [(k, v[3]) for k, v in core.PLAN_SPEC.items() if k not in _PLAN_ORDER]

_VERIFIED = getattr(core, "VERIFIED_LIVE", set())


def _strip_group(label: str) -> str:
    if label.startswith("「") and "」" in label:
        return label[label.index("」") + 1:]
    return label


def _sku_of(key: str) -> str:
    spec = core.PLAN_SPEC.get(key)
    return spec[0] if spec else ""


# 实测上架的排最上面并标 ✅，其余保持原分组
PLANS = [(k, "「✅Terverifikasi」" + _strip_group(l))
         for k, l in _RAW_PLANS if _sku_of(k) in _VERIFIED]
PLANS += [(k, l) for k, l in _RAW_PLANS if _sku_of(k) not in _VERIFIED]

READY = {"adb": False, "device": None, "root": False, "frida_srv": False,
         "module": False, "accounts": [], "go_ver": None}
LAST = "(belum ada operasi)"


# ---------- 颜色 ----------
def _enable_ansi() -> bool:
    if os.name != "nt":
        return True
    try:
        import ctypes
        k = ctypes.windll.kernel32
        h = k.GetStdHandle(-11)
        m = ctypes.c_uint32()
        if not k.GetConsoleMode(h, ctypes.byref(m)):
            return False
        k.SetConsoleMode(h, m.value | 0x0004)
        return True
    except Exception:
        return False


_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")
if _COLOR:
    _COLOR = _enable_ansi()

_ANSI = re.compile(r"\033\[[0-9;]*m")


def _c(code, s):
    return f"\033[{code}m{s}\033[0m" if _COLOR else s


DIM = lambda s: _c("90", s)
CYAN = lambda s: _c("36", s)
GREEN = lambda s: _c("92", s)
YELLOW = lambda s: _c("93", s)
RED = lambda s: _c("91", s)
BOLD = lambda s: _c("1", s)


def dw(s: str) -> int:
    """显示宽度：中文算 2，ANSI 转义不算"""
    s = _ANSI.sub("", s)
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in s)


def pad(s: str, width: int) -> str:
    return s + " " * max(0, width - dw(s))


# ---------- 小工具 ----------
_EOF = False


def ask(prompt, default=""):
    """返回输入；stdin 关闭时置 _EOF 并返回默认值"""
    global _EOF
    try:
        v = input(f"{prompt}" + (f"[{default}] " if default else "")).strip()
    except EOFError:
        print()
        _EOF = True
        return default
    except KeyboardInterrupt:
        print()
        return default
    return v or default


def confirm(prompt):
    v = ask(f"{prompt} (y/N) ").lower()
    return v in ("y", "yes", "ya", "1")


def pause():
    ask("\nTekan Enter untuk lanjut…")


def ok(m):
    print(f"   {GREEN('✅')} {m}")


def warn(m):
    print(f"   {YELLOW('⚠️')}  {m}")


def err(m):
    print(f"   {RED('❌')} {m}")


def note(m):
    print(f"   {m}")


def title(s):
    print()
    print(BOLD(CYAN("═" * 62)))
    print("  " + BOLD(s))
    print(BOLD(CYAN("═" * 62)))


# ---------- 设备状态 ----------
def device_accounts():
    """Membaca akun Google yang login di perangkat (via dumpsys account atau accounts_de.db)."""
    out = []
    try:
        dump = core.sh("shell", "dumpsys account | grep 'type=com.google' || true", timeout=15)
        for m in re.finditer(r"name=([^,\s}]+),\s*type=com\.google", dump or ""):
            if m.group(1) not in out:
                out.append(m.group(1))
        if out:
            return out
    except Exception:
        pass
    try:
        tmp = Path(tempfile.gettempdir()) / "g1_acc_probe.db"
        core.sh("shell", "su -c 'cp /data/system_de/0/accounts_de.db /data/local/tmp/_g1_acc.db && chmod 666 /data/local/tmp/_g1_acc.db'", timeout=20)
        r = subprocess.run([core.ADB, "-s", core.SERIAL, "pull",
                            "/data/local/tmp/_g1_acc.db", str(tmp)],
                           capture_output=True, timeout=30)
        core.sh("shell", "rm -f /data/local/tmp/_g1_acc.db", timeout=10)
        if r.returncode != 0 or not tmp.exists():
            return out
        c = sqlite3.connect(str(tmp))
        for name, typ in c.execute("select name,type from accounts"):
            if typ == "com.google" and name not in out:
                out.append(name)
        c.close()
        tmp.unlink(missing_ok=True)
    except Exception:
        pass
    return out


def refresh_status(quiet=False):
    def p(msg):
        if not quiet:
            print(DIM("   " + msg), flush=True)

    p("Mencari adb…")
    core.ADB = core.ADB or core.find_adb()
    READY["adb"] = True
    p("Menghubungkan perangkat…")
    devs = core.list_devices()
    if not devs:
        devs = core.reconnect()
    READY["device"] = (devs[0][0] if isinstance(devs[0], (tuple, list))
                        else devs[0]) if devs else None
    if not READY["device"]:
        return
    core.SERIAL = READY["device"]
    try:
        READY["root"] = (
            "uid=0" in core.sh("shell", "id", timeout=15)
            or "uid=0" in core.sh("shell", "su -c id", timeout=15)
        )
    except Exception:
        READY["root"] = False
    try:
        READY["frida_srv"] = "frida-server" in core.sh(
            "shell", "ps -A | grep frida-server || true")
    except Exception:
        READY["frida_srv"] = False
    try:
        READY["module"] = bool(core.sh("shell", f"ls {core.MODULE_REMOTE} 2>/dev/null"))
    except Exception:
        READY["module"] = False
    try:
        ver = core.sh("shell", "dumpsys package "
                              "com.google.android.apps.subscriptions.red | grep versionName")
        READY["go_ver"] = ver.split("=")[-1].strip() if ver else None
    except Exception:
        READY["go_ver"] = None
    if READY["root"]:
        p("Membaca akun Google di perangkat…")
    READY["accounts"] = device_accounts() if READY["root"] else []


def show_status():
    title("Status Perangkat")
    note(f"adb         : {core.ADB}")
    note(f"Perangkat   : {READY['device'] or 'belum terhubung'}")
    note(f"root        : {GREEN('✅') if READY['root'] else RED('❌')}")
    note(f"frida-srv   : {GREEN('✅ berjalan') if READY['frida_srv'] else RED('❌ tidak jalan')}")
    note(f"Modul bayar : {GREEN('✅ siap') if READY['module'] else RED('❌ belum ada')}")
    accts = READY["accounts"]
    note(f"Akun Google : {', '.join(accts) if accts else YELLOW('(tidak terbaca / belum login)')}")
    note(f"Google One  : {READY['go_ver'] or 'belum terpasang'}")
    try:
        import frida
        note(f"frida (PC)  : {frida.__version__}")
    except Exception:
        note(f"frida (PC)  : {RED('❌ belum terpasang')} -> jalankan pip install frida==16.5.9")
    note(f"Terakhir    : {LAST}")


def need_frida():
    try:
        import frida  # noqa: F401
        return True
    except Exception:
        err("frida belum terpasang di PC, jalankan menu [15] → [4] untuk memasang (versi 16.5.9)")
        if confirm("Pasang sekarang?"):
            act_install()
            try:
                import frida  # noqa: F401
                return True
            except Exception:
                return False
        return False


def save_report(kind, payload):
    try:
        core.REPORT_DIR.mkdir(exist_ok=True)
        acct = ((READY["accounts"] or ["unknown"])[0].split("@")[0] or "unknown")
        f = core.REPORT_DIR / f"{acct}.json"
        rec = {"kind": kind,
               "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
               "account": acct}
        rec.update(payload)
        f.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        note(f"Laporan: ultra0-report/{f.name}")
    except Exception as e:
        warn(f"Gagal menulis laporan: {e}")


def need_device():
    if not READY["device"]:
        err("Perangkat belum terhubung, jalankan menu [1] (Siapkan lingkungan) terlebih dahulu")
        return False
    return True


# ---------- Layar ----------
def dump_screen(with_index=False):
    xml = core.ui_xml()
    ns = [n for n in core.nodes(xml) if n["text"].strip()]
    if not ns:
        warn("Konten layar tidak terbaca (mungkin sedang dalam animasi)")
        return []
    print()
    if with_index:
        for i, n in enumerate(ns):
            tag = GREEN("▸") if n["clickable"] else " "
            pos = f"({n['x']},{n['y']})"
            idx = f"{i:2d}"
            print(f"  {DIM(idx)} {tag} {pad(n['text'][:52], 52)} {DIM(pos)}")
    else:
        print("  " + " | ".join(n["text"] for n in ns)[:900])
    return ns


def hint_amount(text):
    m = (re.search(r"(?:[A-Z]{2,3}\s?)?[¥$€£]\s?([\d.,]+)", text)
         or re.search(r"([\d.,]+)\s*(?:/|per)\s*(?:month|月)", text))
    free = bool(re.search(r"免费试用\s*\d+\s*(个月|年)", text)) or "free trial" in text.lower()
    payable = bool(re.search(r"(今天|立即|现在)(需要)?(支付|付款)", text))
    parts = [f"Nominal={m.group(0) if m else 'tidak terbaca'}",
             f"Uji coba gratis={'Ya' if free else 'Tidak'}"]
    if payable:
        parts.append("⚠️ Muncul teks 'harus bayar hari ini'")
    start = re.search(r"开始日期[：:]\s*([^\s|]+)", text)
    if start and "今天" not in start.group(1):
        parts.append(f"⚠️ Tanggal mulai={start.group(1)}, bukan hari ini (seperti membuka langganan baru, bukan memperpanjang paket saat ini)")
    return " | ".join(parts), m, free, payable


# ---------- Aksi ----------
def guide(what, why, danger=None):
    """Panduan singkat untuk pengguna: apa yang dilakukan / kenapa / perhatian"""
    print()
    print("  " + DIM("┌─ Apa yang dilakukan tahap ini " + "─" * 24))
    for line in what.split("\n"):
        print("  " + DIM("│ ") + line)
    print("  " + DIM("├─ Kenapa dilakukan " + "─" * 36))
    for line in why.split("\n"):
        print("  " + DIM("│ ") + line)
    if danger:
        print("  " + DIM("├─ Yang perlu diperhatikan " + "─" * 29))
        for line in danger.split("\n"):
            print("  " + DIM("│ ") + YELLOW(line))
    print("  " + DIM("└" + "─" * 55))
    print()


def need_ready():
    """Pemeriksaan prasyarat terpadu: perangkat / root / frida / modul"""
    okall = True
    if not READY.get("device"):
        err("Perangkat belum terhubung")
        note("Jalankan [1] Siapkan lingkungan terlebih dahulu")
        okall = False
    if not READY.get("root"):
        warn("Perangkat belum root — sebagian fitur tidak akan berjalan")
        note("Aktifkan ROOT di pengaturan emulator (LDPlayer: Pengaturan → Lainnya → Izin ROOT), lalu jalankan ulang [1]")
        okall = False
    if not READY.get("frida_srv"):
        err("frida-server belum berjalan")
        note("Jalankan [1] Siapkan lingkungan, atau [15] → [4] untuk pasang frida")
        okall = False
    if not READY.get("module"):
        err("Modul billing belum siap")
        note("Jalankan [1] Siapkan lingkungan, modul akan dikirim otomatis")
        okall = False
    return okall


def act_check():
    title("Siapkan Lingkungan Otomatis")
    guide(
        "Memeriksa dan memasang seluruh kebutuhan secara otomatis:\n"
        "Paket frida Python, adb, emulator (LDPlayer / MuMu), koneksi perangkat,\n"
        "root, frida-server, dan modul billing. Yang kurang akan langsung dipasang.",
        "Tidak perlu konfigurasi manual, cukup jalankan sekali agar siap pakai.\n"
        "Pada pemakaian pertama akan otomatis mengunduh frida (sekitar 30 MB).",
        "PC harus terhubung ke internet (untuk unduh pip).\n"
        "Emulator harus sudah menyala dan masuk ke layar beranda.\n"
        "Disarankan LDPlayer 9: WebView Android 9 lolos verifikasi login Google,\n"
        "sedangkan Android 15 di MuMu sering tersangkut layar putih reCAPTCHA.")
    try:
        core.ensure_all_env()
    except getattr(core, "EnvError", RuntimeError) as e:
        err(str(e))
        note("Setelah diperbaiki, jalankan ulang [1]")
    except Exception as e:
        err(f"Gagal menyiapkan lingkungan: {e}")
    clear_cache("lingkungan disiapkan ulang")
    refresh_status(quiet=True)


def _clip(s: str, width: int) -> str:
    """按显示宽度截断（中文算 2），超长补 …"""
    if dw(s) <= width:
        return s
    out = ""
    for ch in s:
        if dw(out + ch) > width - 1:
            return out + "…"
        out += ch
    return out


def _group_of(label: str) -> str:
    """Prefix 「nama grup」 pada label menjadi grup; item tanpa prefix masuk ke 'Pilihan'"""
    if label.startswith("「") and "」" in label:
        return label[1:label.index("」")]
    return "Pilihan"


def _print_plans(items, offset=1):
    W = 46
    last = None
    for i, (key, label) in enumerate(items, offset):
        g = _group_of(label)
        if g != last:
            print()
            print("  " + DIM(f"── {g} ──"))
            last = g
        mark = GREEN("●") if key == "pro12" else " "
        spec = core.PLAN_SPEC.get(key) or ("", "", True, "")
        right = spec[0] or key
        if spec[1]:
            right += f" · {spec[1]}"
        print(f"  {mark} {DIM(f'[{i}]'.ljust(5))} {pad(_clip(label, W), W)} {DIM(right)}")


def pick_plan():
    """Pilih paket. Masukkan angka langsung, atau ketik kata kunci untuk memfilter."""
    view = PLANS
    while True:
        print()
        print("  " + DIM("── Cara membaca daftar ini ──"))
        print("  " + DIM("Kiri = nama paket & promo      Kanan = ID produk (SKU) · offerId"))
        print("  " + DIM("Gratis N bulan = N bulan pertama Rp0   XX% off = diskon N periode awal"))
        print("  " + DIM("· .acq = paket akuisisi (upgrade/stack)  · subs_variant = varian langganan"))
        _print_plans(view)
        print(f"\n  {DIM(f'Total {len(view)} item')}  {DIM('· ketik kata kunci untuk filter, mis. ultra / ip_90 / eft')}")
        sel = ask("\nPilih paket", "1").strip()

        if sel.isdigit():
            idx = int(sel) - 1
            if 0 <= idx < len(view):
                return view[idx][0], view[idx][1]
            warn("Nomor di luar jangkauan")
            continue

        if sel in ("", "q"):
            return PLANS[0]

        kw = sel.lower()
        view = [p for p in PLANS
                if kw in p[0].lower() or kw in p[1].lower()
                or kw in _sku_of(p[0]).lower()]
        if not view:
            warn(f"Tidak ada paket yang cocok dengan '{sel}'")
            view = PLANS


def start_app():
    note("Memulai ulang Google One…")
    pid = core.launch_app()
    if not pid:
        err("Aplikasi gagal dibuka, mencoba sekali lagi")
        time.sleep(2)
        pid = core.launch_app()
    if pid:
        ok(f"pid={pid}")
    else:
        err("Gagal menjalankan Google One")
    return pid


def act_offers():
    global LAST
    if not need_device() or not need_frida():
        return
    plan, label = pick_plan()
    title(f"Cek offer: {label}")
    pid = start_app()
    if not pid:
        return
    res = core.run_trial(pid, wait=45, plan=plan, list_only=True)
    print()
    if res["setup_code"] not in (0, None):
        err(f"BillingClient setup code={res['setup_code']}"
            f" (3 = belum ada akun Google di perangkat, silakan login dulu)")
        return
    if not res["offers"]:
        warn("Tidak ada offer yang dikembalikan")
        return
    free = [o for o in res["offers"] if str(o.get("micros")) == "0"]
    ok(f"Total {len(res['offers'])} offer, di antaranya {len(free)} paket Rp0 / gratis")
    for o in free:
        note(f"  {GREEN(o.get('id')):24s} {o.get('period'):4s} "
             f"{DIM('token=' + str(o.get('token'))[:24] + '…')}")
    save_report("list", {"plan": plan, "setup_code": res["setup_code"],
                         "pd_code": res["pd_code"], "offers": res["offers"],
                         "events": res["events"]})
    LAST = f"Cek offer ({plan}) → {len(free)} paket gratis"


def act_sheet():
    global LAST
    if not need_device() or not need_frida():
        return
    plan, label = pick_plan()
    title(f"Buka checkout (tanpa klik): {label}")
    pid = start_app()
    if not pid:
        return
    res = core.run_trial(pid, wait=45, plan=plan, list_only=False)
    if res["setup_code"] not in (0, None):
        err(f"setup code={res['setup_code']} (3 = belum ada akun Google)")
        return
    if not (res["launched"] and res["launched"].get("code") == 0):
        err(f"Layar checkout gagal dibuka: {res['launched'] or res['errors']}")
        return
    ok("Layar checkout berhasil dibuka")
    time.sleep(3)
    ns = dump_screen()
    text = " ".join(n["text"] for n in ns)
    h, m, free, payable = hint_amount(text)
    print()
    note(f"Analisis: {h}")
    note("Script tidak akan mengklik apa pun. Untuk order, gunakan menu [4].")
    save_report("sheet", {"plan": plan, "setup_code": res["setup_code"],
                          "pd_code": res["pd_code"], "offers": res["offers"],
                          "sheet_text": text, "events": res["events"]})
    LAST = f"Buka checkout ({plan}) → tidak diklik"


def act_buy():
    global LAST
    if not need_device() or not need_frida():
        return
    plan, label = pick_plan()
    title(f"Order langsung (perlu konfirmasi): {label}")
    warn("Langkah ini benar-benar akan membuat langganan. Periksa nominalnya baik-baik sebelum menekan y.")
    if not confirm("Lanjut?"):
        note("Dibatalkan")
        return

    pid = start_app()
    if not pid:
        return
    res = core.run_trial(pid, wait=45, plan=plan, list_only=False)
    if res["setup_code"] not in (0, None):
        err(f"setup code={res['setup_code']} (3 = belum ada akun Google)")
        return
    if not (res["launched"] and res["launched"].get("code") == 0):
        err(f"Layar checkout gagal dibuka: {res['launched'] or res['errors']}")
        return
    time.sleep(4)
    ns = dump_screen()
    text = " ".join(n["text"] for n in ns)
    h, m, free, payable = hint_amount(text)
    print()
    note(f"Analisis: {h}")
    print()
    if payable:
        warn("Layar menampilkan teks 'harus bayar hari ini', normalnya di sini harus 0")
    print("  " + DIM("Teks asli checkout:"))
    print("  " + text[:700])

    if not confirm("\nKonfirmasi klik tombol 'Langganan / Subscribe'?"):
        note("Dibatalkan, layar checkout dibiarkan terbuka agar Anda bisa mengoperasikannya sendiri di emulator")
        LAST = f"Order ({plan}) → dibatalkan sebelum konfirmasi"
        return
    if not core.tap_button_exact("订阅", "Subscribe"):
        err("Tombol 'Langganan / Subscribe' tidak ditemukan")
        return
    ok("Sudah diklik, menunggu hasil…")
    for t in (2, 4, 8, 12):
        time.sleep(t if t == 2 else t - 2)
        txt = core.screen_text()
        note(f"[+{t}s] {txt[:160]}")
        if any(k in txt for k in ("已订阅", "错误", "验证", "正在处理")):
            break
    sheet_text = text
    if confirm("\nBuka halaman Langganan untuk verifikasi?"):
        act_subscription()
    save_report("buy", {"plan": plan, "setup_code": res["setup_code"],
                        "pd_code": res["pd_code"], "offers": res["offers"],
                        "sheet_text": sheet_text, "clicked": True,
                        "events": res["events"]})
    LAST = f"Order ({plan}) → tombol Langganan diklik"


_DUE_CACHE = {"t": 0, "due": None, "plan": None, "acc": None}


def clear_cache(reason=""):
    """Hapus semua cache yang terkait akun (wajib dipanggil setelah ganti akun)"""
    _DUE_CACHE.update({"t": 0, "due": None, "plan": None, "acc": None})
    if reason:
        note(f"Cache dibersihkan ({reason})")



def get_due(navigate=True, ttl=20):
    """读「下次付款日期」。navigate=False 时只用当前页面，不跳转。

    默认带 20 秒缓存，避免叠加循环里反复打开订阅页打断流程。
    """
    now = time.time()
    cur = (core.current_account() or "").strip().lower()
    # 账号变了，缓存作废（换号场景）
    if _DUE_CACHE.get("acc") and _DUE_CACHE["acc"] != cur:
        _DUE_CACHE.update({"t": 0, "due": None, "plan": None, "acc": None})
    if not navigate and _DUE_CACHE["due"] and now - _DUE_CACHE["t"] < ttl:
        return _DUE_CACHE["due"]
    try:
        if navigate:
            core.sh("shell", "am start -a android.intent.action.VIEW "
                             "-d 'https://play.google.com/store/account/subscriptions'")
            time.sleep(9)
        t = " | ".join(n["text"] for n in core.nodes(core.ui_xml()) if n["text"].strip())
        due = None
        m = re.search(r"下次付款日期：(\d{4}年\d{1,2}月\d{1,2}日)", t)
        if m:
            due = m.group(1)
        else:
            m = re.search(r"(\d{4}年\d{1,2}月\d{1,2}日)结束", t)
            if m:
                due = m.group(1)
        if due:
            _DUE_CACHE["due"] = due
            _DUE_CACHE["t"] = now
            _DUE_CACHE["acc"] = cur
            pm = re.search(r"(Google AI (?:Pro|Ultra) \([^)]+\))", t)
            _DUE_CACHE["plan"] = pm.group(1) if pm else (
                "(dibatalkan, masih dalam masa aktif)" if "已取消" in t else _DUE_CACHE["plan"])
        return due
    except Exception:
        return None


def get_plan(navigate=False):
    """Baca nama paket. Default tidak berpindah halaman; pakai cache get_due atau layar aktif."""
    if _DUE_CACHE["plan"]:
        return _DUE_CACHE["plan"]
    if navigate:
        get_due(navigate=True)
        return _DUE_CACHE["plan"]
    try:
        t = " | ".join(n["text"] for n in core.nodes(core.ui_xml()) if n["text"].strip())
        m = re.search(r"(Google AI (?:Pro|Ultra) \([^)]+\))", t)
        if m:
            return m.group(1)
        if "已取消" in t:
            return "(dibatalkan, masih dalam masa aktif)"
    except Exception:
        pass
    return None


def parse_sheet():
    """Parse layar checkout aktif: harga awal, hari proration, tanggal berikutnya"""
    ns = [n['text'] for n in core.nodes(core.ui_xml()) if n['text'].strip()]
    txt = ' | '.join(ns)
    out = {}
    # Prioritas deteksi uji coba gratis: jika tertera '免费试用 N 个月', hari ini tagihan 0,
    # harga US$19.99 di belakangnya adalah harga perpanjangan setelah trial berakhir
    mf = re.search(r'免费试用\s*(\d+)\s*(个月|年)', txt)
    if mf:
        n = int(mf.group(1))
        out['first_price'] = 'Gratis'
        out['trial_months'] = n * 12 if mf.group(2) == '年' else n
        dates = re.findall(r'开始日期：(\d{4}年\d{1,2}月\d{1,2}日)', txt)
        if dates:
            out['dates'] = dates
        prices = re.findall(r'((?:US\$|JP¥|NT\$|HK\$|TRY|₹)\s?[\d,]+\.?\d*/month)', txt)
        if prices:
            out['prices'] = prices
        m = re.search(r'(\d+)\s*天（包含[^）]*?折算出的\s*(\d+)\s*天', txt)
        if m:
            out['total_days'] = int(m.group(1))
            out['prorated_days'] = int(m.group(2))
        out['raw'] = txt
        return out
    # 首期价优先取「今天」附近；没有就取 /month 前的最小金额
    CUR = r'(US\$|JP¥|NT\$|HK\$|TRY|₹)'
    m = re.search(r'今天[^|]{0,40}?' + CUR + r'\s?([\d,]+\.?\d*)', txt)
    if not m:
        m = re.search(CUR + r'\s?([\d,]+\.?\d*)\s*\|?\s*\d+\s*天', txt)
    if not m:
        cands = re.findall(CUR + r'\s?([\d,]+\.?\d*)', txt)
        if cands:
            def _num(x):
                try:
                    return float(x.replace(',', ''))
                except Exception:
                    return 1e18
            cur, val = min(cands, key=lambda c: _num(c[1]))
            out['first_price'] = f'{cur}{val}'
            m = None
    if m:
        out['first_price'] = m.group(0).strip().rstrip('|').strip()
    m = re.search(r'(\d+)\s*天（包含[^）]*?折算出的\s*(\d+)\s*天', txt)
    if m:
        out['total_days'] = int(m.group(1))
        out['prorated_days'] = int(m.group(2))
    dates = re.findall(r'开始日期：(\d{4}年\d{1,2}月\d{1,2}日)', txt)
    if dates:
        out['dates'] = dates
    prices = re.findall(r'((?:US\$|JP¥|NT\$|HK\$|TRY)\s?[\d,]+\.?\d*/month)', txt)
    if prices:
        out['prices'] = prices
    out['raw'] = txt
    return out


def show_sheet_summary():
    """Cetak ringkasan pembacaan layar checkout"""
    q = parse_sheet()
    print()
    if not q.get('first_price'):
        warn("Harga tidak terbaca dari layar checkout, halaman mungkin belum selesai dimuat")
        return q
    note(f"Tagihan awal : {q['first_price']}")
    if q.get('total_days'):
        total = q['total_days']
        pro = q.get('prorated_days', 0)
        # Durasi bawaan langganan baru = total hari - hari proration
        base = total - pro
        note(f"Masa aktif   : {total} hari")
        note(f"Proration    : {pro} hari di antaranya berasal dari langganan saat ini")
        note(f"Siklus baru  : {base} hari (durasi bawaan paket ini)")
        note(f"Bonus bersih : {pro} hari (tambahan gratis hasil konversi langganan lama)")
    if q.get('dates'):
        for i, d in enumerate(q['dates'], 1):
            p = q['prices'][i - 1] if q.get('prices') and i - 1 < len(q['prices']) else ''
            note(f"Tahap ke-{i}   : {d}  {p}")
    if '初次体验价' in q.get('raw', ''):
        ok("Terkonfirmasi harga intro (introprice), bukan harga normal")
    return q


def _sheet_days():
    """Ambil total hari dan hari proration dari checkout untuk verifikasi cepat setelah stack"""
    q = parse_sheet()
    if q.get('total_days'):
        return q['total_days'], q.get('prorated_days', 0)
    return None, None


# Paket pembuka: jika akun belum punya langganan aktif, buka ini dulu
STARTER = ("g1.2tb.ai.subs_variant", "12months-eft", "AI Pro 5TB · Gratis 12 bulan")


def act_stack_pro():
    """Stack durasi Pro; jika belum ada langganan akan membuka STARTER terlebih dahulu"""
    global LAST
    title("Stack Durasi Pro (Pilih Manual)")
    if not need_ready():
        return
    guide(
        "Menumpuk (stack) beberapa promo 'Gratis N bulan' secara berurutan ke satu langganan.\n"
        "Setiap paket yang dipilih akan membuka checkout Play, dan durasi langganan bertambah.\n"
        "Jika akun belum punya langganan, Anda akan diminta membuka paket pertama (Gratis 12 bln) dulu.",
        "4 paket Pro 5TB yang bisa di-stack totalnya 12+6+6+6 = 30 bulan, biaya Rp0.\n"
        "Setelah penuh, bisa dikonversi ke Ultra lewat [7] (sekitar 213 hari).",
        "Setiap paket hanya bisa dipakai sekali; yang sudah terpakai akan kembali ke harga normal & dilewati.\n"
        "⚠ Jika sudah punya Pro, JANGAN order SKU Pro lain (mis. diskon 75%) —\n"
        "   itu jalur harga berbeda yang akan menimpa langganan aktif dan menghanguskan sisa durasi.")

    while True:
        info = core.read_token_any()

        if not info:
            print()
            warn("Akun ini belum memiliki langganan aktif")
            note("Paket pertama harus dibuka sebagai 'langganan baru' (bukan stack), baru paket berikutnya bisa ditumpuk")
            print()
            print("  " + DIM("── Paket Pertama ──"))
            sku0, off0, desc0 = STARTER
            note(f"Produk : {sku0}")
            note(f"offer  : {off0} ({desc0})")
            note("Biaya  : Rp0, setelah masa trial berakhir akan kembali ke harga normal")
            print()
            if not confirm("Buka paket pertama sekarang?"):
                note("Keluar")
                return

            pid = start_app()
            if not pid:
                warn("Aplikasi gagal dibuka, mencoba ulang")
                continue
            res = core.run_trial(pid, wait=28, plan="pro12", list_only=False)
            lc = res.get("launched") or {}
            if lc.get("code") != 0:
                err(f"Layar checkout gagal dibuka: {lc or res.get('errors')}")
                note("Kemungkinan kuota gratis akun ini sudah terpakai, silakan coba akun lain")
                return

            time.sleep(5)
            pw = ask("  Password akun (jika Play meminta verifikasi, tekan Enter untuk lewati)", "").strip()
            z = core.confirm_zero(wait=60, password=pw)
            print()
            if z.get("confirmed"):
                ok("Paket pertama terkonfirmasi, menunggu Play mencatat transaksi…")
                time.sleep(10)
                if core.read_token_any():
                    ok("Langganan sudah aktif, lanjut menumpuk paket berikutnya")
                    continue
                warn("Langganan belum terbaca, Play mungkin masih memproses, tunggu sebentar")
                time.sleep(10)
                continue
            warn(f"Paket pertama gagal: confirmed={z.get('confirmed')} price={z.get('price')}")
            note("Jika belum menekan konfirmasi, silakan jalankan ulang menu ini untuk mencoba lagi")
            return

        cur_due = get_due(navigate=(_DUE_CACHE['t'] == 0))
        plan = get_plan()

        print()
        print("  " + DIM("── Status Saat Ini ──"))
        note(f"Langganan   : {info.get('productId')}")
        note(f"No. Order   : {info.get('orderId')}")
        if plan:
            note(f"Paket       : {plan}")
        note(f"Kedaluwarsa : {cur_due or 'tidak terbaca'}")

        print()
        print("  " + DIM("── (1) Bisa Di-stack (4 offer pada produk yang sama, total 30 bln) ──"))
        for i, (sku, off, desc) in enumerate(STACK_CHAIN, 1):
            if i == 5:
                print()
                print("  " + DIM("── (2) Paket Mandiri (langsung jadi, tidak bisa di-stack dengan atas) ──"))
            print(f"    {DIM(f'[{i}]'.ljust(4))} {pad(desc, 38)} {DIM(sku)}")
        print(f"    {DIM('[0] ')} Kembali ke menu utama")
        print()
        print("  " + DIM("Tips ── Setiap paket hanya sekali pakai; yang tidak valid akan dilewati ──"))
        print("  " + DIM("     Untuk durasi terpanjang: pilih berurutan [1][2][3][4]"))

        sel = ask("\nPilih paket untuk stack", "0").strip()
        if sel in ("0", "", "q"):
            note("Keluar dari menu stack")
            break
        try:
            idx = int(sel) - 1
            if not (0 <= idx < len(STACK_CHAIN)):
                warn("Nomor di luar jangkauan")
                continue
        except Exception:
            warn("Input tidak valid")
            continue

        sku, off, desc = STACK_CHAIN[idx]
        print()
        print("  " + CYAN(f"── {desc} ──"))
        note(f"SKU target  : {sku}")
        note(f"offer       : {off}")
        note(f"Kedaluwarsa : {cur_due or 'tidak terbaca'}")
        before_order = info.get("orderId")

        if not confirm("Jalankan paket ini?"):
            note("Paket ini dibatalkan")
            continue

        pid = start_app()
        if not pid:
            warn("Aplikasi gagal dibuka")
            continue
        res = core.run_upgrade(pid, sku, info["token"], mode=5, offer_id=off)
        if not (res.get("launched") and res["launched"].get("code") == 0):
            warn(f"Layar checkout gagal dibuka: {res.get('launched') or res.get('errors')}")
            note("Paket ini mungkin tidak cocok dengan status langganan saat ini, coba paket lain")
            continue

        time.sleep(6)
        after = core.read_token_any()
        if after and after.get("orderId") != before_order:
            ok(f"Berhasil → {after.get('productId')}")
            d = get_due(navigate=True)
            if d:
                note(f"Kedaluwarsa baru : {d}")
            LAST = f"Stack {desc} → berakhir {d or '?'}"
        else:
            note("No. order tidak berubah, paket ini belum aktif (mungkin sudah pernah dipakai)")
            LAST = f"Stack {desc} → tidak aktif"
        print()


def _pick_ultra(table, name):
    """Pilih satu paket dari tabel Ultra"""
    print()
    for i, (sku, off, desc) in enumerate(table, 1):
        print(f"  {DIM('[' + str(i) + ']')} {pad(desc, 60)} {DIM(sku)}")
    sel = ask(f"\nPilih paket {name}", "1")
    try:
        idx = int(sel) - 1
        if 0 <= idx < len(table):
            return table[idx]
    except Exception:
        pass
    return table[0]


def _do_upgrade(sku, off, desc):
    """Jalankan upgrade proration, tampilkan status sebelum/sesudah & parse checkout"""
    global LAST
    info = core.read_token_any()
    if not info:
        err("Token tidak terbaca — perlu langganan aktif terlebih dahulu (Pro atau Ultra)")
        print()
        print("  " + DIM("Kedua metode pembacaan sudah dicoba:"))
        print("  " + DIM("  ① library.db — butuh root + sqlite3 di perangkat"))
        print("  " + DIM("  ② Frida queryPurchasesAsync — tidak butuh root, tapi Play harus terhubung"))
        print()
        print("  Kemungkinan penyebab:")
        print("    · Akun ini memang tidak punya langganan aktif (cek di [14] → [6] Halaman Langganan)")
        print("    · Layanan Play belum login / login dengan akun berbeda")
        print("    · Langganan sudah di-refund & ditarik kembali (sering terjadi pada free trial)")
        print("    · module_521.apk belum terpasang di perangkat (jalankan [15] → [4] Pasang ulang frida)")
        return

    print()
    print("  " + DIM("── Status Saat Ini ──"))
    note(f"Langganan   : {info.get('productId')}")
    note(f"No. Order   : {info.get('orderId')}")
    before_due = get_due(navigate=True)
    note(f"Kedaluwarsa : {before_due or 'tidak terbaca'}")
    print()
    print("  " + DIM("── Target Upgrade ──"))
    note(f"Produk      : {sku}")
    note(f"Paket       : {desc}")
    note(f"offer       : {off}")
    note("Mode        : mode 5 CHARGE_FULL_PRICE (sisa durasi lama dikonversi & ditambah)")
    print()
    print("  " + DIM("── Perkiraan ──"))
    note("Hari ini bayar 1 bulan, sisa nilai langganan lama dikonversi menjadi hari langganan baru")
    note("Hari proration ≈ sisa bulan Pro × harga bulanan Pro ÷ harga bulanan Ultra × 30")
    note("Checkout akan menampilkan 'N hari (termasuk M hari hasil proration)', jadikan itu patokan")
    print()
    warn("Langkah ini benar-benar akan mengubah langganan dan menagih pembayaran awal")
    if not confirm("Lanjut?"):
        note("Dibatalkan")
        return

    pid = start_app()
    if not pid:
        return
    res = core.run_upgrade(pid, sku, info["token"], mode=5, offer_id=off)
    print()
    if not (res.get("launched") and res["launched"].get("code") == 0):
        err(f"Layar checkout gagal dibuka: {res.get('launched') or res.get('errors')}")
        if res.get("errors"):
            note("Offer kemungkinan sudah tidak berlaku, silakan coba paket lain")
        LAST = "Upgrade proration → gagal"
        return

    for _ in range(4):
        time.sleep(2)
        q = parse_sheet()
        if q.get("first_price"):
            break
    print("  " + DIM("── Ringkasan Checkout ──"))
    q = show_sheet_summary()
    print()
    print("  " + DIM("── Teks Asli Checkout ──"))
    print("  " + (q.get("raw") or "")[:600])
    print()
    note("Script tidak akan klik 'Langganan'. Pastikan nominal & proration sesuai lalu klik sendiri.")
    LAST = (f"Upgrade proration {desc} → awal {q.get('first_price', '?')}"
            f" / proration {q.get('prorated_days', '?')} hari")


def act_upgrade_5x():
    """Upgrade proration Ultra 5X (20TB)"""
    title("Ultra 5X · Upgrade Proration 20TB")
    if not need_ready():
        return
    guide(
        "Upgrade langganan Pro saat ini menjadi Ultra 20TB (harga normal US$99.99/bln).\n"
        "Menggunakan proration mode 5: hari ini bayar 1 bulan, seluruh sisa waktu lama dikonversi ke hari Ultra.",
        "Rumus proration: sisa bulan Pro × harga bulanan Pro ÷ harga bulanan Ultra × 30.\n"
        "Hasil uji: sisa Pro 26,5 bulan → 191 hari (termasuk proration 160 hari), aktif s/d 2027-06-06.\n"
        "Biaya efektif US$15.70/bln, setara diskon 84% dari harga normal.",
        "Hari ini benar-benar akan ditagih US$99.99.\n"
        "Mendapat 191 hari Ultra, tetapi sisa durasi Pro lama akan habis/dikonversi.\n"
        "Mode 1/2/3/4 akan ditolak Play; hanya mode 5 yang berhasil.")
    sku, off, desc = _pick_ultra(ULTRA_5X, "20TB")
    _do_upgrade(sku, off, desc)


def act_upgrade_20x():
    """Upgrade proration Ultra 20X (30TB)"""
    title("Ultra 20X · Upgrade Proration 30TB")
    if not need_ready():
        return
    guide(
        "Upgrade langganan saat ini menjadi Ultra 30TB (paket tertinggi, kuota AI 20x).\n"
        "Penyimpanan 30TB + model Gemini terkuat, harga normal US$199.99/bln.",
        "Rumus proration sama dengan 20TB: sisa bulan Pro × harga Pro ÷ harga 30TB × 30.\n"
        "Karena harga 30TB 2x lipat dari 20TB, jumlah hari proration menjadi separuhnya.\n"
        "Hasil uji: sisa Pro 26,5 bulan → 108 hari (termasuk proration 80 hari), aktif s/d 2027-03-14.",
        "Hari ini benar-benar ditagih US$199.99 (lebih mahal $100 dari 20TB dan lebih pendek 83 hari).\n"
        "Pilih paket ini hanya jika memang membutuhkan 30TB atau kuota AI 20x.")
    sku, off, desc = _pick_ultra(ULTRA_20X, "30TB")
    _do_upgrade(sku, off, desc)


def _scan_play_old(cur):
    """扫描 Play 里属于其他账号的残留，返回 (prefs_keys, db_records)"""
    prefs = set()
    r = core.sh("shell",
                "grep -rhoE 'name=\"[^\"]*[a-z0-9._%+-]+@gmail\\.com[^\"]*\"' "
                "/data/data/com.android.vending/shared_prefs/ 2>/dev/null")
    for line in (r or "").splitlines():
        m = re.search(r'name="([^"]+)"', line)
        if not m:
            continue
        k = m.group(1)
        am = re.search(r'([a-z0-9._%+-]+@gmail\.com)', k)
        if am and am.group(1).lower() != cur.lower():
            prefs.add((k, am.group(1)))

    db_records = []
    tmp = Path(tempfile.gettempdir()) / "play_lib.db"
    try:
        core.sh("pull", "/data/data/com.android.vending/databases/library.db",
                str(tmp), timeout=60)
        if tmp.exists():
            import sqlite3
            import json as _json
            con = sqlite3.connect(str(tmp))
            for acc, lib, dt, data in con.execute(
                    "select account, library_id, doc_type, inapp_purchase_data from ownership"):
                if not acc or acc.strip().lower() == cur.lower():
                    continue
                pid = ""
                try:
                    pid = (_json.loads(data or "{}") or {}).get("productId", "")
                except Exception:
                    pass
                db_records.append((acc, lib, dt, pid))
            con.close()
    except Exception as e:
        warn(f"Gagal membaca library.db: {e}")
    finally:
        try:
            tmp.unlink()
        except Exception:
            pass
    return prefs, db_records


def act_clean_play_data():
    """Bersihkan sisa data akun lain di Play Store (kunci prefs + catatan library.db)"""
    global LAST
    title("Bersihkan Data Akun Lama Play Store")
    if not need_device():
        return
    guide(
        "Menghapus sisa konfigurasi dan catatan langganan milik akun lain di Play Store.\n"
        "Data akun yang sedang aktif tidak diubah.",
        "Jika sering berganti akun, database lokal Play bisa menyimpan sisa catatan akun lama,\n"
        "yang dapat menyebabkan pembacaan token tertukar. Pembersihan ini membantu mencegah konflik.",
        "Otomatis dicadangkan dulu ke /data/local/tmp/play_backup_<waktu>/\n"
        "agar bisa dipulihkan kembali bila perlu.")

    cur = core.current_account()
    if not cur:
        err("Akun aktif belum terbaca, jalankan menu 1 terlebih dulu")
        return
    note(f"Akun aktif : {cur}")
    note("Hanya menghapus sisa akun lain; data akun aktif tidak disentuh")
    print()

    prefs, recs = _scan_play_old(cur)

    print("  " + DIM("── Kunci akun lama di shared_prefs ──"))
    if prefs:
        for k, acc in sorted(prefs, key=lambda x: (x[1], x[0])):
            print(f"    {acc:34s} {DIM(k[:58])}")
    else:
        print("    (tidak ada)")

    print()
    print("  " + DIM("── Catatan langganan akun lama di library.db ──"))
    if recs:
        seen = set()
        for acc, lib, dt, pid in recs:
            key = (acc, pid)
            if key in seen:
                continue
            seen.add(key)
            print(f"    {acc:34s} lib={lib} doc={dt} {DIM(pid or '(tanpa productId)')}")
        note(f"    Total {len(recs)} catatan")
    else:
        print("    (tidak ada)")
    print()

    if not prefs and not recs:
        ok("Tidak ada sisa data yang perlu dibersihkan")
        LAST = "Bersihkan Play → Tidak ada sisa"
        return

    warn(f"Akan menghapus {len(prefs)} kunci prefs + {len(recs)} catatan langganan")
    note("Cadangan otomatis disimpan ke /data/local/tmp/play_backup_<waktu>/")
    note("Play Store akan dihentikan paksa lalu dimulai ulang")
    print()
    if not confirm("Lanjutkan?"):
        note("Dibatalkan")
        return

    stamp = time.strftime("%Y%m%d_%H%M%S")
    bdir = f"/data/local/tmp/play_backup_{stamp}"
    core.sh("shell", f"mkdir -p {bdir}")

    core.sh("shell", f"cp -r /data/data/com.android.vending/shared_prefs {bdir}/ 2>/dev/null")
    core.sh("shell", f"cp /data/data/com.android.vending/databases/library.db {bdir}/ 2>/dev/null")
    ok(f"Dicadangkan ke {bdir}")

    core.sh("shell", "am force-stop com.android.vending")
    time.sleep(2)

    removed = 0
    prefs_dir = "/data/data/com.android.vending/shared_prefs"
    files = (core.sh("shell", f"ls {prefs_dir}") or "").split()
    for fn in files:
        if not fn.endswith(".xml"):
            continue
        path = f"{prefs_dir}/{fn}"
        body = core.sh("shell", f"cat '{path}' 2>/dev/null")
        if not body:
            continue
        orig = body
        for k, _acc in prefs:
            body = re.sub(r'\s*<[^>]*name="' + re.escape(k) + r'"[^>]*/>', '', body)
            body = re.sub(r'\s*<[^>]*name="' + re.escape(k) + r'"[^>]*>.*?</[^>]+>', '', body, flags=re.S)
        if body != orig:
            tmp = Path(tempfile.gettempdir()) / "prefs_fix.xml"
            tmp.write_text(body, encoding="utf-8")
            core.sh("push", str(tmp), path, timeout=60)
            core.sh("shell", f"chown u0_a58:u0_a58 '{path}' 2>/dev/null")
            try:
                tmp.unlink()
            except Exception:
                pass
            removed += 1
    ok(f"prefs dibersihkan ({removed} file)")

    if recs:
        tmp = Path(tempfile.gettempdir()) / "play_lib_fix.db"
        try:
            core.sh("pull", "/data/data/com.android.vending/databases/library.db",
                    str(tmp), timeout=60)
            if tmp.exists():
                import sqlite3
                con = sqlite3.connect(str(tmp))
                n = 0
                for acc, lib, dt, pid in recs:
                    cur2 = con.execute(
                        "delete from ownership where account=? and library_id=? and doc_type=?",
                        (acc, lib, dt))
                    n += cur2.rowcount
                con.commit()
                con.close()
                core.sh("push", str(tmp),
                        "/data/data/com.android.vending/databases/library.db", timeout=60)
                core.sh("shell", "chown u0_a58:u0_a58 "
                                 "/data/data/com.android.vending/databases/library.db 2>/dev/null")
                core.sh("shell", "chmod 600 "
                                 "/data/data/com.android.vending/databases/library.db 2>/dev/null")
                ok(f"library.db dibersihkan ({n} baris)")
                core.sh("shell", "rm -f /data/data/com.android.vending/databases/library.db-wal "
                                 "/data/data/com.android.vending/databases/library.db-shm 2>/dev/null")
        except Exception as e:
            warn(f"Gagal membersihkan library.db: {e}")
        finally:
            try:
                tmp.unlink()
            except Exception:
                pass

    print()
    note("Membuka ulang Play Store agar perubahan berlaku")
    core.sh("shell", "monkey -p com.android.vending -c android.intent.category.LAUNCHER 1")
    time.sleep(6)

    prefs2, recs2 = _scan_play_old(cur)
    print()
    clear_cache("setelah membersihkan data Play")
    if not prefs2 and not recs2:
        ok("Cek ulang: sisa data sudah bersih")
        LAST = f"Bersihkan Play → Selesai (backup {bdir})"
    else:
        warn(f"Cek ulang: masih tersisa {len(prefs2)} kunci / {len(recs2)} catatan")
        note("Sebagian kunci wajar jika ditulis ulang otomatis oleh Play")
        LAST = "Bersihkan Play → Sebagian selesai"


def act_read_token():
    """Baca purchaseToken langganan aktif (dari library.db Play Store)"""
    global LAST
    title("Baca purchaseToken")
    if not need_device():
        return
    guide(
        "Membaca token langganan aktif (purchaseToken) dari database lokal Play Store.\n"
        "Token ini diperlukan sebagai referensi saat melakukan perubahan/upgrade langganan.",
        "Antarmuka perubahan langganan Play memerlukan token paket lama agar sistem\n"
        "mengenali bahwa Anda mengubah paket yang sudah ada, bukan membeli paket terpisah.",
        "Langganan yang dibatalkan namun masih dalam masa aktif tetap bisa terbaca.\n"
        "Jika tidak terbaca, biasanya akun belum pernah memuat langganan di perangkat ini.")
    note("Sumber data: tabel ownership pada library.db Play Store")
    clear_cache("sebelum membaca token")
    info = core.read_token_any()
    if not info:
        err("Token tidak terbaca — akun mungkin tidak punya langganan atau datanya sudah terhapus")
        LAST = "Baca token → Tidak terbaca"
        return
    print()
    note(f"Akun    : {info.get('account')}")
    note(f"Produk  : {info.get('productId')}")
    note(f"Order   : {info.get('orderId')}")
    note(f"Status  : {info.get('state')} (0 = aktif)")
    tok = info.get('token') or ''
    note(f"Token   : {tok[:48]}…")
    note(f"Panjang : {len(tok)} byte")
    ok("Token berhasil dibaca")
    LAST = f"Baca token → {info.get('productId')}"


def act_upgrade():
    """Upgrade dari langganan aktif ke Ultra 20TB introprice (konversi masa aktif)"""
    global LAST
    title("Upgrade Ultra 20TB · introprice (Prorata)")
    if not need_device() or not need_frida():
        return

    info = core.read_token_any()
    if not info:
        err("purchaseToken tidak terbaca — akun tidak punya langganan aktif untuk mode upgrade")
        note("Jika langganan dibatalkan, aktifkan kembali dulu di halaman langganan Play")
        return

    print()
    note(f"Langganan saat ini : {info.get('productId')}")
    note(f"Nomor order        : {info.get('orderId')}")
    note(f"Token              : {(info.get('token') or '')[:40]}… ({len(info.get('token') or '')} byte)")
    print()
    note(f"Produk tujuan      : g1.20tb.3months_ip_75p.acq")
    note(f"Tarif              : Periode awal introprice (25% harga normal), lalu normal setelah 3 bulan")
    note(f"Mode upgrade       : mode 5 CHARGE_FULL_PRICE")
    note(f"Prorata            : Sisa masa aktif paket lama akan dikonversi ke paket baru")
    print()

    warn("Langkah ini mengubah langganan dan menagih periode awal")
    if not confirm("Lanjutkan?"):
        note("Dibatalkan")
        return

    pid = start_app()
    if not pid:
        return
    res = core.run_upgrade(pid, "g1.20tb.3months_ip_75p.acq",
                           info["token"], mode=5, offer_id="introprice")
    print()
    if not (res.get("launched") and res["launched"].get("code") == 0):
        err(f"Checkout upgrade gagal dibuka: {res.get('launched') or res.get('errors')}")
        LAST = "Upgrade Ultra → Gagal"
        return

    for _ in range(4):
        time.sleep(2)
        q = parse_sheet()
        if q.get('first_price'):
            break
    print()
    print("  " + DIM("── Ringkasan Checkout ──"))
    q = show_sheet_summary()
    print()
    print("  " + DIM("── Teks Mentah Checkout ──"))
    print("  " + (q.get('raw') or '')[:600])
    print()
    note("Script tidak menekan tombol langganan. Konfirmasi manual setelah nominal & prorata sesuai.")
    LAST = f"Upgrade Ultra → Awal {q.get('first_price', '?')} / Prorata {q.get('prorated_days', '?')} hari"


def act_subscription():
    if not need_device():
        return
    title("Halaman Langganan")
    core.sh("shell", "am start -a android.intent.action.VIEW "
                     "-d 'https://play.google.com/store/account/subscriptions'")
    time.sleep(9)
    dump_screen()


def act_tap_text():
    if not need_device():
        return
    title("Klik Tombol Berdasarkan Teks")
    dump_screen(with_index=True)
    s = ask("\nTeks yang akan diklik (harus persis, kosong = kembali)")
    if not s:
        return
    if core.tap_button_exact(s):
        ok(f"Sudah klik 「{s}」")
        time.sleep(2)
        dump_screen()
    else:
        err(f"Tidak menemukan node dengan teks persis 「{s}」")


def act_tap_xy():
    if not need_device():
        return
    title("Klik Berdasarkan Koordinat")
    dump_screen(with_index=True)
    xy = ask("\nMasukkan x y (kosong = kembali)")
    if not xy:
        return
    try:
        x, y = [int(v) for v in xy.replace(",", " ").split()[:2]]
    except Exception:
        err("Format tidak valid, butuh dua angka bulat")
        return
    core.tap(x, y)
    ok(f"Sudah klik ({x},{y})")
    time.sleep(2)
    dump_screen()


def act_type():
    if not need_device():
        return
    title("Ketik Teks ke Kolom Input Aktif")
    pos = core.find_edit()
    if not pos:
        err("Tidak ada kolom input di layar saat ini")
        return
    core.tap(*pos)
    time.sleep(1)
    s = ask("Teks yang akan diketik (kosong = kembali)")
    if not s:
        return
    core.type_text(s)
    ok("Teks sudah diketik")
    time.sleep(1)
    dump_screen()


def act_key():
    if not need_device():
        return
    title("Kirim Tombol Navigasi")
    print(f"  {DIM('[1]')} Kembali   {DIM('[2]')} Beranda   {DIM('[3]')} Enter   {DIM('[4]')} Kosongkan input")
    k = ask("Pilih", "1")
    mapping = {"1": "4", "2": "3", "3": "66"}
    if k in mapping:
        core.sh("shell", f"input keyevent {mapping[k]}")
        ok("Sudah dikirim")
    elif k == "4":
        for _ in range(60):
            core.sh("shell", "input keyevent 67")
        ok("Sudah dikosongkan")
    time.sleep(1)
    dump_screen()


def act_close_app():
    if not need_device():
        return
    core.sh("shell", f"am force-stop {core.PKG}")
    ok("Google One sudah ditutup")


def act_install():
    title("Pasang / Perbarui frida")
    note("Versi dikunci ke 16.5.9 agar cocok dengan komponen terverifikasi")
    if not confirm("Mulai pemasangan?"):
        return
    r = subprocess.run([sys.executable, "-m", "pip", "install", "frida==16.5.9"])
    ok("Selesai" if r.returncode == 0 else "Gagal, cek output di atas")


def act_clean():
    if not need_device():
        return
    title("Bersihkan Komponen Perangkat")
    note("Akan menghapus: /data/local/tmp/frida-server, /data/local/tmp/module_521.apk")
    note("Tidak menyentuh: aplikasi Google One maupun akun yang login")
    if not confirm("Konfirmasi pembersihan?"):
        return
    core.sh("shell", f"rm -f {core.FRIDA_REMOTE} {core.MODULE_REMOTE}")
    ok("Sudah dibersihkan")
    refresh_status(quiet=True)


# ---------- 菜单 ----------
# ---------- Daftar SKU untuk stack dan upgrade ----------
STACK_CHAIN = [
    ("g1.2tb.ai.subs_variant", "12months-eft", "Pro 5TB · Gratis 12 bulan [Pembuka]"),
    ("g1.2tb.ai.subs_variant", "6months-eft", "Pro 5TB · Gratis 6 bulan"),
    ("g1.2tb.ai.subs_variant", "6months-eft-2", "Pro 5TB · Gratis 6 bulan (cadangan 1)"),
    ("g1.2tb.ai.subs_variant", "6months-eft-ss-2026", "Pro 5TB · Gratis 6 bulan (cadangan 2)"),
    ("g1.2tb.ai.18months_eft", "eft-18months", "Pro 5TB · Gratis 18 bulan (mandiri)"),
    ("g1.2tb.ai.15months_eft", "eft-15months", "Pro 5TB · Gratis 15 bulan (mandiri)"),
    ("g1.2tb.ai.12months_eft.2", "eft-12months", "Pro 5TB · Gratis 12 bulan (varian .2)"),
    ("g1.2tb.ai.12months_eft.3", "eft-12months", "Pro 5TB · Gratis 12 bulan (varian .3)"),
    ("g1.2tb.ai.12months_eft", "eft-12months", "Pro 5TB · Gratis 12 bulan (mandiri)"),
    ("g1.2tb.ai.6months_eft.2", "eft-6months", "Pro 5TB · Gratis 6 bulan (varian .2)"),
    ("g1.2tb.ai.6months_eft.3", "eft-6months", "Pro 5TB · Gratis 6 bulan (varian .3)"),
    ("g1.2tb.ai.6months_eft", "eft-6months", "Pro 5TB · Gratis 6 bulan (mandiri)"),
    ("g1.2tb.ai.4months_eft", "eft-4months", "Pro 5TB · Gratis 4 bulan (mandiri)"),
    ("g1.2tb.ai.3months_eft", "eft-3months", "Pro 5TB · Gratis 3 bulan (mandiri)"),
    ("g1.2tb.ai.2months_eft", "eft-2months", "Pro 5TB · Gratis 2 bulan (mandiri)"),
    ("g1.play.2tb.ai", "eft-3mo", "Pro 5TB · Gratis 3 bulan (jalur play)"),
    ("g1.play.helium", "eft-12mo", "AI Plus 400GB · Gratis 12 bulan"),
    ("g1.play.helium", "eft-6mo", "AI Plus 400GB · Gratis 6 bulan"),
    ("g1.play.helium", "eft-3mo", "AI Plus 400GB · Gratis 3 bulan"),
    ("g1.play.helium", "eft-1mo", "AI Plus 400GB · Gratis 1 bulan"),
    ("g1.2tb.subs_variant", "6months-eft", "AI Plus 2TB · Gratis 6 bulan"),
    ("g1.2tb.subs_variant", "3months-eft", "AI Plus 2TB · Gratis 3 bulan"),
    ("g1.2tb.6months_eft", "freetrial", "AI Plus 2TB (mandiri) · Gratis 6 bulan"),
    ("g1.2tb.3months_eft", "freetrial", "AI Plus 2TB (mandiri) · Gratis 3 bulan"),
    ("g1.200gb.3months_eft", "freetrial", "200 GB · Gratis 3 bulan"),
    ("g1.100gb.3months_eft", "freetrial", "100 GB · Gratis 3 bulan"),
    ("g1.30gb.1month_eft", "eft-1month", "30 GB · Gratis 1 bulan"),
    ("g1.youtube_premium_individual_add_on", "eft-1mo", "YouTube Premium · Gratis 1 bulan"),
]

ULTRA_5X = [
    ("g1.20tb.v2",   "", "20TB · US$99.99/bln → estimasi ~191 hari (konversi ~160 hari)"),
    ("g1.play.20tb", "", "20TB · Jalur harga lain · US$99.99 / ~191 hari"),
]

ULTRA_20X = [
    ("g1.ai.pro",      "", "30TB · US$199.99/bln → estimasi ~108 hari (konversi ~80 hari)"),
    ("g1.play.ai.pro", "", "30TB · Jalur harga lain · US$199.99 / ~108 hari"),
]


# ---------- 外挂脚本：扫全量 / 兑换链接 / Jio ==========
def _run_script(name, args=None):
    """Jalankan skrip Python pendamping di direktori yang sama dengan output langsung"""
    import subprocess
    import sys
    here = Path(__file__).resolve().parent
    p = here / name
    if not p.exists():
        err(f"File {name} tidak ditemukan di direktori yang sama dengan g1menu.py")
        return
    cmd = [sys.executable, str(p)] + list(args or [])
    print()
    note("Menjalankan: " + " ".join(cmd[1:]))
    print("  " + DIM("─" * 56))
    try:
        subprocess.run(cmd, cwd=str(here))
    except KeyboardInterrupt:
        print("\n  Dihentikan")
    print("  " + DIM("─" * 56))


def act_token_diag():
    """Diagnostik: periksa pembacaan token langganan"""
    title("Diagnostik: Baca Token Langganan")
    guide(
        "Script memiliki 3 jalur pembacaan token dan menguji semuanya:\n"
        "  ① sqlite3 di perangkat membaca library.db (butuh root + sqlite3)\n"
        "  ② adb pull database utama lalu dibaca Python (tidak membaca WAL)\n"
        "  ③ Frida memanggil queryPurchasesAsync (tidak butuh root)\n\n"
        "Jalur ① dan ② dapat membaca riwayat langganan lama; hanya ③ yang menampilkan status aktif saat ini.",
        "Gunakan menu ini jika bingung apakah akun memiliki langganan aktif atau tidak.",
        None)
    if not need_device():
        return
    acct = core.current_account()
    print()
    print("  " + DIM("── Lingkungan ──"))
    note(f"Perangkat : {core.SERIAL}")
    note(f"Akun      : {acct or 'belum terbaca (Play belum login?)'}")
    sdk = ""
    try:
        sdk = core.sh("shell", "getprop ro.build.version.sdk").strip()
    except Exception:
        pass
    note(f"SDK       : {sdk or '?'}")
    has_sqlite = ""
    try:
        has_sqlite = core.sh("shell", "command -v sqlite3 || which sqlite3").strip()
    except Exception:
        pass
    note(f"sqlite3   : {has_sqlite or 'tidak tersedia di perangkat (jalur ① akan gagal)'}")
    print()

    print("  " + DIM("── ① library.db ──"))
    r1 = None
    try:
        r1 = core.read_purchase_token()
    except Exception as e:
        warn(f"Error: {e}")
    if r1:
        ok(f"Terbaca {r1.get('productId')}")
        note(f"  Order {r1.get('orderId')}  token {len(r1.get('token') or '')}B")
        note("  Catatan: data ini bisa berupa riwayat langganan yang sudah dibatalkan")
    else:
        warn("Tidak terbaca")
    print()

    print("  " + DIM("── ③ Frida queryPurchasesAsync ──"))
    r3 = None
    try:
        r3 = core.read_purchase_token_frida()
    except Exception as e:
        warn(f"Error: {e}")
    if r3:
        ok(f"Terbaca {r3.get('productId')} (aktif)")
        note(f"  Order {r3.get('orderId')}  token {len(r3.get('token') or '')}B")
    else:
        warn("Tidak ada langganan aktif di Play Store")
    print()

    print("  " + DIM("── Kesimpulan ──"))
    if r3:
        ok("Ada langganan aktif, bisa dipakai untuk upgrade")
    elif r1:
        warn("Hanya ada riwayat lama, langganan sudah tidak aktif")
        note("  Biasanya terjadi jika langganan sudah berakhir/dibatalkan")
        note("  Tidak bisa dipakai upgrade/stack, perlu order baru")
    else:
        warn("Tidak terbaca sama sekali")
        note("  Periksa: apakah Play sudah login, akun sesuai, atau pasang ulang frida")
    pause()


def act_race():
    """Alur cepat: uji coba gratis lalu langsung beralih ke Ultra"""
    title("Alur Cepat: Uji Coba Gratis → Pindah Ultra")
    guide(
        "Setelah konfirmasi tahap pertama, script memantau library.db setiap 300ms;\n"
        "begitu token muncul, checkout upgrade langsung dibuka tanpa menunggu callback tambahan.",
        "Mempercepat transisi dari paket uji coba ke paket Ultra dalam satu rangkaian.",
        "Langkah ini melakukan transaksi sungguhan. Periksa nominal checkout sebelum menyetujui tahap kedua.")
    print()
    print("  Mode upgrade:")
    print("    2  Bayar selisih (prorata sisa periode)")
    print("    6  Jadwal perubahan (Rp 0 hari ini, berlaku saat paket lama berakhir)")
    print("    5  Tarif penuh + konversi (bayar 30 hari + prorata paket lama)")
    print("    8  Berlaku segera + refund paket lama")
    mode = ask("Pilih mode", "2")
    print()
    print("  Paket uji coba (Enter = g1.2tb.ai.3months_eft / eft-3months):")
    print("    g1.2tb.ai.15months_eft / eft-15months   15 bulan")
    print("    g1.2tb.ai.12months_eft / eft-12months   12 bulan")
    print("    g1.2tb.ai.6months_eft  / eft-6months     6 bulan")
    print("    g1.2tb.ai.3months_eft  / eft-3months     3 bulan")
    trial = ask("SKU uji coba", "g1.2tb.ai.3months_eft").strip()
    offer = ask("offerId", "eft-3months").strip()
    ultra = ask("SKU Ultra tujuan", "g1.20tb.v2").strip()
    if not confirm(f"\nJalankan: {trial} → {ultra} mode={mode}?"):
        return
    _run_script("g1_race.py", ["--trial", trial, "--offer", offer,
                               "--ultra", ultra, "--mode", str(mode)])


def act_race_dry():
    """Simulasi alur cepat: hanya buka checkout pertama tanpa klik beli"""
    title("Simulasi Alur Cepat (Buka Checkout Saja)")
    guide(
        "Menjalankan bagian awal alur: membuka checkout uji coba gratis dan mencari tombol langganan,\n"
        "lalu berhenti tanpa menekan beli untuk mengecek ketersediaan paket gratis di akun ini.",
        "Disarankan dicoba terlebih dulu sebelum menjalankan alur penuh.",
        None)
    trial = ask("SKU uji coba", "g1.2tb.ai.3months_eft").strip()
    offer = ask("offerId", "eft-3months").strip()
    _run_script("g1_race.py", ["--trial", trial, "--offer", offer, "--dry"])


def act_race_scan():
    """Pindai paket gratis yang masih tersedia di akun ini"""
    title("Pindai Sisa Paket Gratis")
    guide(
        "Memeriksa seluruh keluarga SKU eft untuk menampilkan daftar paket gratis yang masih tersedia di akun ini.",
        "Berguna untuk melihat paket apa saja yang tersisa sebelum memilih paket uji coba.",
        "Hanya baca (read-only), tidak memakai kuota promo.")
    if not confirm("Mulai pemindaian?"):
        return
    _run_script("g1_18m_ultra.py", ["--trial", "auto", "--dry"])


# Daftar paket Play ChatGPT (wilayah JP)
GPT_TIERS = {
    "100": ("Pro Lite", "oai.chatgpt.prolite", 16800),
    "200": ("Pro",      "oai.chatgpt.pro",      30000),
    "500": ("Pro Max",  "oai.chatgpt.promax",   84000),
}


def act_gpt_read():
    """ChatGPT: baca harga prorata di layar checkout saat ini"""
    title("ChatGPT · Baca Checkout Saat Ini")
    guide(
        "Hanya membaca layar yang sedang terbuka tanpa navigasi otomatis.\n"
        "Buka halaman langganan / checkout di ChatGPT secara manual, lalu script menghitung nominal tagihan.",
        "Cocok untuk mengecek penurunan harga prorata sebelum berlangganan.",
        None)
    _run_script("gpt_promax.py", ["--read"])


def act_gpt_expiry():
    """ChatGPT: hitung waktu jatuh tempo dan tabel prorata"""
    title("ChatGPT · Jatuh Tempo & Tabel Prorata")
    guide(
        "Menghitung batas akhir 30 hari berdasarkan purchaseTime serta perkiraan selisih biaya\n"
        "saat sisa waktu 24/12/6/3/2/1 jam.",
        "Membantu melihat jendela waktu mendekati akhir siklus.",
        "Hanya perhitungan lokal, tidak menyentuh perangkat.")
    _run_script("gpt_promax.py", ["--expiry"])


def act_gpt_inject():
    """ChatGPT: mode BillingClient (pilih ReplacementMode sendiri)"""
    title("ChatGPT · Mode BillingClient")
    guide(
        "Memanggil launchBillingFlow langsung dengan SubscriptionReplacementMode pilihan Anda.\n\n"
        "Catatan mode:\n"
        "  mode 2  Selisih prorata (bayar sisa hari tanpa reset siklus)\n"
        "  mode 5  Tarif penuh (bayar 1 bulan penuh, reset siklus)\n"
        "  mode 1/3 biasanya ditolak Play\n\n"
        "Script hanya membuka checkout dan membaca harga, tidak menekan tombol langganan.",
        "Untuk membandingkan nominal antar mode secara langsung.",
        "Hanya membuka checkout Play. Tidak ada penagihan jika tombol langganan tidak ditekan.")
    print()
    print("  Paket:")
    for k, (name, pid, price) in GPT_TIERS.items():
        print(f"    {k}  {name:10s} {pid:24s} ¥{price:,}/bln")
    tier = ask("Pilih paket", "500").strip() or "500"
    print()
    print("  Mode:")
    print("    2  CHARGE_PRORATED_PRICE (selisih prorata, default)")
    print("    5  CHARGE_FULL_PRICE     (tarif penuh)")
    mode = ask("Pilih mode", "2").strip() or "2"
    if not confirm(f"\nJalankan: paket {tier} mode={mode}?"):
        return
    _run_script("gpt_promax.py", ["--inject", "--mode", mode, "--tier", tier])


def act_gpt_buy():
    """ChatGPT: order dengan batas harga maksimal"""
    title("ChatGPT · Order dengan Batas Harga")
    guide(
        "Mengikuti UI aplikasi: buka halaman langganan -> pilih paket -> baca checkout -> konfirmasi.\n"
        "Script memverifikasi nominal terlebih dulu dan membatalkan jika melebihi batas harga.",
        "Memastikan transaksi hanya berjalan ketika nominal sudah sesuai batas yang ditentukan.",
        "Langkah ini akan membuat langganan sungguhan dan mengenakan biaya.")
    print()
    for k, (name, pid, price) in GPT_TIERS.items():
        print(f"    {k}  {name:10s} {price and f'¥{price:,}/bln'}")
    tier = ask("Pilih paket", "500").strip() or "500"
    mx = ask("Batas harga maksimal (batal jika melebihi)", "500").strip() or "500"
    try:
        mxv = float(mx)
    except Exception:
        mxv = 500.0
    if not confirm(f"\nJalankan order: paket {tier}, batas harga {mxv:g}?"):
        return
    _run_script("gpt_promax.py", ["--buy", "--tier", tier, "--max", str(mxv)])


def act_sweep():
    """Pindai semua SKU (hanya baca, tanpa order)"""
    title("Pindai Semua SKU")
    guide(
        "Mengirim daftar ~200 kandidat SKU ke Play Store untuk melihat semua paket dan harga di akun ini.\n"
        "Hanya membaca katalog, tidak membuka checkout, dan tidak memakai kuota promo.",
        "Cocok dijalankan setelah ganti akun atau ganti wilayah untuk melihat paket yang tersedia.",
        "Hanya baca (read-only). Karena kandidat banyak, proses memakan waktu sekitar 5-10 menit.")
    if not confirm("Mulai pemindaian?"):
        return
    _run_script("g1sweep.py")


def act_redeem():
    """Buka tautan promo Google One untuk uji coba panjang"""
    title("Buka Tautan Promo Google One")
    guide(
        "Tautan promo dari mitra Google (Jio / Pixel / Chromebook / Samsung, dll.)\n"
        "berformat https://one.google.com/offer/XXXX atau /redeem/XXXX.\n"
        "Saat dibuka di akun yang login, Google akan mengaitkan promo ke akun tersebut.",
        "Promo tertentu seperti gratis 18 bulan tidak ada di katalog standar dan hanya aktif lewat tautan redeem.",
        "Pastikan tautan valid. Script hanya membuka tautan dan membaca hasil, tidak menekan langganan.")
    url = ask("\n  Tautan redeem (kosongkan untuk cek akun saat ini saja)", "").strip()
    if not url:
        _run_script("g1redeem.py", ["--check"])
        return
    _run_script("g1redeem.py", ["--url", url, "--to-cashier"])


def act_jio():
    """Ambil tautan aktivasi 18 bulan dari nomor Jio India"""
    title("Ambil Tautan Promo 18 Bulan Jio")
    guide(
        "Promo gratis 18 bulan merupakan promo operator Jio (kode offer Z0241).\n"
        "Alur: nomor Jio -> verifikasi OTP -> backend Jio menerbitkan tautan -> buka di akun Google.",
        "Produk ini tidak tersedia langsung di katalog Play, sehingga perlu mengambil tautan aktivasi terlebih dulu.",
        "Membutuhkan nomor Jio India aktif yang belum pernah klaim promo ini.\n"
        "Script tidak melakukan pembayaran otomatis; Anda tetap menentukan sendiri apakah ingin membukanya.")
    num = ask("\n  Nomor Jio (10 digit, boleh diawali 91)", "").strip()
    if not num:
        note("Dibatalkan")
        return
    otp = ask("  Kode OTP yang diterima (kosongkan jika belum terima, untuk kirim OTP dulu)", "").strip()
    if otp:
        _run_script("g1jio.py", ["--number", num, "--otp", otp, "--redeem"])
    else:
        _run_script("g1jio.py", ["--number", num, "--send"])


# ---------- Tabel daftar paket Pro / Ultra ----------
def _offer_kind(label):
    """0=Gratis  1=Diskon  2=Normal"""
    low = label.lower()
    if "免费" in label or "gratis" in low:
        return 0
    if "off" in low or "折" in label or "diskon" in low:
        return 1
    return 2


_KIND_NAME = {0: "Gratis", 1: "Diskon", 2: "Normal"}


# ======================================================================
# 促销资格检查
#
# 2026-11-27 踩坑总结：Play 的免费试用和初次体验价都要求「新客」——
# 账号只要有过任何 Google One 订阅记录，就永久失去促销资格。
# 表现是：收银台能拉起、显示「免费试用 N 个月」，点订阅后 Play 回
# 「您不符合免费试用条件」或「无法购买您要买的商品」，然后转原价。
#
# 这个检查不消耗任何 offer，只读订单历史，先看清楚再决定要不要试。
# ======================================================================
def act_eligibility():
    """Cek kelayakan promo akun (uji coba gratis / harga perkenalan)"""
    global LAST
    title("Cek Kelayakan Promo (Gratis / Diskon)")
    if not need_device():
        return
    import sqlite3, tempfile, os as _os

    print()
    acc = core.current_account()
    note(f"Akun            : {acc}")

    info = core.read_token_any()
    note(f"Langganan aktif : {info.get('productId') if info else 'Tidak ada'}")

    db_hit = []
    tmp = _os.path.join(tempfile.gettempdir(), "g1_elig.db")
    try:
        core.sh("pull", "/data/data/com.android.vending/databases/library.db", tmp, timeout=60)
        con = sqlite3.connect(tmp)
        for a, doc in con.execute(
                "select account, doc_id from ownership where doc_id like 'subs:%'"):
            db_hit.append((a, doc))
        con.close()
    except Exception:
        pass
    finally:
        try:
            _os.unlink(tmp)
        except Exception:
            pass

    print()
    if db_hit:
        warn(f"Ditemukan {len(db_hit)} riwayat langganan di database lokal")
        for a, doc in db_hit[:5]:
            note(f"    {a} → {doc.split(':')[-1]}")
    else:
        ok("Tidak ada riwayat langganan di database lokal")

    core.sh("shell", "am start -a android.intent.action.VIEW "
                     "-d 'https://play.google.com/store/account/orderhistory'")
    txt = ""
    for _ in range(6):
        time.sleep(4)
        txt = core.screen_text() or ""
        if "预算与开支" in txt or "Budget & history" in txt or "Google AI" in txt:
            break
    hist = ("Google AI" in txt or "Google One" in txt or
            "已取消" in txt or "已退款" in txt or "Canceled" in txt or "Refunded" in txt)
    readable = bool(txt.strip())
    print()
    if hist:
        warn("Terbaca riwayat langganan di halaman riwayat pesanan")
        note("Cuplikan: " + txt[:180].replace(" | ", " / "))
    elif readable:
        ok("Halaman riwayat pesanan terbaca, tidak ada riwayat Google One")
    else:
        note("Halaman riwayat pesanan tidak terbaca (normal pada WebView Android tertentu)")

    print()
    print("  " + DIM("── Kesimpulan ──"))
    if hist or db_hit:
        warn("Akun ini sudah punya riwayat langganan; kemungkinan besar tidak layak promo pengguna baru")
        note("Uji coba gratis / harga perkenalan Play hanya untuk akun yang belum pernah berlangganan.")
        note("Jika dipaksakan, Play biasanya menolak kelayakan uji coba dan mengalihkan ke harga normal.")
        note("Untuk promo gratis/diskon, gunakan akun baru tanpa riwayat pesanan Google One.")
        LAST = "Cek kelayakan → Ada riwayat, kemungkinan tidak layak promo"
    elif readable:
        ok("Tidak ditemukan riwayat langganan; akun berpotensi layak promo")
        note("Coba buka menu [6] untuk menguji checkout paket gratis.")
        LAST = "Cek kelayakan → Bersih, berpotensi layak"
    else:
        warn("Database lokal dan halaman riwayat tidak terbaca, belum bisa dipastikan")
        note("Cara paling akurat adalah langsung cek melalui menu [6]:")
        note("  · Jika checkout menampilkan promo dan bisa diproses → layak")
        note("  · Jika muncul pesan tidak memenuhi syarat uji coba → tidak layak")
        LAST = "Cek kelayakan → Tidak terbaca, silakan uji langsung"
    print()


def _offer_rank(label):
    """Urutkan paket gratis dari durasi terpanjang, diskon dari potongan terbesar"""
    kind = _offer_kind(label)
    m = re.search(r"(\d+)\s*(?:个月|bulan)", label, re.I)
    months = int(m.group(1)) if m else 0
    if kind == 0:
        return (0, -months, label)
    if kind == 1:
        d = re.search(r"(?:diskon\s*(\d+)\s*%|(\d+)\s*%?\s*off)", label, re.I)
        pct = int(d.group(1) or d.group(2)) if d else 0
        z = re.search(r"(\d+(?:\.\d+)?)\s*折", label)
        if z:
            pct = max(pct, int(round((10 - float(z.group(1))) * 10)))
        return (1, -pct, label)
    return (2, 0, label)


# ======================================================================
# 2026-11-26 实测可用清单 —— 只留 Play 上真实返回 offer 的 SKU
#
# 判断方法：queryProductDetailsAsync 一次查完，有返回的留下，n=0 的剔掉。
# 换号 / 换区之后重新跑 [4] 查当前账号优惠，再更新这两个集合。
# ======================================================================
USABLE_PRO = {
    # 免费档（同一商品上的 4 个 offer，可依次叠）
    "g1.2tb.ai.subs_variant",     # 12months-eft / 6months-eft / -2 / -ss-2026
    # 单档免费（各自独立商品，一档到位）
    "g1.2tb.ai.18months_eft",     # 免费 18 个月
    "g1.2tb.ai.15months_eft",     # 免费 15 个月
    "g1.2tb.ai.12months_eft",     # 免费 12 个月
    "g1.2tb.ai.6months_eft",      # 免费 6 个月
    "g1.2tb.ai.4months_eft",      # 免费 4 个月
    "g1.2tb.ai.3months_eft",      # 免费 3 个月
    "g1.2tb.ai.2months_eft",      # 免费 2 个月
    # .N 变体（2026-11-27 实测，各自独立商品）
    "g1.2tb.ai.12months_eft.2", "g1.2tb.ai.12months_eft.3",
    "g1.2tb.ai.6months_eft.2", "g1.2tb.ai.6months_eft.3",
    # 付费折扣（1 折 / 95% off 已全部下架，只剩这一档）
    "g1.2tb.ai.12months_ip_75p",  # 2.5 折，US$4.99/月 × 12
    "g1.2tb.ai.3months_ip_50p",   # 5 折 3 个月（2026-11-27 实测）
    "g1.2tb.ai.2months_ip_50p",   # 5 折 2 个月（2026-11-27 实测）
    "g1.2tb.ai.3months_eft",      # 免费 3 个月（2026-11-28 实测）
    "g1.2tb.ai.annual.1y_ip_50p_ghostbusters",   # 年付 5 折
    "g1.2tb.ai.annual.1year_ip_40p_alien",       # 年付 6 折
    "g1.play.sapphire",           # 捆绑包 JP¥1,280/月
    # 原价
    "g1.2tb.ai",                  # US$19.99/月
    "g1.2tb.ai.annual",           # US$199.99/年
}

USABLE_ULTRA = {
    # 2026-11-26 实测：Ultra 只剩这 4 个原价档，折扣档和试用档全部 n=0
    "g1.20tb.v2",                 # 20TB US$99.99/月
    "g1.play.20tb",               # 20TB 另一条定价线
    "g1.ai.pro",                  # 30TB US$199.99/月
    "g1.play.ai.pro",             # 30TB 另一条定价线
}

# 已下架，菜单里不再显示（留档备查）
DEAD_SKUS = {
    "g1.20tb", "g1.30tb",                     # 2026-11-22 / 26 下架
    "g1.2tb.ai.1months_eft",                  # 不存在
}


def _plan_items(plan_word):
    """按套餐筛出**可用** SKU：只留 USABLE_* 里的，实测上架排前面"""
    out, seen = [], set()
    allow = USABLE_PRO if plan_word == "PRO" else USABLE_ULTRA
    for k, l in _RAW_PLANS:
        if plan_word == "PRO":
            if "AI Pro" not in l:
                continue
        elif plan_word == "ULTRA":
            if "Ultra" not in l:
                continue
        spec = core.PLAN_SPEC.get(k) or ("", "", True, "")
        if spec[0] not in allow:      # 不在可用清单里 → 不显示
            continue
        if spec[0] in DEAD_SKUS:
            continue
        sig = (spec[0], spec[1])
        if sig in seen:               # 同一 SKU+offer 只留一条
            continue
        seen.add(sig)
        out.append((k, l))
    out.sort(key=lambda kv: (0 if _sku_of(kv[0]) in _VERIFIED else 1,
                             _offer_rank(kv[1])))
    return out


def _plan_key(sku, off):
    """给 (sku, offer) 找一个 PLAN_SPEC 的 key；找不到就临时造一个"""
    for k, v in core.PLAN_SPEC.items():
        if v[0] == sku and (v[1] or "") == (off or ""):
            return k
    k = "_adhoc"
    core.PLAN_SPEC[k] = (sku, off or "", True, sku)
    return k


def _apply_new_sub(sku, off, label):
    """Jika akun belum berlangganan, buka paket ini sebagai langganan baru"""
    global LAST
    print()
    warn("Akun ini saat ini tidak memiliki langganan aktif")
    note("Paket ini akan dibuka sebagai langganan baru, bukan ditumpuk ke paket lama")
    print()
    print("  " + DIM("── Paket Tujuan ──"))
    note(f"Paket    : {label}")
    note(f"Produk   : {sku}")
    note(f"Offer    : {off or '(default)'}")
    print()
    if not confirm("Buka checkout paket ini?"):
        note("Dibatalkan")
        return

    pid = start_app()
    if not pid:
        return
    res = core.run_trial(pid, wait=28, plan=_plan_key(sku, off), list_only=False)
    print()
    lc = res.get("launched") or {}
    if lc.get("code") != 0:
        warn(f"Checkout gagal terbuka: {lc or res.get('errors')}")
        note("Kemungkinan kuota promo akun ini sudah terpakai; coba paket atau akun lain")
        LAST = f"{label} → Checkout gagal"
        return

    time.sleep(5)
    for _ in range(4):
        time.sleep(2)
        if parse_sheet().get("first_price"):
            break
    q = show_sheet_summary()
    print()
    print("  " + DIM("── Teks Mentah Checkout ──"))
    print("  " + (q.get("raw") or "")[:500])
    print()
    note("Script tidak menekan tombol langganan. Konfirmasi manual setelah harga sesuai.")
    LAST = f"Langganan baru {label} → {q.get('first_price', '?')}"


def _apply_one(sku, off, label):
    """Buka checkout untuk SKU+offer tertentu (mode 5), baca nominal tanpa klik beli"""
    global LAST
    info = core.read_token_any()
    if not info:
        return _apply_new_sub(sku, off, label)
    before = info.get("orderId")
    due = get_due(navigate=True)

    print()
    print("  " + DIM("── Status Saat Ini ──"))
    note(f"Langganan   : {info.get('productId')}")
    note(f"Nomor order : {info.get('orderId')}")
    note(f"Jatuh tempo : {due or 'belum terbaca'}")
    print()
    print("  " + DIM("── Paket Tujuan ──"))
    note(f"Paket       : {label}")
    note(f"Produk      : {sku}")
    note(f"Offer       : {off or '(default)'}")
    note(f"Mode        : mode 5 CHARGE_FULL_PRICE")
    print()
    if not confirm("Jalankan paket ini?"):
        note("Dibatalkan")
        return

    pid = start_app()
    if not pid:
        return
    res = core.run_upgrade(pid, sku, info["token"], mode=5, offer_id=off)
    print()
    if not (res.get("launched") and res["launched"].get("code") == 0):
        warn(f"Checkout gagal terbuka: {res.get('launched') or res.get('errors')}")
        note("Paket ini mungkin tidak cocok dengan status akun saat ini; coba paket lain")
        LAST = f"{label} → Checkout gagal"
        return

    for _ in range(4):
        time.sleep(2)
        if parse_sheet().get("first_price"):
            break
    q = show_sheet_summary()
    print()
    print("  " + DIM("── Teks Mentah Checkout ──"))
    print("  " + (q.get("raw") or "")[:600])
    print()

    after = core.read_token_any()
    if after and after.get("orderId") != before:
        ok(f"Aktif → {after.get('productId')}")
        d = get_due(navigate=True)
        if d:
            note(f"Jatuh tempo baru: {d}")
        LAST = f"{label} → Jatuh tempo {d or '?'}"
    else:
        note("Nomor order belum berubah — layar checkout sudah terbuka, menunggu konfirmasi Anda")
        LAST = f"{label} → Tagihan awal {q.get('first_price', '?')}"


def _offer_menu(name, plan_word, extras=()):
    """Menu daftar paket Pro / Ultra: pilih nomor, filter teks, a = ubah tampilan"""
    if not need_ready():
        return
    items = _plan_items(plan_word)
    n_free = sum(1 for _, l in items if _offer_kind(l) == 0)
    n_disc = sum(1 for _, l in items if _offer_kind(l) == 1)
    show_all = False
    kw = ""

    while True:
        pool = items if show_all else [kv for kv in items if _offer_kind(kv[1]) < 2]
        if kw:
            pool = [kv for kv in pool
                    if kw in kv[0].lower() or kw in kv[1].lower()
                    or kw in _sku_of(kv[0]).lower()]
        print()
        print("  " + DIM(f"── Paket {name} tersedia ──  Gratis {n_free} paket · Diskon {n_disc} paket"
                         f" · Total {len(items)} SKU"))
        if extras:
            for i, (lb, _fn) in enumerate(extras, 1):
                print(f"  {DIM('[' + str(i) + ']')} {BOLD(lb)}")
            print("  " + DIM("  ↑ Alur gabungan, bukan untuk satu SKU saja"))
            print()

        base = len(extras)
        for i, (k, l) in enumerate(pool, base + 1):
            spec = core.PLAN_SPEC.get(k) or ("", "", True, "")
            right = spec[0] or k
            if spec[1]:
                right += f" · {spec[1]}"
            mark = GREEN("●") if spec[0] in _VERIFIED else " "
            tag = _KIND_NAME.get(_offer_kind(l), "")
            if _offer_kind(l) == 0:
                stackable = "Bisa stack" if spec[0] == "g1.2tb.ai.subs_variant" else "Mandiri"
                tag = f"{tag}·{stackable}"
            print(f"  {mark} {DIM(f'[{i}]')} {pad(_clip(_strip_group(l), 46), 46)} "
                  f"{DIM(tag)}  {DIM(right)}")

        print()
        hint = "Semua paket" if show_all else "Hanya gratis/diskon"
        print("  " + DIM(f"Tampilan: {hint} · Total {len(pool)} item · a ubah tampilan · ketik kata kunci filter (mis. ip_75 / eft / pelajar)"))
        sel = ask(f"\nPilih paket {name}", "0").strip()

        if sel in ("", "0", "q"):
            return
        if sel.lower() == "a":
            show_all = not show_all
            kw = ""
            continue
        if not sel.isdigit():
            kw = sel.lower()
            continue

        idx = int(sel)
        if 1 <= idx <= len(extras):
            extras[idx - 1][1]()
            return
        j = idx - base - 1
        if not (0 <= j < len(pool)):
            warn("Nomor di luar jangkauan")
            continue
        k = pool[j][0]
        spec = core.PLAN_SPEC.get(k) or ("", "", True, "")
        label = dict(_RAW_PLANS).get(k, k)
        _apply_one(spec[0], spec[1], _strip_group(label))
        return


def act_pro_menu():
    title("Pilihan Paket Pro (Semua Tingkat)")
    guide(
        "Menampilkan semua paket Pro yang tersedia untuk akun ini: gratis N bulan, diskon awal, dan harga normal.\n"
        "Tanda ● berarti SKU sudah terverifikasi tersedia dan ditempatkan di bagian atas.",
        "Tidak perlu menghafal nama offer; cukup pilih nomor lalu script akan membuka layar checkout untuk melihat nominalnya.\n"
        "Pilihan pertama adalah alur stack beruntun untuk menggabungkan beberapa paket gratis.",
        "Setiap pilihan akan membuka halaman checkout Google Play.\n"
        "Script tidak menekan tombol langganan; konfirmasi manual setelah nominal sesuai.")
    _offer_menu("Pro", "PRO",
                extras=[("Stack paket gratis beruntun (alur gabungan)", act_stack_pro)])


def act_ultra_menu():
    title("Pilihan Paket Ultra (Semua Tingkat)")
    guide(
        "Menampilkan semua paket Ultra 20TB / 30TB yang tersedia: uji coba gratis, diskon awal, dan upgrade prorata.\n"
        "Tanda ● berarti SKU sudah terverifikasi tersedia.",
        "Dua pilihan pertama adalah upgrade prorata (mode 5): membayar 1 bulan dan mengonversi sisa masa aktif paket lama.\n"
        "Pilihan SKU di bawahnya untuk membuka checkout pada paket tertentu.",
        "Upgrade prorata mengenakan biaya sesuai tarif (20TB US$99.99 / 30TB US$199.99).\n"
        "Pilihan SKU hanya membuka checkout; script tidak menekan tombol langganan.")
    _offer_menu("Ultra", "ULTRA",
                extras=[("Upgrade prorata 20TB (mode 5 · estimasi ~191 hari)", act_upgrade_5x),
                        ("Upgrade prorata 30TB (mode 5 · estimasi ~108 hari)", act_upgrade_20x)])


def _run_megacart(safe=False, skus=None):
    """Jalankan alur keranjang gabungan (memakai megacart.py)"""
    import megacart as mc
    explicit = skus or []
    picked = mc.pick_skus(safe, explicit)
    if not picked:
        err("Tidak ada SKU yang tersedia")
        return
    title(f"Gabungkan {len(picked)} Paket Gratis")
    for s in picked:
        note(f"  {s:28s} {mc.CATALOG[s][1]}")
    if not need_ready():
        return
    pid = start_app()
    if not pid:
        return
    ok(f"app pid = {pid}")

    import frida as _fr
    _o = _fr.get_usb_device

    def _p(timeout=10, **kw):
        try:
            return _fr.get_device(core.SERIAL, timeout=timeout)
        except Exception:
            return _o(timeout=timeout, **kw)

    _fr.get_usb_device = _p
    want = {s: mc.CATALOG[s][0] for s in picked}
    js = mc.JS.replace("__PRODUCTS__", json.dumps(picked)).replace("__WANT__", json.dumps(want))
    dev = _fr.get_device(core.SERIAL, timeout=10)
    sess = dev.attach(pid)
    added = [0]

    def on_msg(m, _d):
        p = m.get("payload") or {}
        ev = p.get("ev", "?")
        if ev == "add":
            added[0] += 1
            ok(f"  + {p.get('product'):26s} offer={p.get('offer')}")
        elif ev == "skip":
            warn(f"  - {p.get('product'):26s} dilewati: {p.get('why')}")
        elif ev == "cart":
            note(f"Isi keranjang: {p.get('n')} item")
        elif ev == "launched":
            ok(f"Checkout terbuka code={p.get('code')}")
        elif ev == "empty":
            warn("Keranjang kosong")
        elif "err" in ev:
            err(f"{ev}: {p.get('m')}")

    sc = sess.create_script(js)
    sc.on("message", on_msg)
    sc.load()
    time.sleep(22)
    try:
        sess.detach()
    except Exception:
        pass
    time.sleep(2)
    dump_screen()
    note(f"Total {added[0]} item dimasukkan. Script tidak menekan tombol langganan; cek nominal secara manual.")


def act_cart_all():
    guide(
        "Memasukkan semua paket gratis yang tersedia ke satu keranjang Google Play.\n"
        "Setiap SKU memakai offer token masing-masing dan digabung dalam satu checkout.",
        "Lebih cepat dibanding stack satu per satu untuk melihat total paket gratis yang tersedia di akun ini.",
        "Beberapa SKU dari lini produk yang sama dapat tampil dengan nama sama dan bentrok saat pembayaran.\n"
        "Untuk menghindari konflik, gunakan Mode Aman di bawah.")
    _run_megacart(safe=False)


def act_cart_safe():
    guide(
        "Memilih satu paket gratis terpanjang per lini produk agar tidak saling bentrok di keranjang.\n"
        "helium 12 bln + AI Plus 2TB 3 bln + AI Pro 5TB 12 bln + Storage 2TB 1 thn + 30GB 1 bln.",
        "Kelima SKU berasal dari lini produk berbeda sehingga dapat ditampilkan bersamaan tanpa konflik.",
        "Hanya membuka checkout; script tidak menekan tombol langganan.")
    _run_megacart(safe=True)


def act_cart_pro_pair():
    guide(
        "Menggabungkan dua paket gratis AI Pro 5TB: 12 bulan + 4 bulan.\n"
        "Digunakan untuk menguji apakah dua paket gratis pada produk yang sama bisa disambung.",
        "Jika checkout menampilkan durasi bersambung berarti mendukung antrean;\n"
        "jika tampil paralel atau gagal, maka hanya bisa dijalankan satu per satu.",
        "Hanya membuka checkout; script tidak menekan tombol langganan.")
    _run_megacart(safe=False, skus=["g1.2tb.ai.subs_variant", "g1.2tb.ai.4months_eft"])


# ─────────── Plan A: 30GB + Add-on → Ultra ───────────
def _pa():
    import importlib
    import plan_a
    importlib.reload(plan_a)
    plan_a.find_adb()
    plan_a.pick_device(core.SERIAL or "")
    return plan_a


def act_pa_check():
    title("Alur Plan A Ultra · Pemeriksaan Awal")
    guide(
        "Periksa 3 syarat sebelum menjalankan alur Plan A:\n"
        "  G1  Katalog memiliki g1.30gb (wilayah penagihan sesuai)\n"
        "  G2  Akun belum punya langganan aktif\n"
        "  G3  Negara metode pembayaran cocok",
        "Mencegah kegagalan di tahap berikutnya akibat konflik langganan lama\n"
        "atau status autoRenewing=0 yang tidak bisa diubah paketnya.",
        "Hanya baca (read-only), tidak mengubah status maupun melakukan pembelian.")
    _pa().gate_check()


def act_pa_initial():
    title("Alur Plan A Ultra · Tahap 1")
    guide(
        "Berlangganan g1.30gb + g1.workspace_addon sebagai langganan multi-item awal.\n"
        "Penggantian level item memerlukan struktur multi-item agar didukung Play Billing.",
        "Biaya awal paket dasar + Gmail Add-on sebagai prasyarat tahap kedua.",
        "Script hanya membuka checkout; konfirmasi langganan dilakukan manual.\n"
        "Setelah selesai, tekan Enter untuk verifikasi [g1.30gb, g1.workspace_addon].")
    _pa().run_stage("initial")


def act_pa_add_ultra():
    title("Alur Plan A Ultra · Tahap 2")
    guide(
        "Mempertahankan 30GB dan mengganti Gmail Add-on ke g1.ai.pro (WITHOUT_PRORATION).\n"
        "Play akan menampilkan 30 GB + Google AI Ultra (30 TB) dengan tanggal mulai di siklus berikutnya.",
        "WITHOUT_PRORATION menerapkan perubahan paket dengan penagihan pada siklus berikutnya.\n"
        "Jika layar menampilkan tagihan langsung hari ini, periksa ulang sebelum menyetujui.",
        "Script hanya membuka checkout.\n"
        "Pastikan ringkasan menampilkan penghapusan Gmail Professional Add On.")
    _pa().run_stage("add-ultra")


def act_pa_strip():
    title("Alur Plan A Ultra · Tahap 3")
    guide(
        "Mengirim g1.ai.pro dengan KEEP_EXISTING sehingga 30GB dilepas dari daftar item.\n"
        "Tidak menyertakan offerToken maupun replacementMode tingkat purchase.",
        "Item dasar perlu dilepas agar tingkatan keanggotaan Google One beralih ke Google AI Ultra.",
        "Play kadang menjadwalkan pelepasan di akhir siklus berjalan.\n"
        "Verifikasi memeriksa bahwa item renew=1 hanya tersisa g1.ai.pro.")
    _pa().run_stage("strip-base")


def act_pa_verify():
    title("Alur Plan A Ultra · Verifikasi 3 Titik")
    guide(
        "Memeriksa 3 indikator untuk memastikan paket aktif sepenuhnya:\n"
        "  ① Beranda Google One menampilkan paket Google AI Ultra\n"
        "  ② Pada library.db item renew=1 hanya g1.ai.pro\n"
        "  ③ Halaman langganan Play menampilkan tagihan berikutnya khusus Ultra",
        "Tampilan di halaman langganan Play saja belum cukup; indikator ① adalah acuan utama.",
        "Hanya baca (read-only).")
    _pa().verify()


# ─────────── 主菜单（只留高频，低频折叠进子菜单）───────────
GROUPS = [
    ("Umum", [("1", "Siapkan lingkungan", act_check),
              ("2", "Cek offer akun ini", act_offers),
              ("3", "Buka checkout (tanpa beli)", act_sheet),
              ("4", "Order langsung (2x y)", act_buy)]),

    ("Google One", [("5", "Stack gratis Pro (30 bln)", act_stack_pro),
                    ("6", "Pilihan paket Pro", act_pro_menu),
                    ("7", "Upgrade Ultra (Mode 5)", act_ultra_menu),
                    ("8", "Race: potong cepat Ultra", act_race)]),

    ("Bundel $0", [("16", "Bundel semua gratis", act_cart_all),
                   ("17", "Bundel aman (no konflik)", act_cart_safe),
                   ("18", "Uji stack 2 paket Pro", act_cart_pro_pair)]),

    ("Jalur Ultra", [("19", "Cek 3 prasyarat Plan A", act_pa_check),
                     ("20", "1) Order 30GB + Gmail", act_pa_initial),
                     ("21", "2) Ganti ke Ultra", act_pa_add_ultra),
                     ("22", "3) Lepas 30GB", act_pa_strip),
                     ("23", "Verifikasi 3 titik", act_pa_verify)]),

    ("ChatGPT", [("9", "Tabel expired & proration", act_gpt_expiry),
                 ("10", "Baca checkout aktif", act_gpt_read),
                 ("11", "Mode injeksi", act_gpt_inject),
                 ("12", "Order (batas harga)", act_gpt_buy)]),

    ("Lainnya", [("13", "Alat diagnosa ▸", None),
                 ("14", "Kontrol manual ▸", None),
                 ("15", "Utilitas lain ▸", None)]),
]

# Submenu (penomoran mulai dari 1 lagi, 0 untuk kembali)
SUBGROUPS = {
    "13": ("Alat Diagnosa", [
        ("1", "Status perangkat", show_status),
        ("2", "Cek kelayakan promo", act_eligibility),
        ("3", "Baca token langganan", act_read_token),
        ("4", "Diagnosa token", act_token_diag),
        ("5", "Scan sisa paket gratis", act_race_scan),
        ("6", "Scan penuh semua SKU", act_sweep),
        ("7", "Dry-run race", act_race_dry),
    ]),
    "14": ("Kontrol Manual", [
        ("1", "Tap berdasarkan teks", act_tap_text),
        ("2", "Tap berdasarkan koordinat", act_tap_xy),
        ("3", "Ketik teks", act_type),
        ("4", "Lihat isi layar sekarang", lambda: (need_device() and dump_screen(with_index=True))),
        ("5", "Tombol Back / Home", act_key),
        ("6", "Buka halaman Langganan", act_subscription),
    ]),
    "15": ("Utilitas Lain", [
        ("1", "Redeem link promo", act_redeem),
        ("2", "Ambil Jio 18 bulan", act_jio),
        ("3", "Tutup paksa Google One", act_close_app),
        ("4", "Pasang ulang frida", act_install),
        ("5", "Bersihkan file perangkat", act_clean),
        ("6", "Bersihkan sisa akun lain", act_clean_play_data),
    ]),
}

# Submenu aktif saat ini (None = Menu Utama)
CUR_SUB = None

HOTKEYS = {
    "c": "1", "o": "2", "s": "3", "b": "4",
    "k": "5", "p": "6", "u": "7", "f": "8",
    "g": "9", "j": "10", "n": "11", "m": "12",
    "d": "13", "t": "14", "w": "15",
    "a": "16", "z": "17", "x": "18",
    "v": "19", "r": "20", "e": "21", "y": "22",
    "q": "0",
}

PER_ROW = {"Umum": 2, "Google One": 2, "Bundel $0": 2, "Jalur Ultra": 2, "ChatGPT": 2, "Lainnya": 2}


def _cell(key, label):
    return f"{DIM('[' + key.rjust(2) + ']')} {label}"


def status_box():
    def mark(v):
        return GREEN("ok") if v else RED("no")

    acct = READY["accounts"][0] if READY["accounts"] else YELLOW("belum terbaca")
    line1 = (f"Device {BOLD(READY['device'] or 'belum konek')}   "
             f"root {mark(READY['root'])}   "
             f"frida {mark(READY['frida_srv'])}   "
             f"modul {mark(READY['module'])}")
    line2 = f"Akun {acct}   One {READY['go_ver'] or '—'}"
    w = 68
    print()
    print(DIM("╭" + "─" * (w - 2) + "╮"))
    print(DIM("│ ") + pad(line1, w - 4) + DIM(" │"))
    print(DIM("│ ") + pad(line2, w - 4) + DIM(" │"))
    print(DIM("╰" + "─" * (w - 2) + "╯"))


def draw_menu():
    status_box()
    print()

    GW = 13
    COLW = 32

    if CUR_SUB is None:
        groups = GROUPS
        per_map = PER_ROW
    else:
        name, items = SUBGROUPS[CUR_SUB]
        groups = [(name, items)]
        per_map = {name: 2}

    for gname, items in groups:
        per = per_map.get(gname, 2)
        rows = [items[i:i + per] for i in range(0, len(items), per)]
        for r, row in enumerate(rows):
            head = CYAN(pad(gname, GW)) if r == 0 else " " * GW
            cells = "".join(pad(_cell(k, lb), COLW) for k, lb, _ in row)
            print("  " + head + cells.rstrip())
        print()

    print("  " + DIM("─" * 64))
    if CUR_SUB is None:
        print("  " + DIM("Pintasan: c cek  o offer  s checkout  b beli  k stack  p Pro  u Ultra"))
        print("  " + DIM("          f race  a bundel-all  z bundel-aman  v/r/e/y Plan-A  q keluar"))
    else:
        print("  " + DIM("          0 kembali ke menu utama    q keluar"))
    print("  " + DIM(f"Terakhir: {LAST}"))


def dispatch(key):
    """Cari menu berdasarkan nomor. 13/14/15 membuka submenu, 0 kembali."""
    global CUR_SUB

    if CUR_SUB is None:
        if key in SUBGROUPS:
            CUR_SUB = key
            return None
        pool = [(k, fn) for _, items in GROUPS for k, _, fn in items]
    else:
        if key == "0":
            CUR_SUB = None
            return None
        pool = [(k, fn) for k, _, fn in SUBGROUPS[CUR_SUB][1]]

    for k, fn in pool:
        if k == key and fn is not None:
            def wrapped(f=fn):
                try:
                    return f()
                except getattr(core, "EnvError", RuntimeError) as e:
                    print()
                    err(str(e))
                    note("Perbaiki lalu jalankan ulang [1] Siapkan lingkungan")
                    pause()
                    return None
            return wrapped
    return None


def main():
    print()
    print(BOLD(CYAN("  Google One Toolkit v11 · Menu Interaktif")))
    print(DIM("  Semua aksi dipicu manual oleh Anda; script tidak membeli otomatis."))
    try:
        refresh_status()
    except SystemExit:
        warn("adb tidak ditemukan, menu [1] akan mencoba lagi")

    while True:
        draw_menu()
        c = ask("\n  > ")
        if _EOF:
            print(DIM("  Input berakhir, keluar"))
            return
        if not c:
            continue
        c = c.lower()
        if c in ("q", "exit", "quit"):
            print("  bye")
            return
        if c == "0" and CUR_SUB is None:
            print("  bye")
            return

        key = HOTKEYS.get(c, c)
        prev_sub = CUR_SUB
        fn = dispatch(key)
        if fn is None:
            if CUR_SUB != prev_sub:
                continue
            err("Pilihan tidak ditemukan")
            continue
        try:
            fn()
        except KeyboardInterrupt:
            print("\n  Dibatalkan")
        except Exception as e:
            err(f"{type(e).__name__}: {e}")
        if key in ("1", "5"):
            try:
                refresh_status(quiet=True)
            except Exception:
                pass


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nbye")
