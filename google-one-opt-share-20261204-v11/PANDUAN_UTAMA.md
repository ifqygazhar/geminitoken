# Panduan Utama — Google One Opt Toolkit (v11)

Toolkit serba guna untuk perangkat/emulator Android root untuk mengecek promo, menumpuk (stack) uji coba gratis Google One, eksperimen *megacart*, konversi/upgrade Pro → Ultra, hingga alur Plan A (Multi-line Billing 9.1.0) dan ChatGPT proration.

> **Keamanan:** Semua script di toolkit ini hanya melakukan **cek / buka checkout Play Store / baca layar**. Tombol **Subscribe / Langganan** selalu membutuhkan konfirmasi manual Anda — tidak ada auto-beli tanpa persetujuan.

---

## 1. Apakah Ini Gratis ($0) atau Berbayar (Paid)?

Toolkit ini berisi **keduanya** (tergantung menu yang dipilih):

### A. Jalur Gratis ($0 / Free Trial)
- **Menu `[5]` — Stack Gratis Pro 5TB (`g1stack2.py`):** Menumpuk 4 offer gratis `g1.2tb.ai.subs_variant` (`12months-eft` + `6months-eft` + `6months-eft-2` + `6months-eft-ss-2026`), bisa mencapai 24–30 bulan gratis jika akun masih memenuhi syarat.
- **Menu `[16]` / `[17]` / `[18]` — Bundel Gratis (`megacart.py`):** Memasukkan beberapa SKU promo gratis sekaligus dalam satu checkout (`Rp 0` / `$0`), seperti `g1.play.helium`, `g1.play.2tb.ai`, `g1.2tb.ai.subs_variant`, `g1.2tb.1year_eft`, `g1.30gb.1month_eft` (`[17]` mode aman hanya 1 SKU per lini produk).
- **Menu `[15]` → `[1]` / `[2]` — Redeem Link & Jio (`g1redeem.py` / `g1jio.py`):** Klaim tautan promo partner (`one.google.com/offer/...` atau promo operator India Jio 18 bulan).

### B. Jalur Berbayar (Paid — Diskon / Konversi / Multi-line)
- **Tidak ada Google AI Ultra 20TB / 30TB `$0` gratis di Android Play Billing** *(lihat detail pembuktian pada [HASIL_RISET_SKU_20261204.md](./HASIL_RISET_SKU_20261204.md))*.
- **Menu `[7]` — Upgrade Pro → Ultra (Mode 5 `CHARGE_FULL_PRICE`):** **Berbayar 1 bulan harga normal** Ultra 20TB (`g1.20tb.v2` / `g1.play.20tb`) atau 30TB (`g1.ai.pro`), lalu sisa durasi Pro gratis (24–27 bulan) dikonversi Google Play menjadi total sekitar **~160–191 hari Ultra 20TB** atau **~108 hari Ultra 30TB**.
- **Menu `[19]`–`[23]` — Jalur Ultra Multi-line (`plan_a.py`):** Sama seperti `google-one-multiline` (Langkah 1 **berbayar** `g1.30gb + g1.workspace_addon`, Langkah 2 ganti add-on ke `g1.ai.pro`, Langkah 3 lepas `g1.30gb`).
- **Menu `[8]` — Race / Potong Cepat ke Ultra (`g1_race.py` / `g1_18m_ultra.py`):** Eksperimen membuat trial lalu langsung menimpa ke Ultra (`mode 2/5/6`) sebelum dibatalkan Google.
- **Menu `[9]`–`[12]` — ChatGPT Proration (`gpt_promax.py`):** **Berbayar** (upgrade proration `CHARGE_PRORATED_PRICE` menjelang akhir masa aktif langganan ChatGPT).
- **Offer diskon `introprice` (`ip_*`):** Diskon berbayar 3 bulan pertama (mis. 75%–90% off pada Plus 2TB / Helium / Ultra jika tersedia di region akun).

---

## 2. Urutan Pakai Pertama Kali (Di Linux / Waydroid / Android Root)

1. Pastikan perangkat/Waydroid sudah terhubung ke ADB (`adb devices`), sudah **ROOT**, dan terpasang **Play Store + Google One**.
2. Jalankan launcher dari folder utama project:
   ```bash
   ./10_G1_Opt_Toolkit_Menu.sh
   # atau dari dalam folder ini:
   ./jalankan_menu.sh
   ```
3. Di dalam menu interaktif:
   - Pilih **`[1]` Siapkan Lingkungan** → pastikan `device`, `root`, `frida`, dan `modul` semuanya `ok`.
   - Pilih **`[2]` Cek Offer Akun** → mode baca saja (nol risiko) untuk melihat promo apa saja yang muncul di akun saat ini.
   - Jika ingin melihat nominal tanpa membeli, pilih **`[3]` Buka Checkout (Tanpa Beli)**.

---

## 3. Daftar Menu Utama (`g1menu.py`)

