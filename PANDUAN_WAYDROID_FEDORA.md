# Panduan Step-by-Step Waydroid (Fedora Linux)

Panduan ini disusun khusus untuk menjalankan project **AI 2028 NEW** di **Fedora Linux** menggunakan **Waydroid (`x86_64` GAPPS + Magisk + libndk)**.

---

## Bagian 1: Setup Awal & Root Waydroid

> Lewati Bagian 1 jika Waydroid Anda sudah terpasang Magisk, `libndk`, dan `adb shell su -c id` sudah mengembalikan `uid=0(root)`.

### 1.1 Pasang dependensi Fedora
```bash
sudo dnf install lzip git android-tools python3-pyclip wl-clipboard
```
*(Paket `python3-pyclip` dan `wl-clipboard` mengaktifkan fitur copy-paste clipboard antara laptop dan Waydroid.)*

### 1.2 Pasang Magisk & `libndk` lewat `waydroid_script`
Repositori `waydroid_script` sudah ada di dalam folder project (`waydroid_script/`) dan `stuff/magisk.py` sudah disesuaikan untuk KitsuneMagisk + `/sbin` + `/system/bin/su`.

Jika belum dijalankan, lakukan dari root folder project:
```bash
cd "/home/azhar/Documents/project/AI 2028 NEW/waydroid_script"
python3 -m venv venv
venv/bin/pip install -r requirements.txt

waydroid session stop 2>/dev/null || true
sudo venv/bin/python3 main.py install magisk
sudo venv/bin/python3 main.py install libndk
sudo systemctl restart waydroid-container
```

### 1.3 Nyalakan Waydroid & Aktifkan Akses Root ADB
1. Jalankan Waydroid:
   ```bash
   waydroid show-full-ui
   ```
2. Di dalam Waydroid:
   - Buka **Settings → System → Languages**, pastikan bahasanya **English**.
   - Buka **Settings → About phone** → ketuk **Build number** 7x → masuk ke **Settings → System → Developer options** → aktifkan **USB debugging**.
3. Hubungkan ADB dari terminal Fedora lalu picu permintaan root pertama kali:
   ```bash
   waydroid status                         # cek IP address (biasanya 192.168.240.112)
   adb connect 192.168.240.112:5555
   adb devices
   adb shell su -c id
   ```
   *(Tab **Superuser** di Magisk awalnya memang kosong sampai ada yang meminta `su`. Saat `adb shell su -c id` dijalankan, klik **Grant** di popup Magisk yang muncul di layar Waydroid — atau jika terlewat timeout, baru muncul **Shell** di tab Superuser Magisk untuk diaktifkan manual.)*
   Pastikan output `adb shell su -c id` adalah `uid=0(root)`.

*(Jika Play Store menolak login dengan pesan **"Device is not certified"**, jalankan `sudo venv/bin/python3 main.py certified` di folder `waydroid_script/`, daftarkan ID yang muncul ke halaman Google Uncertified Devices, lalu `sudo systemctl restart waydroid-container`.)*

---

## Bagian 2: Persiapan Akun di Dalam Waydroid

Sebelum menjalankan script project:
1. Buka **Google Play Store** dan login ke akun Google target (disarankan jangan memakai akun utama).
2. Pastikan akun tersebut **belum memiliki langganan Google One yang sedang aktif**.
3. Tambahkan **metode pembayaran (kartu)** di Play Store.
4. Pasang aplikasi **Google One** dari Play Store.
5. Biarkan Play Store pernah dibuka minimal sekali sampai halaman beranda termuat normal.

---

## Bagian 3: Menjalankan Script Project

Masuk ke folder project:
```bash
cd "/home/azhar/Documents/project/AI 2028 NEW"
```

### Langkah 0 — Pasang Frida & Cek Lingkungan
```bash
./Instal_lingkungan.sh
./0_Cek_lingkungan.sh
```
Pastikan semua indikator berstatus hijau (`✅`): `adb`, `192.168.240.112:5555`, `frida-server`, `Modul pembayaran siap`, `Proses Play Store sedang berjalan`, dan `frida: 16.5.9`.

### Langkah 1 — Lihat Daftar Offer (Aman, Tidak Membeli)
```bash
./1_Lihat_daftar_offer.sh
```
Tunggu sekitar 90 detik. Pastikan muncul daftar offer dengan nilai `0` (seperti `12months-eft`, `6months-eft`, `6months-eft-2`, `6months-eft-ss-2026`).

### Langkah 2 — Aktivasi 12 Bulan Gratis (Tahap 1)
```bash
./2_Pro_12_bulan_Langkah_1.sh
```
**Perhatikan layar Waydroid saat dialog pembayaran Play muncul:**
- Script mengecek apakah nominalnya `0`. Khusus mata uang Rupiah (`Rp`), konfirmasi otomatis mungkin tidak menekan tombol karena regex bawaan memakai simbol `$ / € / £`.
- Jika di layar tertulis **Rp0 hari ini** dan **uji coba gratis 12 bulan**, klik **Subscribe** secara manual.
- Jika tertulis **langsung ditagih** atau hanya **1 bulan gratis**, **JANGAN klik Subscribe**, langsung tutup dialognya.

