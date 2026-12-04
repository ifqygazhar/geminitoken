# Ringkasan Hasil Riset SKU Google One (Terjemahan `SKU-新发现-20261204.md`)

Dokumen ini merangkum temuan uji langsung Play Billing dari penulis repositori terhadap 1.600+ kandidat SKU di beberapa akun & region (US, JP, TR, IN, GB, HK).

---

## 1. Kesimpulan Utama (Paid vs $0)

1. **Tidak ada Google AI Ultra (20TB / 30TB) `$0` gratis di Android Play Billing.**
   - Dari pengujian 1.600 kombinasi (`10 basis Ultra × 4 durasi × 16 persentase termasuk 100p`), **semuanya `pd n=0`**.
   - Promo **`ip_100p` (diskon 100% / $0)** pada Ultra **tidak ada** di server Play.
   - Repo luar yang mengklaim punya token hardcoded `$0 Ultra 30TB` (seperti `ultra30tb_12m`..`1m`) terbukti setelah dicek byte-per-byte ternyata memakai token **`g1.play.helium` (AI Plus 400GB)** — bukan Ultra.
   - Uji cross-SKU (`g1mismatch.js`) memakai token gratis Pro untuk produk Ultra ditolak server karena `productId` di dalam `offerToken` ditandatangani HMAC.
2. **Paket yang benar-benar punya offer `$0` gratis di Android:**
   - `g1.play.helium` & `g1.play.helium.student` (AI Plus 400GB): gratis 1 / 3 / 6 / 12 bulan (`eft-12mo` dll.)
   - `g1.2tb.ai.subs_variant` (AI Pro 5TB): `12months-eft` (12 bln), `6months-eft` / `-2` / `-ss-2026` (6 bln)
   - `g1.2tb.subs_variant` (Plus 2TB): `6months-eft`, `3months-eft`
   - `g1.2tb.1month_eft` / `.3months_eft` / `.6months_eft`, `g1.100gb.*_eft`, `g1.200gb.*_eft`, `g1.30gb.1month_eft`
3. **Promo diskon berbayar (`introprice`, 3 bulan pertama):**
   - Ada di lini penyimpanan & AI Plus, misalnya `g1.2tb.3months_ip_90p.acq` ($0.99), `g1.helium.3months_ip_90p.acq` ($0.49), serta varian tanpa akhiran `.acq` (`g1.100gb.3months_ip_75p`, `g1.helium.3months_ip_85p`, dll.).
   - Diskon Ultra `ip_90p` / `ip_80p` / `ip_75p` sangat bergantung pada **region akun & jendela promo** (di akun JP kosong, di akun US bisa habis sekali checkout dibuka).
   - Varian `ip_83p` yang banyak beredar di repo komunitas terbukti **tidak pernah ada (`n=0`)**.

---

## 2. Jalur Harga Murah Turki Sudah Dihapus Google

- `g1.30tb` (jalur lama 30TB Turki `₺2.949,99/bln`) dihapus dari katalog Play pada **22 Nov 2026**.
- `g1.20tb` (jalur lama 20TB Turki `₺1.989,99/bln`) dihapus dari katalog Play pada **26 Nov 2026**.
- Yang tersisa di katalog Play saat ini adalah SKU harga seragam: `g1.20tb.v2`, `g1.play.20tb` (US$99.99/bln), `g1.ai.pro`, dan `g1.play.ai.pro` (US$199.99/bln).

---

## 3. Temuan Konversi Pro Gratis → Ultra (Mode 5 — Berbayar)

- Pengujian upgrade dari Pro 5TB gratis hasil stack (~26,5 bulan sisa):
  - Mode `1` (`TIME_PRORATION`), `2` (`CHARGE_PRORATED_PRICE`), `3` (`WITHOUT_PRORATION`), `4` (`DEFERRED`) → **ditolak Play Store**.
  - **Mode `5` (`CHARGE_FULL_PRICE`) → BERHASIL membuka checkout:**
    - **Upgrade ke Ultra 20TB (`g1.20tb.v2` / `g1.play.20tb`):** Bayar 1 bulan penuh (US$99.99), sisa nilai Pro dihitung Google berdasarkan harga katalog sehingga menghasilkan **~191 hari total** (~160 hari hasil konversi + 30 hari berbayar, setara ~US$15.70/bulan).
    - **Upgrade ke Ultra 30TB (`g1.ai.pro` / `g1.play.ai.pro`):** Bayar 1 bulan penuh (US$199.99), menghasilkan **~108 hari total** (~80 hari konversi).
- **Kesimpulan dokumen:** Di Android, **Ultra selalu berbayar** (baik lewat jalur konversi Mode 5 di menu `[7]`, jalur Multi-line Plan A di menu `[19]`–`[23]`, maupun diskon `ip_*` jika muncul di region akun).
