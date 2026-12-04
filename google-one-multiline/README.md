# google-one-multiline

Alat bantu 3 tahap berbasis **Google Play Billing 9.1.0** Multi-line Subscription dan API penggantian tingkat Item (lintas platform: macOS / Linux / Windows).

> **Batas Keamanan**: Alat ini **hanya bertugas menyusun parameter Billing 9.1.0 dan membuka halaman pembayaran Google Play, tidak pernah menekan tombol beli secara otomatis**. Di setiap tahap, Anda wajib memeriksa harga, promo, dan tanggal berlaku secara manual, mengonfirmasi langganan sendiri, lalu mengetik `y` agar skrip memeriksa ulang pesanan yang cocok di `library.db` perangkat sebelum lanjut.

## Alur 3 Tahap (Plan A)

| Tahap | Argumen Perintah | Perubahan Langganan | Keterangan |
| :--- | :--- | :--- | :--- |
| Langkah 1 | `initial` | `Penyimpanan dasar + g1.workspace_addon` | Mengecek paket penyimpanan dasar yang tersedia di akun (kandidat default `g1.30gb` / `g1.100gb` / `g1.200gb` / `g1.2tb`, mendukung SKU kustom), dipilih secara interaktif lalu membuka checkout gabungan |
| Langkah 2 | `add-ultra` | `Pertahankan penyimpanan dasar + g1.ai.pro` | Menggunakan API penggantian tingkat Item: penyimpanan dasar diset `KEEP_EXISTING (6)`, `g1.workspace_addon` diganti menjadi `g1.ai.pro` (`WITHOUT_PRORATION (3)`) |
| Langkah 3 | `strip-base` | `Hanya sisakan g1.ai.pro` | Hanya menyertakan `g1.ai.pro` (`KEEP_EXISTING (6)`) di dalam `items`, sehingga item penyimpanan dasar dilepas |

## Fitur Utama

- **Paket penyimpanan dasar fleksibel**: Langkah 1 menampilkan daftar paket penyimpanan dasar bulanan yang tersedia berdasarkan harga terendah untuk dipilih, atau langsung tentukan lewat `--base-sku` / ketik SKU kustom.
- **Lanjut langsung dari langganan yang sudah ada**: Meski belum ada file state lokal, jika di perangkat sudah aktif langganan gabungan langkah 1 (`penyimpanan dasar + g1.workspace_addon`) atau langkah 2 (`penyimpanan dasar + g1.ai.pro`), jalankan `add-ultra` atau `strip-base` untuk memulihkan state dari perangkat secara otomatis.
- **Verifikasi pesanan stabil**: Menarik dan mem-parsing `library.db` Play Store langsung, menghindari timeout callback Frida Purchase atau bentrok classloader.
- **Isolasi state multi-akun**: Melalui `--state` (atau alias akun di menu interaktif), `purchaseToken`, `base_sku`, dan riwayat tiap akun disimpan ke file JSON terpisah.
- **Manajemen lingkungan otomatis**: Mencari `adb`, mengecek root, mengunduh & menjalankan `frida-server` sesuai versi host, mengirim `modules/module_910.apk`, serta membersihkan proses Frida saat keluar.

## Persyaratan Lingkungan

- Python 3.9+ (mendukung `python` biasa atau `uv`)
- `adb` (Android platform-tools, dapat ditentukan lewat variabel lingkungan `ADB_PATH`)
- HP Android fisik atau emulator (seperti Waydroid / MuMu) yang sudah **ROOT** dan **ADB Debugging** aktif
- Sudah terpasang **Google Play Store** dan **Google One**, login akun Google target, dan sudah terhubung metode pembayaran

Instal dependensi:

```bash
pip install -r requirements.txt
# atau menggunakan uv
uv pip install -r requirements.txt
```

## Mulai Cepat

### 1. Cek & Perbaiki Lingkungan Otomatis

```bash
python3 plan_a_envcheck.py --fix --prefetch-frida-server
```

### 2. Cek Daftar Offer & Langganan Aktif (Mode Baca Saja)

```bash
python3 multiline_ultra.py --stage inspect
```

### 3. Jalankan 3 Tahap Lengkap

```bash
# File state default: multiline-ultra-report/plan-a-state.json
python3 multiline_ultra.py --stage auto

# Untuk banyak akun, gunakan file state terpisah
python3 multiline_ultra.py --stage auto --state multiline-ultra-report/acc1.json

# Lewati pilihan interaktif dengan menentukan SKU penyimpanan dasar langsung
python3 multiline_ultra.py --stage auto --state multiline-ultra-report/acc1.json --base-sku g1.100gb
```

### 4. Jalankan Bertahap / Lanjutkan dari Tahap Tertentu

```bash
python3 multiline_ultra.py --stage initial    --state multiline-ultra-report/acc1.json
python3 multiline_ultra.py --stage add-ultra  --state multiline-ultra-report/acc1.json
python3 multiline_ultra.py --stage strip-base --state multiline-ultra-report/acc1.json
```

### 5. Menu Interaktif (Bahasa Indonesia)

Jika tidak ingin mengetik path file state secara manual:

```bash
python3 plan_a_launcher.py --stage menu
```

Untuk langkah detail, daftar hal yang harus dicek saat checkout, dan pemecahan masalah, lihat [PANDUAN_PENGGUNAAN.md](./PANDUAN_PENGGUNAAN.md).

## Struktur Project

```text
.
├── multiline_ultra.py        # Program utama (injeksi Frida, parameter Billing 9.1.0, state machine, cek library.db)
├── plan_a_device.py          # Layer manajemen perangkat ADB / ROOT / frida-server / Google One
├── plan_a_envcheck.py        # Script cek & perbaikan lingkungan otomatis
├── plan_a_launcher.py        # Frontend CLI interaktif (alias multi-akun, cleanup, selftest offline)
├── plan_a_menu.py            # Menu interaktif ringkas multi-akun
├── modules/
│   └── module_910.apk        # Modul lokal Billing 9.1.0
├── tests/
│   └── test_multiline_ultra.py # Unit test offline
├── requirements.txt          # Dependensi Python (frida>=16,<17)
├── README.md
└── PANDUAN_PENGGUNAAN.md
```

## Verifikasi Offline

Tanpa menyambungkan perangkat, verifikasi kode dan keutuhan modul dengan:

```bash
python3 plan_a_launcher.py --stage selftest
```

Setara dengan:

```bash
python3 -m unittest discover -s tests -v
python3 -m py_compile multiline_ultra.py plan_a_device.py plan_a_menu.py plan_a_envcheck.py plan_a_launcher.py
python3 -m zipfile -t modules/module_910.apk
```
