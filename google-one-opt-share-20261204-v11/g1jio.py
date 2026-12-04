# -*- coding: utf-8 -*-
"""g1jio.py — Mengambil tautan aktivasi Google One 18 bulan melalui nomor Jio India

Catatan: Paket 18 bulan bukan merupakan SKU Play, melainkan promo operator Jio (offer code Z0241).
Alurnya:
    Nomor Jio -> verifikasi OTP -> backend Jio mengeluarkan tautan aktivasi
      -> https://serviceactivation.google.com/subscription/new/XXXX
      -> dibuka pada akun Google -> promo 18 bulan aktif

Penggunaan:
    # 1. Kirim OTP
    py g1jio.py --number 91XXXXXXXXXX --send

    # 2. Verifikasi OTP dan ambil tautan
    py g1jio.py --number 91XXXXXXXXXX --otp 123456

    # 3. Ambil tautan dan langsung buka di emulator
    py g1jio.py --number 91XXXXXXXXXX --otp 123456 --redeem

Format nomor: 10 digit nomor India, boleh diawali 91 (otomatis ditambahkan jika belum ada).
"""
import argparse, json, re, sys, time

JIO = "https://www.jio.com"
SEND_OTP = JIO + "/api/jio-login-service/login/sendOtp"
VERIFY_OTP = JIO + "/api/jio-login-service/login/validateOtp"
NAVIGATE = JIO + "/api/jio-ott-service/ott/subscription/navigate/Z0241"
ACTIVATE = JIO + "/api/jio-ott-service/ott/subscription/activate/Z0241?source=JIO"
GOOGLE_AI = JIO + "/api/jio-ott-service/ott/subscription/google-ai"
SUBMIT = JIO + "/api/jio-ott-service/ott/submission/submit"
GOOGLE_PAGE = JIO + "/selfcare/googleai/?header=no&type=Z0241&source=JIO"

# Pola tautan aktivasi
ACT_PAT = re.compile(
    r"serviceactivation[.]google[.]com/subscription/new/[A-Za-z0-9_\-%.]+", re.I)