| Kelompok | No | Fitur | Keterangan |
|---|---|---|---|
| **Umum** | `[1]` | Siapkan Lingkungan | Cek & siapkan ADB, root, `frida-server`, modul pembayaran |
| | `[2]` | Cek Offer Akun | Baca semua offer yang tersedia di akun (aman, tanpa checkout) |
| | `[3]` | Buka Checkout (Tanpa Beli) | Buka halaman bayar Play hanya untuk baca harga/promo |
| | `[4]` | Order Langsung | Buat langganan nyata (butuh konfirmasi 2x) |
| **Google One** | `[5]` | Stack Gratis Pro (30 bln) | Tumpuk 4 offer gratis Pro 5TB (`$0`) |
| | `[6]` | Paket Pro | Sub-pilihan paket Pro |
| | `[7]` | Paket Ultra (Upgrade) | Konversi/upgrade Pro → Ultra 20TB / 30TB (Mode 5, berbayar) |
| | `[8]` | Race: Pindah Cepat Ultra | Eksperimen potong cepat dari trial ke Ultra |
| **Bundel Gratis** | `[16]` | Bundel Semua Gratis | Gabung semua SKU gratis dalam 1 keranjang (`megacart.py`) |
| | `[17]` | Bundel Aman (No Konflik) | 1 SKU gratis terpanjang per lini produk (`megacart.py --safe`) |
| | `[18]` | Uji Stack 2 Paket Pro | Uji gabung 2 SKU Pro gratis |
| **Jalur Ultra** | `[19]`–`[23]` | Plan A Multi-line | Cek (`19`), ① 30GB+Gmail (`20`), ② Ganti Ultra (`21`), ③ Lepas 30GB (`22`), Verifikasi (`23`) |
| **ChatGPT** | `[9]`–`[12]` | ChatGPT Proration | Cek jatuh tempo (`9`), baca checkout (`10`), inject (`11`), order berbatas harga (`12`) |
| **Lainnya** | `[13]` | Alat Diagnosa ▸ | Status perangkat, cek kelayakan, baca token, scan SKU penuh (`g1sweep.py`) |
| | `[14]` | Kontrol Manual ▸ | Tap teks/koordinat, ketik teks, dump layar, buka halaman Langganan |
| | `[15]` | Utilitas Lain ▸ | Redeem link, Jio 18 bln, force-stop app, pasang ulang Frida, bersihkan file/cache |

---

## 4. Daftar Script Pendukung

| File | Fungsi |
|---|---|
| `g1menu.py` | Menu interaktif utama |
| `ultra0_opt.py` | Library inti ADB, Frida, katalog `PLAN_SPEC` (200+ SKU) |
| `g1sweep.py` / `g1scan_new.py` / `g1newdiff.py` | Scanner baca-saja untuk mengecek SKU yang aktif di Play Store |
| `g1ultra_hunt.py` / `g1ipmatrix.py` / `g1bfmatrix.py` / `g1aipro_matrix.py` | Scanner matriks diskon `ip_*` (baca-saja, tidak mengurangi kuota) |
| `g1stack.py` / `g1stack2.py` | Penumpuk offer gratis Pro 5TB |
| `megacart.py` | Keranjang banyak SKU gratis sekaligus |
| `plan_a.py` | Alur 3 tahap Multi-line Billing 9.1.0 (`modules/module_910.apk`) |
| `g1probe_upgrade.py` / `g1v2proration.py` | Penguji mode upgrade & estimasi hari konversi (proration) |
| `g1_18m_ultra.py` / `g1_race.py` | Eksperimen perpindahan cepat trial → Ultra |
| `g1region.py` | Cek / amati region penagihan Play Store |
| `g1redeem.py` / `g1jio.py` | Redeem tautan promo partner & Jio 18 bulan |
| `gpt_promax.py` | Eksperimen proration ChatGPT Pro / Pro Max |
| `token_buy.py` | Uji injeksi token langsung (token di file ini sudah disensor `<TOKEN-REDACTED>`) |
| `g1fake.js` / `g1mismatch.js` | Script riset historis (bukti bahwa manipulasi klien/cross-SKU ditolak server Play) |

---

## 5. Catatan Penting & Aturan Lapangan

1. **Scanner bersifat baca-saja** (aman dijalankan berulang), **tetapi membuka checkout (`launchBillingFlow`)** untuk promo tertentu bisa menghabiskan kuota tampilan offer tersebut.
2. Setiap offer gratis umumnya hanya berlaku **1x per akun**; jika sudah terpakai Play hanya mengembalikan harga normal.
3. Langganan yang sudah dibatalkan tetapi **belum kedaluwarsa** tokennya masih bisa dibaca.
4. **Selalu batalkan langganan sebelum masa gratis berakhir** agar tidak otomatis tertagih harga normal.
5. Jika `play.google.com` timeout setelah restart emulator karena IPv6, jalankan:
   ```bash
   adb shell su -c "sysctl -w net.ipv6.conf.all.disable_ipv6=1"
   ```
