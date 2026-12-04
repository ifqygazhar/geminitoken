# Panduan Penggunaan

Dokumen ini menjelaskan cara menjalankan alat ini di terminal macOS / Linux / Windows untuk pengecekan lingkungan, cek offer baca-saja, pemesanan 3 tahap, melanjutkan tahap tertentu, serta pemecahan masalah umum.

> Jika memakai `uv`, ganti semua perintah `python3` di bawah dengan `uv run python`.

---

## 1. Persiapan Lingkungan

Pastikan kondisi berikut sudah terpenuhi sebelum memulai:

1. **Di Komputer:**
   - Python 3.9+
   - Dependensi terpasang: `pip install -r requirements.txt` (wajib `frida` 16.x)
   - `adb` terpasang dan ada di `PATH` (atau atur variabel lingkungan `ADB_PATH` ke file `adb`)
2. **Di Perangkat Android / Emulator:**
   - **Akses ROOT** dan **ADB Debugging** aktif
   - Terpasang **Google Play Store** (`com.android.vending`) dan **Google One** (`com.google.android.apps.subscriptions.red`)
   - Sudah login akun Google target dan sudah menambahkan metode pembayaran yang valid

### Cek Lingkungan Pertama Kali

```bash
python3 plan_a_envcheck.py --fix --prefetch-frida-server
```

Script akan mengecek Python, Frida 16.x, ADB, koneksi perangkat, akses ROOT, Play Store, Google One, dan keutuhan `modules/module_910.apk`, serta mengunduh + mengirim `frida-server` yang sesuai arsitektur CPU perangkat ke `/data/local/tmp/`.

---

## 2. Cek Offer Baca-Saja (Disarankan Setelah Ganti Akun)

Sebelum membeli, cek daftar Offer yang terlihat oleh akun saat ini serta langganan aktifnya (tidak membuka checkout dan tidak melakukan pembelian apa pun):

```bash
python3 multiline_ultra.py --stage inspect
```

Script akan memeriksa produk berikut:
- Kandidat penyimpanan dasar default: `g1.30gb`, `g1.100gb`, `g1.200gb`, `g1.2tb`
- Add-on: `g1.workspace_addon` (Gmail Add On)
- Paket target: `g1.ai.pro` (AI Ultra)

Jika daftar Offer dan status langganan muncul normal, artinya jalur perangkat, ROOT, Frida, dan Billing 9.1.0 sudah siap.

---

## 3. Menjalankan Alur Pemesanan

### Cara A: Langsung lewat Baris Perintah (Disarankan)

#### Alur 3 Tahap Lengkap (untuk akun yang belum memiliki langganan Google One)

```bash
python3 multiline_ultra.py --stage auto --state multiline-ultra-report/acc1.json
```

Alur eksekusi:
1. **`initial`**: Mengecek paket penyimpanan dasar yang tersedia di akun (diurutkan dari harga bulanan termurah). Masukkan nomor pilihan di terminal (tekan Enter untuk memilih nomor 1 termurah, atau ketik SKU kustom lain, ketik `q` untuk batal). Setelah itu checkout `penyimpanan dasar pilihan + g1.workspace_addon` dibuka.
2. **`add-ultra`**: Otomatis memakai paket penyimpanan dasar dari langkah 1 (`KEEP_EXISTING`), lalu mengganti `g1.workspace_addon` menjadi `g1.ai.pro` (`WITHOUT_PRORATION`), dan membuka checkout.
3. **`strip-base`**: Mempertahankan `g1.ai.pro` (`KEEP_EXISTING`) dan melepas paket penyimpanan dasar dari langkah 1, lalu membuka checkout.

Jika ingin melewati pilihan interaktif di langkah 1 dan langsung menentukan paket dasar:

```bash
python3 multiline_ultra.py --stage auto --state multiline-ultra-report/acc1.json --base-sku g1.100gb
```

#### Jalankan Per Tahap / Lanjutkan dari Tengah

```bash
# Langkah 1: Penyimpanan dasar + Gmail Add On
python3 multiline_ultra.py --stage initial --state multiline-ultra-report/acc1.json

# Langkah 2: Pertahankan penyimpanan dasar, ganti Gmail menjadi Ultra
python3 multiline_ultra.py --stage add-ultra --state multiline-ultra-report/acc1.json

# Langkah 3: Lepas penyimpanan dasar, sisakan Ultra saja
python3 multiline_ultra.py --stage strip-base --state multiline-ultra-report/acc1.json
```

#### Mulai Langsung dari Langkah 2 atau 3 jika Akun Sudah Punya Langganan Gabungan

Meskipun file state lokal belum ada, selama di perangkat sudah ada langganan gabungan yang aktif:
- Perangkat sudah memiliki `{penyimpanan_dasar, g1.workspace_addon}` → jalankan `--stage add-ultra`, script otomatis memulihkan `purchaseToken` dan paket dasar dari `library.db` perangkat.
- Perangkat sudah memiliki `{penyimpanan_dasar, g1.ai.pro}` → jalankan `--stage strip-base`, script otomatis memulihkan state sebelumnya; jika sebelumnya sudah sempat menjalankan `strip-base` tetapi paket dasar masih ada, tahap ini boleh dijalankan ulang.

