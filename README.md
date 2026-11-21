# google-ultra

Google One memiliki offer uji coba gratis 12 bulan untuk AI Ultra yang tidak ditampilkan di halaman mana pun, hanya ada di nilai kembalian library pembayaran Play (`BillingClient`). Script ini menggabungkan «cek offer → buka halaman pembayaran Play → konfirmasi 0 rupiah/dolar → aktifkan paket» menjadi satu perintah.

Prinsip kerjanya adalah meminjam proses Google One itu sendiri untuk memanggil `BillingClient`, tanpa perlu Xposed dan tanpa modifikasi APK.

## Apa yang Didapat

Yang didapat adalah **Ultra 5x, 20TB, 12 bulan $0**; jika dibatalkan sebelum habis masa berlaku maka tidak dikenakan biaya. Setelah aktif, halaman langganan Play akan menampilkan «Akan ditagih 2027-11-17 US$99.99/bulan», itu adalah harga setelah masa uji coba berakhir, bukan penagihan saat ini.

Paket 30TB (20x) juga bisa dicek offer-nya, tetapi saat pembayaran Play akan memvalidasi ulang, dan sebagian besar akun akan menampilkan «Anda tidak memenuhi syarat untuk uji coba gratis». Script ini tidak akan menekan tombol beli untuk paket tersebut.

## Persyaratan

Satu perangkat Android yang sudah root dan terhubung USB ke komputer (Magisk, KernelSU, APatch, maupun emulator bisa digunakan).

Komputer membutuhkan Python 3.9 atau lebih baru, ditambah paket `frida` (disarankan `16.5.9`):

```bash
pip3 install frida==16.5.9
```

Untuk `adb`, ambil dari `platform-tools` Android SDK. Setelah terpasang, jalankan `adb devices` hingga perangkat terlihat. Jika belum terpasang, di Linux pasang paket `android-tools` / Android SDK platform-tools, di Mac jalankan `brew install android-platform-tools`, di Windows unduh `platform-tools`, ekstrak lalu tambahkan ke `PATH`.

Di perangkat Android aktifkan «Opsi developer → Debugging USB», sambungkan lalu izinkan dialog konfirmasi yang muncul.

## Cara Menggunakan

Cek lingkungan terlebih dahulu; script akan memeriksa perangkat, akses root, `frida-server`, mengirim modul pembayaran, serta menonaktifkan proxy maupun Clash yang menghalangi jaringan Play:

```bash
./0_Cek_lingkungan.sh
# atau:
python3 ultra0.py --check
```

Jika semua hijau, akun sudah siap dijalankan.

Daftar akun ditulis dalam file teks, satu akun per baris, dipisahkan empat tanda hubung (`----`):

```
email----kata_sandi----email_pemulihan----kunci_2FA----nomor_kartu----kedaluwarsa----CVC----pemilik_kartu----kode_pos
```

Bagian belakang boleh dikosongkan. Jika akun baru belum memakai 2FA, cukup isi seperti ini:

```
abc123@gmail.com----mypassword----
```

Jika disertai kartu:

```
abc123@gmail.com----mypassword--------4242424242424242----10/29----326----ZHANG SAN----97201
```

Alamat jika tidak diisi akan memakai default `123 Main St, Portland, OR 97201` (Oregon bebas pajak penjualan).

Jalankan:

```bash
python3 ultra0.py accounts.txt
```

Menjalankan satu akun langsung juga bisa:

```bash
python3 ultra0.py --account "abc@gmail.com:kata_sandi:kunci_2FA"
```

Untuk melihat hasilnya, buka halaman langganan di perangkat:

```
Play Store → foto profil → Pembayaran dan langganan → Langganan
```

## Cara Kerja Internal

1. Menambahkan akun ke perangkat (jika belum ada; jika sudah ada akan dilewati)
2. Mengganti akun Play. Setelah berpindah, script membaca ulang dari panel foto profil untuk memastikan cocok; jika tidak cocok langsung berhenti agar tidak salah akun
3. Menjalankan Google One, menyuntikkan Frida, lalu memakai `DexClassLoader` untuk memuat modul pembayaran
4. `queryProductDetailsAsync` memeriksa `g1.play.20tb` dan mengambil 5 offer
5. Memilih offer dengan masa gratis terpanjang (`eft-12month`, P1Y), lalu memanggil `launchBillingFlow` di main thread
6. Memantau halaman pembayaran. Hanya menekan langganan jika harga 0 atau bertuliskan uji coba gratis 12 bulan; jika tidak memenuhi syarat maka langsung ditutup
7. Jika Play meminta verifikasi ulang kata sandi, script mengisi otomatis
8. Membuka halaman langganan untuk verifikasi, hasilnya dicatat ke `ultra0-report/`

## Penanganan Jika Gagal

**Akun tidak memenuhi syarat.** Play akan menampilkan pesan bahwa akun tidak memenuhi syarat untuk uji coba gratis. Pada dasarnya satu akun hanya punya satu kesempatan: sekali uji coba dimulai meski belum dikonfirmasi, offer bisa hilang. Jangan gunakan akun utama untuk mencoba.

**Belum ada metode pembayaran.** Langganan mewajibkan kartu. Halaman tambah kartu di Play berupa WebView sehingga `adb` tidak dapat mengisinya; script akan berhenti sejenak dan meminta Anda mengisi manual di perangkat lalu menekan Enter. Satu perangkat cukup menambahkan kartu sekali, lalu akun lain bisa memakainya bersama.

**Akun Play belum berpindah.** Script akan mencetak akun yang sedang aktif lalu keluar. Pindahkan manual di Play Store lalu jalankan lagi dengan `--no-switch` agar hanya memverifikasi tanpa mencoba berpindah lagi:

```bash
python3 ultra0.py accounts.txt --no-switch
```

**Halaman pembayaran tidak muncul.** Coba jalankan sekali lagi. Jika dua kali berturut-turut tidak muncul, cek jaringan perangkat: `settings get global http_proxy`; jika bukan `null`, hapus pengaturannya. VPN seperti Clash dapat membajak DNS dan membuat Play gagal terhubung.

## Beberapa Parameter

```bash
--plan 5x      # hanya aktifkan 20TB
--plan 20x     # hanya cek 30TB (mayoritas akun tidak dapat uji coba)
--plan auto    # default, cek kedua paket dan pilih masa gratis terpanjang
--no-add       # akun sudah ada di perangkat, lewati tahap tambah akun
--no-switch    # jangan pindah akun otomatis, hanya cek akun aktif saat ini
```

## Catatan

Setelah mencoba, jangan lupa batalkan langganan di Play Store jika tidak ingin tertagih $99.99 saat jatuh tempo.

Script berjalan sepenuhnya secara lokal di komputer Anda; akun, kata sandi, dan nomor kartu tidak dikirim ke server mana pun. File laporan disimpan di `ultra0-report/` berisi detail offer dan hasil tiap langkah.

Kode ini hanya memanfaatkan respons offer uji coba yang memang dikirim ke klien dalam alur pembayaran Play, tanpa memodifikasi data apa pun di sisi server.

## Diskusi

Jika ada kendala, silakan bergabung ke grup Telegram: https://t.me/VQD_SHARE (@VQD_SHARE).

<img src="assets/telegram-group.png" width="320" alt="Kode QR grup Telegram @VQD_SHARE">
