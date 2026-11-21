#!/usr/bin/env sh
. "$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)/_common.sh"

set_title "Pro +6 bulan - langkah 2"
printf '%s\n' \
    "============================================" \
    "  Google AI Pro 5TB - tambah 6 bulan (langkah 2)" \
    "  Jalankan hanya jika langkah 1 sudah berhasil" \
    "  Gunakan upgrade langganan (purchaseToken lama + CHARGE_FULL_PRICE) agar" \
    "  sisa masa uji coba dikonversi dan digeser ke depan, bukan ditimpa." \
    "============================================"
exec "$PYTHON" ultra0.py --account "current@device" --no-add --force --stack --plan pro6 "$@"