### Cara B: Menu Interaktif

```bash
# Buka menu utama interaktif
python3 plan_a_launcher.py --stage menu

# Atau jalankan tahap tertentu secara langsung (akan diminta memasukkan alias akun)
python3 plan_a_launcher.py --stage envcheck
python3 plan_a_launcher.py --stage inspect
python3 plan_a_launcher.py --stage auto
python3 plan_a_launcher.py --stage initial
python3 plan_a_launcher.py --stage add-ultra
python3 plan_a_launcher.py --stage strip-base
python3 plan_a_launcher.py --stage selftest
python3 plan_a_launcher.py --stage cleanup
```

---

## 4. Manajemen Multi-Akun & File State

- Setiap akun Google harus memakai file `--state` terpisah (atau alias berbeda di menu), misalnya:
  - `multiline-ultra-report/acc1.json`
  - `multiline-ultra-report/acc2.json`
- Untuk satu akun, langkah `1 → 2 → 3` wajib memakai file state (atau alias) yang sama.
- **Jangan** mencampur `purchaseToken` atau file state antar-akun.
- Folder `multiline-ultra-report/` tidak perlu dimasukkan ke Git.

---

## 5. Poin Pengecekan Manual di Setiap Tahap

Script **tidak pernah menekan tombol langganan otomatis**. Setiap kali checkout Play muncul, periksa layar lalu konfirmasi pembelian secara manual, kemudian kembali ke terminal dan ketik `y` untuk verifikasi pesanan (input lain akan menghentikan proses):

- **Langkah 1 (`initial`)**: Pastikan paket penyimpanan dasar pilihan & Gmail Add On sesuai, termasuk tagihan hari ini, detail promo, dan total perpanjangan berikutnya.
- **Langkah 2 (`add-ultra`)**: Pastikan penyimpanan dasar tetap ada, Gmail Add On diganti menjadi `g1.ai.pro`, cek waktu aktif Ultra, total hari ini, tanggal tagihan gabungan pertama, dan total berikutnya.
- **Langkah 3 (`strip-base`)**: Pastikan penyimpanan dasar dilepas sehingga tersisa `g1.ai.pro` saja, cek total hari ini, harga lanjutan, dan tanggal berlaku.
- **Konfirmasi akhir**: Buka **Google Play Store → Pembayaran & langganan → Langganan**, pastikan **tagihan berikutnya hanya berisi Ultra** (pada periode aktif saat ini mungkin masih tampil paket gabungan hingga penyimpanan dasar berakhir dan tidak diperpanjang), lalu cek status keanggotaan di `one.google.com`.

> Harga, mata uang, dan tanggal penagihan mengacu pada tampilan aktual di checkout Google Play akun masing-masing.

---

## 6. Pembersihan & Cek Offline

### Bersihkan Sisa Proses Frida & Cache Lokal

Jika eksekusi sebelumnya terhenti paksa atau muncul error `frida-server gagal dijalankan`, jalankan cleanup terlebih dahulu (file state akun tidak akan dihapus):

```bash
python3 plan_a_launcher.py --stage cleanup
```

### Cek Offline (Tanpa Perangkat)

Memeriksa unit test, kompilasi sintaks Python, dan keutuhan `modules/module_910.apk`:

```bash
python3 plan_a_launcher.py --stage selftest
```

---

## 7. Pemecahan Masalah Umum

| Gejala / Error | Kemungkinan Penyebab | Solusi |
| :--- | :--- | :--- |
| `adb tidak ditemukan` | `platform-tools` belum terpasang atau belum di `PATH` | Pasang `adb` ke `PATH`, atau atur `ADB_PATH=/path/ke/adb` |
| `Perangkat tidak terdeteksi` | Emulator belum menyala atau ADB debugging mati | Nyalakan perangkat/emulator & aktifkan ADB debugging, atau `adb connect <ip:port>` |
| `Perangkat belum memiliki akses root` | ROOT belum aktif di emulator/HP | Aktifkan ROOT di pengaturan emulator lalu restart |
| `frida-server gagal dijalankan` | Versi Frida tidak cocok dengan perangkat, atau port `27042` dipakai proses lama | Jalankan `python3 plan_a_launcher.py --stage cleanup`, lalu `python3 plan_a_envcheck.py --fix --prefetch-frida-server` |
| `Timeout menunggu event Frida: ready` | Google One di-kill sistem atau Play Services belum siap | Buka Play Store dan Google One manual sekali di perangkat, lalu ulangi `inspect` |
| `State tidak cocok untuk add-ultra / strip-base` | Salah memilih file `--state`, atau tahap sebelumnya belum selesai | Pastikan memakai file `--state` yang sama dengan langkah sebelumnya; jika ingin memulihkan dari langganan aktif di perangkat, pakai file state kosong baru |
| `Tidak ditemukan pesanan baru yang cocok` | Pembelian di checkout belum diselesaikan, atau sinkronisasi order terlambat | Cek halaman langganan Play Store lalu coba ulangi tahap saat ini |
