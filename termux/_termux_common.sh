# Shared Android/Termux runner helpers (tanpa Python, memakai frida-inject).

set -u

TERMUX_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
PKG="com.google.android.apps.subscriptions.red"
VENDING="com.android.vending"
FRIDA_BIN="/data/local/tmp/frida-inject"
MODULE_REMOTE="/data/local/tmp/module_521.apk"
MODULE_LOCAL="$TERMUX_DIR/module_521.apk"
CORE_JS="$TERMUX_DIR/ultra0_core.js"
FRIDA_VER="16.5.9"

ensure_root_termux() {
    _self="$1"
    shift
    if [ "$(id -u)" -eq 0 ]; then
        export PATH="/data/adb/magisk:/sbin:/system/bin:/system/xbin:/vendor/bin:${PATH:-/system/bin}"
        return 0
    fi
    if ! command -v su >/dev/null 2>&1; then
        printf '❌ Akses root (su) tidak ditemukan.\n' >&2
        exit 1
    fi
    # Forward argumen secara aman melewati su -c
    _args=""
    for _a in "$@"; do
        _esc="$(printf '%s' "$_a" | sed "s/'/'\\\\''/g")"
        _args="$_args '$_esc'"
    done
    exec su -c "PATH=/data/adb/magisk:/sbin:/system/bin:/system/xbin:/vendor/bin:/data/data/com.termux/files/usr/bin /system/bin/sh '$_self'$_args"
}

js_escape() {
    printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'
}

map_abi_to_frida_arch() {
    _abi="$(getprop ro.product.cpu.abi 2>/dev/null | tr -d '\r\n')"
    case "$_abi" in
        arm64-v8a) printf 'arm64' ;;
        armeabi-v7a|armeabi) printf 'arm' ;;
        x86_64) printf 'x86_64' ;;
        x86) printf 'x86' ;;
        *) printf 'arm64' ;;
    esac
}

ensure_module_apk() {
    if [ -f "$MODULE_REMOTE" ] && [ -s "$MODULE_REMOTE" ]; then
        chmod 644 "$MODULE_REMOTE" 2>/dev/null || true
        printf '   ✅ Modul pembayaran siap (%s)\n' "$MODULE_REMOTE"
        return 0
    fi
    if [ -f "$MODULE_LOCAL" ] && [ -s "$MODULE_LOCAL" ]; then
        cp -f "$MODULE_LOCAL" "$MODULE_REMOTE"
        chmod 644 "$MODULE_REMOTE"
        printf '   ✅ Modul pembayaran disalin ke %s\n' "$MODULE_REMOTE"
        return 0
    fi
    printf '❌ module_521.apk tidak ditemukan di %s maupun %s\n' "$MODULE_REMOTE" "$MODULE_LOCAL" >&2
    return 1
}

download_file() {
    _url="$1"
    _out="$2"
    if command -v curl >/dev/null 2>&1; then
        curl -fL --connect-timeout 15 --max-time 180 -o "$_out" "$_url"
        return $?
    elif command -v busybox >/dev/null 2>&1; then
        busybox wget -T 30 --no-check-certificate -O "$_out" "$_url"
        return $?
    elif [ -x /data/adb/magisk/busybox ]; then
        /data/adb/magisk/busybox wget -T 30 --no-check-certificate -O "$_out" "$_url"
        return $?
    fi
    return 1
}

ensure_frida_inject() {
    if [ -x "$FRIDA_BIN" ]; then
        _ver="$("$FRIDA_BIN" --version 2>/dev/null | tr -d '\r\n' || true)"
        printf '   ✅ frida-inject siap (%s: %s)\n' "$FRIDA_BIN" "${_ver:-ok}"
        return 0
    fi
    _arch="$(map_abi_to_frida_arch)"
    _url="https://github.com/frida/frida/releases/download/${FRIDA_VER}/frida-inject-${FRIDA_VER}-android-${_arch}.xz"
    _xz="/data/local/tmp/frida-inject.xz"
    printf '   ⚠️  %s belum ada, mencoba mengunduh frida-inject-%s-android-%s.xz...\n' "$FRIDA_BIN" "$FRIDA_VER" "$_arch"
    if ! download_file "$_url" "$_xz"; then
        printf '❌ Gagal mengunduh %s. Pastikan koneksi internet aktif atau salin manual ke %s.\n' "$_url" "$FRIDA_BIN" >&2
        rm -f "$_xz"
        return 1
    fi
    if command -v xz >/dev/null 2>&1; then
        xz -dc "$_xz" > "$FRIDA_BIN" || { rm -f "$_xz" "$FRIDA_BIN"; return 1; }
    elif command -v unxz >/dev/null 2>&1; then
        unxz -dc "$_xz" > "$FRIDA_BIN" || { rm -f "$_xz" "$FRIDA_BIN"; return 1; }
    elif command -v busybox >/dev/null 2>&1; then
        busybox unxz -c "$_xz" > "$FRIDA_BIN" || { rm -f "$_xz" "$FRIDA_BIN"; return 1; }
    elif [ -x /data/adb/magisk/busybox ]; then
        /data/adb/magisk/busybox unxz -c "$_xz" > "$FRIDA_BIN" || { rm -f "$_xz" "$FRIDA_BIN"; return 1; }
    else
        printf '❌ Utilitas xz / unxz tidak ditemukan untuk mengekstrak %s\n' "$_xz" >&2
        rm -f "$_xz"
        return 1
    fi
    rm -f "$_xz"
    chmod 755 "$FRIDA_BIN"
    printf '   ✅ frida-inject berhasil dipasang di %s\n' "$FRIDA_BIN"
    return 0
}