Cek hasil di `https://play.google.com/store/account/subscriptions` (atau menu Subscriptions di Play Store): pastikan tanggal penagihan berikutnya mundur **12 bulan** dan statusnya **Active** (jangan dibatalkan dulu).

### Langkah 3 — Stack Tambahan +6 Bulan (Tahap 2 → Total 18 Bulan)
Jalankan hanya jika Tahap 1 sukses dan status langganan masih **Active**:
```bash
./3_Pro_Tambah_6_bulan_Langkah_2.sh
```
Periksa di dialog checkout Play bahwa tagihan hari ini **0** dan tanggal mulai/perpanjangan bergeser maju +6 bulan, lalu konfirmasi.

### Langkah 4 — Stack Tambahan +6 Bulan (Tahap 3 → Total 24 Bulan)
```bash
./4_Pro_Tambah_6_bulan_Langkah_3.sh
```

### Langkah 5 — Cadangan +6 Bulan (Opsional)
Jalankan setelah Langkah 2, 3, dan 4 berhasil semua:
```bash
./5_Pro_Cadangan_6_bulan.sh
```

### Langkah Terakhir (Wajib) — Batalkan Langganan
Setelah **seluruh** proses stack selesai dan tanggal kedaluwarsa di Play Store sudah sesuai:
- Buka **Play Store → Payments & subscriptions → Subscriptions → Google One → Cancel subscription**.
- Manfaat tetap aktif hingga tanggal kedaluwarsa, tetapi tidak akan tertagih saat masa uji coba habis.

---

## Bagian 4: Membuat Waydroid Fresh Container Lagi

Pilih sesuai kebutuhan reset:

### Opsi A: Reset Data Android Saja (Cepat, Tanpa Download Ulang Image ~3 GB)
Cocok untuk membuat profil/akun Android baru yang bersih sambil tetap mempertahankan image `GAPPS`, `Magisk`, dan `libndk`.

Cara cepat (pakai script):
```bash
./Reset_waydroid_data.sh
```

Atau manual:
```bash
waydroid session stop
sudo systemctl stop waydroid-container

# Hapus seluruh data user Android (akun, aplikasi terinstal, pengaturan)
sudo rm -rf ~/.local/share/waydroid/data/*
sudo rm -rf /var/lib/waydroid/overlay_rw/system/* /var/lib/waydroid/overlay_rw/vendor/*

# Segarkan file Magisk di /data/adb/magisk
cd "/home/azhar/Documents/project/AI 2028 NEW/waydroid_script"
sudo venv/bin/python3 main.py install magisk

sudo systemctl start waydroid-container
waydroid show-full-ui
```
Setelah menyala, ulangi **Bagian 1.3** (set bahasa English, aktifkan USB debugging, aktifkan izin `Shell` di Magisk) lalu **Bagian 2**.

### Opsi B: Reset Total Waydroid dari Nol (Hapus Semua Modifikasi + Re-init)
Cocok jika overlay/sistem rusak atau ingin benar-benar bersih seperti baru install:

Cara cepat (pakai script, disertai peringatan & konfirmasi ketik `RESET`):
```bash
./Reset_waydroid_total.sh
```

Atau manual:

```bash
waydroid session stop
sudo systemctl stop waydroid-container

# Hapus data user, overlay, dan konfigurasi Waydroid
sudo rm -rf ~/.local/share/waydroid
sudo rm -rf /var/lib/waydroid/overlay/* /var/lib/waydroid/overlay_rw/* /var/lib/waydroid/overlay_work/*
sudo rm -rf /var/lib/waydroid/lxc /var/lib/waydroid/waydroid.cfg /var/lib/waydroid/waydroid.prop /var/lib/waydroid/waydroid_base.prop

# Inisialisasi ulang dengan GAPPS (tanpa -f memakai ulang image di /var/lib/waydroid/images jika masih ada;
# tambahkan -f jika ingin mengunduh ulang system.img & vendor.img dari server)
sudo waydroid init -s GAPPS
sudo systemctl start waydroid-container
```
*(Jika ingin menghapus `system.img` dan `vendor.img` juga agar unduh ulang total, tambahkan `-f` pada `sudo waydroid init -s GAPPS -f`.)*
Setelah selesai, ulangi instalasi `magisk` dan `libndk` dari **Bagian 1.2**.

---

## Bagian 5: Troubleshooting Singkat

- **`adb connect` gagal dengan `No route to host` / container `Network is unreachable`:**
  Biasanya terjadi jika `netd` terlambat mengisi `table eth0` saat cold boot. Jalankan:
  ```bash
  sudo waydroid shell -- sh -c "
  ip rule add pref 500 from all to 192.168.240.0/24 lookup main 2>/dev/null || true
  ip route add 192.168.240.0/24 dev eth0 table eth0 2>/dev/null || true
  ip route add default via 192.168.240.1 dev eth0 table eth0 2>/dev/null || true
  "
  adb connect 192.168.240.112:5555
  ```
- **`adb: device offline` setelah restart Waydroid:**
  ```bash
  adb disconnect
  adb connect 192.168.240.112:5555
  ```
- **`adb shell su -c id` mengembalikan `Permission denied`:**
  Buka aplikasi **Magisk** di Waydroid → **Superuser** → aktifkan toggle **Shell**.