HDRS = {
    "User-Agent": ("Mozilla/5.0 (Linux; Android 15; Pixel 9a) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-IN,en;q=0.9",
    "Origin": JIO,
    "Referer": GOOGLE_PAGE,
}


def norm_number(n: str) -> str:
    d = re.sub(r"\D", "", n or "")
    if len(d) == 10:
        d = "91" + d
    if not d.startswith("91") or len(d) != 12:
        print(f"!! Format nomor tidak valid: {n} (harus 10 digit nomor India, boleh dengan awalan 91)")
        sys.exit(1)
    return d


def jload(r):
    try:
        return r.json()
    except Exception:
        try:
            return {"_text": r.text[:400]}
        except Exception:
            return {}


def is_err(r):
    if r.status_code >= 400:
        return True
    d = jload(r)
    if isinstance(d, dict):
        msg = json.dumps(d, ensure_ascii=False).lower()
        if any(k in msg for k in ("error", "invalid", "fail", "not found")):
            return True
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--number", required=True, help="Nomor Jio India")
    ap.add_argument("--send", action="store_true", help="Hanya kirim OTP")
    ap.add_argument("--otp", help="Kode OTP yang diterima")
    ap.add_argument("--redeem", action="store_true", help="Langsung buka tautan di emulator setelah didapat")
    ap.add_argument("--save", default="jio_link.txt")
    a = ap.parse_args()

    try:
        import requests
    except ImportError:
        print("!! Pustaka requests belum terpasang: pip install requests"); sys.exit(1)

    num = norm_number(a.number)
    s = requests.Session()
    s.headers.update(HDRS)

    # ---- 1. Kirim OTP ----
    print(f"\nNomor: {num}")
    print("[1/4] Mengirim OTP ...")
    r = s.post(SEND_OTP, json={"mobileNumber": num, "loginFlowType": "MOBILE",
                               "alternateNumber": ""}, timeout=25)
    print(f"      HTTP {r.status_code}  {r.text[:200]}")
    if is_err(r):
        print("      Gagal mengirim OTP (bukan nomor Jio atau sedang dibatasi)")
        return
    if a.send and not a.otp:
        print("\nOTP telah dikirim. Setelah menerima kode, jalankan:")
        print(f'  py g1jio.py --number {a.number} --otp <kode_6_digit>')
        return
    if not a.otp:
        print("\n--otp belum diisi, berhenti di tahap ini"); return

    # ---- 2. Verifikasi OTP ----
    print("[2/4] Memverifikasi OTP ...")
    r = s.post(VERIFY_OTP, json={"mobileNumber": num, "otp": a.otp}, timeout=25)
    print(f"      HTTP {r.status_code}  {r.text[:200]}")
    if is_err(r):
        print("      OTP salah atau sudah kedaluwarsa"); return

    # ---- 3. Proses API langganan Jio ----
    print("[3/4] Memanggil API langganan Jio OTT ...")
    for name, url in (("navigate", NAVIGATE), ("activate", ACTIVATE)):
        try:
            rr = s.get(url, timeout=25)
            print(f"      {name:9s} HTTP {rr.status_code}  {rr.text[:160]}")
        except Exception as e:
            print(f"      {name:9s} galat {e}")

    link = None
    try:
        g = s.get(GOOGLE_AI, timeout=25)
        print(f"      google-ai HTTP {g.status_code}  {g.text[:300]}")
        d = jload(g)
        raw = json.dumps(d, ensure_ascii=False) if isinstance(d, (dict, list)) else str(d)
        m = ACT_PAT.search(raw)
        if m:
            link = "https://" + m.group(0)
        elif isinstance(d, dict) and d.get("redirectionURL"):
            m2 = ACT_PAT.search(str(d["redirectionURL"]))
            if m2:
                link = "https://" + m2.group(0)
    except Exception as e:
        print(f"      google-ai galat {e}")

    if link:
        # Tahap akhir: kirim konfirmasi
        try:
            sub = s.get(SUBMIT, timeout=25)
            print(f"      submit    HTTP {sub.status_code}")
        except Exception:
            pass
        print(f"\n[4/4] ✅ Tautan aktivasi berhasil diperoleh:\n  {link}")
        with open(a.save, "w", encoding="utf-8") as f:
            f.write(link + "\n")
        print(f"  Disimpan ke {a.save}")
        if a.redeem:
            redeem(link)
    else:
        print("\n[4/4] ❌ Tautan aktivasi tidak ditemukan.")
        print("  Penyebab umum: nomor ini sudah pernah mengklaim (1 nomor Jio hanya 1 kali),")
        print("  nomor bukan jaringan Jio, atau promo sudah berakhir.")


def redeem(link):
    """Membuka tautan di emulator dan membaca hasilnya"""
    import ultra0_opt as U
    print("\nMembuka tautan aktivasi di emulator ...")
    U.ensure_adb(); U.ensure_device()
    U.sh("shell", "am force-stop com.android.chrome")
    U.sh("shell", "am start -n com.android.chrome/com.google.android.apps.chrome.Main "
                  f"-a android.intent.action.VIEW -d '{link}'")
    seen = set()
    for i in range(20):
        time.sleep(3)
        t = " | ".join(n["text"].strip() for n in U.nodes(U.ui_xml()) if n["text"].strip())
        if not t or t[:100] in seen:
            continue
        seen.add(t[:100])
        print(f"  +{(i+1)*3}s {t[:260]}")
        if any(k in t for k in ("已激活", "激活成功", "已领取", "成功", "恭喜")):
            print("  ✅ Aktivasi berhasil")
            return
        if any(k in t for k in ("已使用", "已领取过", "无效", "过期", "不符合")):
            print("  ❌ Nomor atau akun ini tidak dapat mengklaim promo")
            return
    print("  Halaman tidak menampilkan hasil pasti, silakan cek durasi uji coba di layar pembayaran Play")


if __name__ == "__main__":
    main()