ensure_network_clean() {
    _proxy="$(settings get global http_proxy 2>/dev/null | tr -d '\r\n' || true)"
    if [ -n "$_proxy" ] && [ "$_proxy" != "null" ] && [ "$_proxy" != ":0" ]; then
        settings put global http_proxy :0 >/dev/null 2>&1 || true
        printf '   ⚠️  Proxy perangkat direset (sebelumnya: %s)\n' "$_proxy"
    fi
}

launch_pkg() {
    _pkg="$1"
    _comp="$(cmd package resolve-activity --brief -c android.intent.category.LAUNCHER "$_pkg" 2>/dev/null | grep '/' | tail -n1 | tr -d '\r\n')"
    if [ -n "$_comp" ]; then
        am start -n "$_comp" >/dev/null 2>&1
    else
        monkey -p "$_pkg" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
    fi
}

ensure_vending_running() {
    if pidof "$VENDING" >/dev/null 2>&1; then
        printf '   ✅ Proses Play Store sedang berjalan\n'
        return 0
    fi
    printf '   ⚠️  Play Store belum berjalan, sedang membuka...\n'
    launch_pkg "$VENDING"
    _i=0
    while [ "$_i" -lt 20 ]; do
        sleep 1
        if pidof "$VENDING" >/dev/null 2>&1; then
            printf '   ✅ Play Store berhasil dibuka\n'
            sleep 2
            return 0
        fi
        _i=$((_i + 1))
    done
    printf '   ⚠️  Play Store belum merespons, lanjutkan tetap mencoba...\n'
    return 0
}

read_purchase_token_sqlite() {
    _sku_hint="$1"
    _db="/data/data/${VENDING}/databases/library.db"
    if [ ! -f "$_db" ]; then
        return 0
    fi
    _sqlite=""
    for _cand in sqlite3 /data/data/com.termux/files/usr/bin/sqlite3; do
        if command -v "$_cand" >/dev/null 2>&1 || [ -x "$_cand" ]; then
            _sqlite="$_cand"
            break
        fi
    done
    [ -n "$_sqlite" ] || return 0
    _tmp_db="/data/local/tmp/lib_read_termux.db"
    cp -f "$_db" "$_tmp_db" 2>/dev/null || return 0
    _tok="$("$_sqlite" "$_tmp_db" "SELECT json_extract(inapp_purchase_data, '$.purchaseToken') FROM ownership WHERE doc_id LIKE '%${_sku_hint}%' AND inapp_purchase_data IS NOT NULL ORDER BY subs_valid_until_time DESC LIMIT 1;" 2>/dev/null | tr -d '\r\n' || true)"
    rm -f "$_tmp_db"
    printf '%s' "$_tok"
}

run_ultra_termux() {
    PLAN="auto"
    LIST_ONLY=0
    STACK=0
    OLD_TOKEN=""
    STACK_MODE=5
    OFFER_TOKEN=""
    SKU=""
    ADDON=""
    WAIT_SEC=45

    while [ "$#" -gt 0 ]; do
        case "$1" in
            --plan) PLAN="${2:-auto}"; shift 2 ;;
            --list) LIST_ONLY=1; shift ;;
            --stack) STACK=1; shift ;;
            --old-token) OLD_TOKEN="${2:-}"; STACK=1; shift 2 ;;
            --stack-mode) STACK_MODE="${2:-5}"; shift 2 ;;
            --offer-token) OFFER_TOKEN="${2:-}"; shift 2 ;;
            --sku) SKU="${2:-}"; shift 2 ;;
            --addon) ADDON="${2:-}"; shift 2 ;;
            --wait) WAIT_SEC="${2:-45}"; shift 2 ;;
            --account|--no-add|--force|--no-switch|--serial)
                # Diterima agar kompatibel dengan argumen CLI PC
                case "$1" in
                    --account|--serial) shift 2 ;;
                    *) shift ;;
                esac
                ;;
            *) shift ;;
        esac
    done

    if ! pm path "$PKG" >/dev/null 2>&1; then
        printf '❌ Google One (%s) belum terpasang.\n' "$PKG" >&2
        exit 1
    fi
    if [ ! -f "$CORE_JS" ]; then
        printf '❌ File %s tidak ditemukan.\n' "$CORE_JS" >&2
        exit 1
    fi

    ensure_network_clean
    ensure_frida_inject || exit 1
    ensure_module_apk || exit 1
    ensure_vending_running

    if [ "$STACK" -eq 1 ] && [ -z "$OLD_TOKEN" ]; then
        _hint="${SKU:-g1.}"
        case "$PLAN" in
            pro*) _hint="${SKU:-subs_variant}" ;;
        esac
        _db_tok="$(read_purchase_token_sqlite "$_hint" || true)"
        if [ -n "$_db_tok" ]; then
            OLD_TOKEN="$_db_tok"
            printf '   ✅ purchaseToken terbaca dari library.db (%s...)\n' "$(printf '%.16s' "$OLD_TOKEN")"
        else
            printf '   ℹ️  Menggunakan queryPurchasesAsync bawaan Google One untuk mode stack\n'
        fi
    fi

    printf '▶ Membuka Google One (%s)...\n' "$PKG"
    am force-stop "$PKG" >/dev/null 2>&1 || true
    launch_pkg "$PKG"
    _pid=""
    _t=0
    while [ "$_t" -lt 12 ]; do
        sleep 1
        _pid="$(pidof "$PKG" 2>/dev/null | awk '{print $1}' || true)"
        if [ -n "$_pid" ]; then
            break
        fi
        _t=$((_t + 1))
    done
    if [ -z "$_pid" ]; then
        printf '❌ Gagal mendapatkan PID %s\n' "$PKG" >&2
        exit 1
    fi
    sleep 3

    _run_js="/data/local/tmp/ultra0_run.js"
    _log="/data/local/tmp/ultra0_frida.log"
    rm -f "$_run_js" "$_log"

    {
        printf 'var CFG_PLAN = "%s";\n' "$(js_escape "$PLAN")"
        printf 'var CFG_LIST_ONLY = %s;\n' "$([ "$LIST_ONLY" -eq 1 ] && echo true || echo false)"
        printf 'var CFG_STACK = %s;\n' "$([ "$STACK" -eq 1 ] && echo true || echo false)"
        printf 'var CFG_OLD_TOKEN = "%s";\n' "$(js_escape "$OLD_TOKEN")"
        printf 'var CFG_STACK_MODE = %s;\n' "$STACK_MODE"
        printf 'var CFG_OFFER_TOKEN = "%s";\n' "$(js_escape "$OFFER_TOKEN")"
        printf 'var CFG_SKU = "%s";\n' "$(js_escape "$SKU")"
        printf 'var CFG_ADDON = "%s";\n' "$(js_escape "$ADDON")"
        cat "$CORE_JS"
    } > "$_run_js"
    chmod 644 "$_run_js"

    printf '▶ Menyuntikkan modul ke PID %s (tanpa Python)...\n' "$_pid"
    "$FRIDA_BIN" -p "$_pid" -s "$_run_js" > "$_log" 2>&1 &
    _fi_pid=$!

    _printed=0
    _elapsed=0
    _done_seen=0
    while [ "$_elapsed" -lt "$WAIT_SEC" ]; do
        if [ -f "$_log" ]; then
            _total="$(wc -l < "$_log" 2>/dev/null | tr -d ' ' || echo 0)"
            if [ "$_total" -gt "$_printed" ]; then
                sed -n "$((_printed + 1)),${_total}p" "$_log" | grep '^\[ULTRA' || true
                _printed="$_total"
            fi
            if grep -q '^\[ULTRA_DONE\]' "$_log" 2>/dev/null; then
                _done_seen=1
                sleep 2
                _total="$(wc -l < "$_log" 2>/dev/null | tr -d ' ' || echo 0)"
                if [ "$_total" -gt "$_printed" ]; then
                    sed -n "$((_printed + 1)),${_total}p" "$_log" | grep '^\[ULTRA' || true
                fi
                break
            fi
        fi
        if ! kill -0 "$_fi_pid" 2>/dev/null; then
            break
        fi
        sleep 1
        _elapsed=$((_elapsed + 1))
    done

    kill "$_fi_pid" 2>/dev/null || true
    wait "$_fi_pid" 2>/dev/null || true
    if [ "$_done_seen" -eq 0 ]; then
        printf '   ⚠️  Timeout (%ss). Log terakhir:\n' "$WAIT_SEC"
        tail -n 20 "$_log" 2>/dev/null || true
    fi
    rm -f "$_run_js" "$_log"
}
