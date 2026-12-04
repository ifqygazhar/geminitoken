# -*- coding: utf-8 -*-
"""g1_18m_ultra.py — Uji coba gratis 18 bulan -> beralih ke Ultra (mode 6)

Alur: Kedua langkah digabung dalam satu skrip Frida.
  1. queryProductDetails(g1.2tb.ai.18months_eft) -> launchBillingFlow (langganan baru)
  2. Saat callback onPurchasesUpdated terpanggil, langsung pakai purchaseToken
     untuk menyusun SubscriptionUpdateParams(mode=6) -> queryProductDetails(Ultra) -> launchBillingFlow.

Penggunaan:
    py g1_18m_ultra.py                      # Jalankan: uji coba 18 bulan -> mode 6 ke Ultra 20TB
    py g1_18m_ultra.py --dry                # Hanya cek produk dan buka layar pembayaran pertama
    py g1_18m_ultra.py --trial g1.2tb.ai.12months_eft --offer 12months-eft
    py g1_18m_ultra.py --ultra g1.ai.pro    # Ganti target ke Ultra 30TB
    py g1_18m_ultra.py --mode 5             # Ubah mode pembaruan
    py g1_18m_ultra.py --serial 127.0.0.1:<PORT>
"""
import argparse
import json
import re
import sys
import time

import ultra0_opt as U

# --------------------------- Skrip gabungan Frida ---------------------------
# __TRIAL_SKU__ / __TRIAL_OFFER__ / __ULTRA_SKU__ / __MODE__ diisi oleh Python
COMBO_JS = r"""
var dexLoader=null, ctxRef=null, clientRef=null;
var TRIAL_SKU="__TRIAL_SKU__", TRIAL_OFFER="__TRIAL_OFFER__";
var ULTRA_SKU="__ULTRA_SKU__", MODE=__MODE__;
var PHASE=0, NEW_TOKEN=null, T0=0;

function L(v){ Java.classFactory.loader=v; }
function S(o){ send(o); }

function boot(){
 Java.perform(function(){
  try{
   L(null);
   ctxRef=Java.use("android.app.ActivityThread").currentApplication().getApplicationContext();
   var DCL=Java.use("dalvik.system.DexClassLoader");
   dexLoader=DCL.$new("/data/local/tmp/module_521.apk",
      ctxRef.getCodeCacheDir().getAbsolutePath(), null, ctxRef.getClassLoader());
   L(dexLoader);
   var BC=Java.use("com.android.billingclient.api.BillingClient");
   var PUL=Java.use("com.android.billingclient.api.PurchasesUpdatedListener");
   var Lst=Java.registerClass({name:"rcU"+Date.now(), implements:[PUL], methods:{
     onPurchasesUpdated:function(r,p){
       var info={ev:"purchase_cb", code:r.getResponseCode(), msg:String(r.getDebugMessage()||"")};
       var tok=null, prods=null;
       try{
         if(p && p.size()>0){
           var PU=Java.use("com.android.billingclient.api.Purchase");
           var pu=Java.cast(p.get(0), PU);
           prods=String(pu.getProducts());
           tok=String(pu.getPurchaseToken());
           info.products=prods; info.token=tok;
         }
       }catch(e){ info.err=String(e).slice(0,120); }
       S(info);
       // Pesanan pertama sukses -> langsung kirim permintaan upgrade di proses yang sama
       if(tok && PHASE===0){ onTrialPaid(tok, prods); }
     }}});
   var b=BC.newBuilder(ctxRef); b.setListener(Lst.$new());
   try{ b.enablePendingPurchases(); }catch(e){}
   clientRef=b.build();
   var SLL=Java.use("com.android.billingclient.api.BillingClientStateListener");
   var SL=Java.registerClass({name:"rcV"+Date.now(), implements:[SLL], methods:{
     onBillingSetupFinished:function(r){
       S({ev:"setup", code:r.getResponseCode()});
       if(r.getResponseCode()===0) queryTrial();
     },
     onBillingServiceDisconnected:function(){ S({ev:"disc"}); }}});
   clientRef.startConnection(SL.$new());
  }catch(e){ S({ev:"boot_err", m:String(e).slice(0,200)}); }
 });
}

function pickOffer(pd, want){
  L(dexLoader);
  var SOD=Java.use("com.android.billingclient.api.ProductDetails$SubscriptionOfferDetails");
  var PP=Java.use("com.android.billingclient.api.ProductDetails$PricingPhase");
  var offs=pd.getSubscriptionOfferDetails();
  if(!offs) return null;
  var first=null, hit=null;
  for(var j=0;j<offs.size();j++){
    var o=Java.cast(offs.get(j), SOD);
    var oid=String(o.getOfferId());
    var ph=o.getPricingPhases().getPricingPhaseList();
    var ps=[], free=false;
    for(var k=0;k<ph.size();k++){
      var p2=Java.cast(ph.get(k), PP);
      ps.push(String(p2.getFormattedPrice())+"/"+String(p2.getBillingPeriod()));
      try{ if(Number(p2.getPriceAmountMicros())===0) free=true; }catch(e){}
    }
    S({ev:"offer", pid:String(pd.getProductId()), oid:oid, phases:ps, free:free});
    if(!first) first=o;
    if(want && oid===want) hit=o;
  }
  // Jika offer ditentukan maka wajib cocok, jika tidak kembalikan null agar tidak jatuh ke paket reguler
  if(want) return hit;
  return first;
}

function queryTrial(){
 try{
  L(dexLoader);
  var Prod=Java.use("com.android.billingclient.api.QueryProductDetailsParams$Product");
  var Params=Java.use("com.android.billingclient.api.QueryProductDetailsParams");
  var PDL=Java.use("com.android.billingclient.api.ProductDetailsResponseListener");
  var PL=Java.registerClass({name:"rcW"+Date.now(), implements:[PDL], methods:{
    onProductDetailsResponse:function(res,list){
      if(res.getResponseCode()!==0 || !list || list.size()===0){
        S({ev:"no_prod", what:"trial", code:res.getResponseCode()}); return; }
      L(dexLoader);
      var PD=Java.use("com.android.billingclient.api.ProductDetails");
      var pd=Java.cast(list.get(0), PD);
      var o=pickOffer(pd, TRIAL_OFFER);
      if(!o){ S({ev:"no_offer", what:"trial", want:TRIAL_OFFER}); return; }
      launchNew(pd, o);
    }}});
  var arr=Java.use("java.util.ArrayList").$new();
  arr.add(Prod.newBuilder().setProductId(TRIAL_SKU).setProductType("subs").build());
  L(dexLoader);
  clientRef.queryProductDetailsAsync(Params.newBuilder().setProductList(arr).build(), PL.$new());
  S({ev:"query_sent", what:"trial", sku:TRIAL_SKU});
 }catch(e){ S({ev:"query_err", m:String(e).slice(0,200)}); }
}

function getActivity(){
  L(null);
  var found=null;
  try{
    var AT=Java.use("android.app.ActivityThread");
    var ACR=Java.use("android.app.ActivityThread$ActivityClientRecord");
    var map=AT.currentActivityThread().mActivities.value;
    for(var i=0;i<map.size();i++){
      var rec=Java.cast(map.valueAt(i), ACR);
      if(!rec) continue;
      var a=null; try{ a=rec.activity.value; }catch(e){}
      if(a){ try{ if(!a.isFinishing()){ found=a; break; } }catch(e){ found=a; break; } }
    }
  }catch(e){ S({ev:"act_err", m:String(e).slice(0,120)}); }
  return found;
}

function post(params, tag){
  var act=getActivity();
  S({ev:"activity", tag:tag, a: act? String(act.getClass().getName()) : "null"});
  if(!act){ S({ev:"no_activity", tag:tag}); return; }
  L(null);
  var Handler=Java.use("android.os.Handler"); var Looper=Java.use("android.os.Looper");
  var R=Java.registerClass({name:"rcX"+tag+Date.now(), implements:[Java.use("java.lang.Runnable")], methods:{
    run:function(){
      try{
        L(dexLoader);
        var Activity=Java.use("android.app.Activity");
        var r2=clientRef.launchBillingFlow(Java.cast(act, Activity), params);
        S({ev:"launched", tag:tag, code:r2.getResponseCode(), msg:String(r2.getDebugMessage()||"")});
      }catch(e){ S({ev:"launch_err", tag:tag, m:String(e).slice(0,200)}); }
    }}});
  Handler.$new(Looper.getMainLooper()).post(R.$new());
}

// 1. Langganan baru: tanpa SubscriptionUpdateParams
function launchNew(pd, offer){
 try{
  L(dexLoader);
  var PDP=Java.use("com.android.billingclient.api.BillingFlowParams$ProductDetailsParams");
  var BFP=Java.use("com.android.billingclient.api.BillingFlowParams");
  var pdp=PDP.newBuilder().setProductDetails(pd)
      .setOfferToken(String(offer.getOfferToken())).build();
  var l=Java.use("java.util.ArrayList").$new(); l.add(pdp);
  var params=BFP.newBuilder().setProductDetailsParamsList(l).build();
  post(params, "new");
 }catch(e){ S({ev:"launch_err", tag:"new", m:String(e).slice(0,200)}); }
}

// 2. Callback pesanan pertama: langsung cek Ultra
function onTrialPaid(tok, prods){
  PHASE=1; NEW_TOKEN=tok; T0=Date.now();
  S({ev:"trial_token", token:tok, products:prods, len:tok.length, t:T0});
  queryUltra();
}

function queryUltra(){
 try{
  L(dexLoader);
  var Prod=Java.use("com.android.billingclient.api.QueryProductDetailsParams$Product");
  var Params=Java.use("com.android.billingclient.api.QueryProductDetailsParams");
  var PDL=Java.use("com.android.billingclient.api.ProductDetailsResponseListener");
  var PL=Java.registerClass({name:"rcY"+Date.now(), implements:[PDL], methods:{
    onProductDetailsResponse:function(res,list){
      if(res.getResponseCode()!==0 || !list || list.size()===0){
        S({ev:"no_prod", what:"ultra", code:res.getResponseCode()}); return; }
      L(dexLoader);
      var PD=Java.use("com.android.billingclient.api.ProductDetails");
      var pd=Java.cast(list.get(0), PD);
      var o=pickOffer(pd, "");
      if(!o){ S({ev:"no_offer", what:"ultra"}); return; }
      launchUpgrade(pd, o);
    }}});
  var arr=Java.use("java.util.ArrayList").$new();
  arr.add(Prod.newBuilder().setProductId(ULTRA_SKU).setProductType("subs").build());
  L(dexLoader);
  clientRef.queryProductDetailsAsync(Params.newBuilder().setProductList(arr).build(), PL.$new());
  S({ev:"query_sent", what:"ultra", sku:ULTRA_SKU, dt:Date.now()-T0});
 }catch(e){ S({ev:"query_err", what:"ultra", m:String(e).slice(0,200)}); }
}

// 3. Upgrade: sertakan SubscriptionUpdateParams(token baru, mode)
function launchUpgrade(pd, offer){
 try{
  L(dexLoader);
  var SUP=Java.use("com.android.billingclient.api.BillingFlowParams$SubscriptionUpdateParams");
  var sup=null;
  try{
    sup=SUP.newBuilder().setOldSkuPurchaseToken(NEW_TOKEN)
        .setReplaceSkusProrationMode(MODE).build();
    S({ev:"sup", api:"setOldSkuPurchaseToken", mode:MODE});
  }catch(e1){
    try{
      sup=SUP.newBuilder().setOldPurchaseToken(NEW_TOKEN)
          .setSubscriptionReplacementMode(MODE).build();
      S({ev:"sup", api:"setOldPurchaseToken", mode:MODE});
    }catch(e2){ S({ev:"sup_err", m:String(e2).slice(0,180)}); return; }
  }
  var PDP=Java.use("com.android.billingclient.api.BillingFlowParams$ProductDetailsParams");
  var BFP=Java.use("com.android.billingclient.api.BillingFlowParams");
  var pdp=PDP.newBuilder().setProductDetails(pd)
      .setOfferToken(String(offer.getOfferToken())).build();
  var l=Java.use("java.util.ArrayList").$new(); l.add(pdp);
  var params=BFP.newBuilder().setProductDetailsParamsList(l)
      .setSubscriptionUpdateParams(sup).build();
  post(params, "upgrade");
 }catch(e){ S({ev:"upgrade_err", m:String(e).slice(0,200)}); }
}

setTimeout(boot, 800);
"""


# --------------------------- Pembantu layar ---------------------------
def _price_of(text):
    """Ekstrak nominal tagihan hari ini dari teks layar pembayaran; None jika tidak ada"""
    m = re.search(r"今天\s*\|?\s*(JP¥|US\$|\$|¥|₺|₹)\s?([\d,]+)", text)
    if m:
        return m.group(1) + m.group(2)
    return None


def _is_cashier(text):
    return any(k in text for k in ("即将扣款", "开始日期", "免费试用", "付款后可立即使用",
                                   "订阅", "/month", "每月"))


def _tap_subscribe(timeout=40, require_free=False):
    """Tunggu layar pembayaran muncul lalu klik tombol Langganan. Mengembalikan (status_klik, teks_layar)

    Saat require_free=True, jika muncul nominal selain nol maka klik ditolak
    agar tidak salah memesan paket berbayar.
    """
    t = ""
    deadline = time.time() + timeout
    while time.time() < deadline:
        t = U.screen_text() or ""
        if "验证" in t and ("忘记了密码" in t or "Verify" in t):
            return "need_password", t
        if _is_cashier(t):
            break
        time.sleep(1.5)
    if not _is_cashier(t):
        return False, t
    if require_free:
        price = _price_of(t)
        free = bool(re.search(r"免费试用\s*\d+\s*(个月|年)", t))
        if price and not free:
            U.warn(f"Layar pembayaran meminta {price}, bukan paket gratis — klik dibatalkan")
            return "not_free", t
        if "添加信用卡" in t or "添加借记卡" in t:
            U.warn("Layar pembayaran meminta tambah kartu — paket gratis tidak cocok, klik dibatalkan")
            return "not_free", t
    hit = U.tap_button_exact("订阅", "Subscribe")
    return hit, t


def _wait_purchase_ok(timeout=60):
    """Tunggu hasil setelah mengklik tombol Langganan"""
    t = ""
    deadline = time.time() + timeout
    while time.time() < deadline:
        t = U.screen_text() or ""
        if any(k in t for k in ("已订阅", "订阅成功", "正在处理", "处理中", "完成",
                                "错误", "无法", "验证", "开启备用付款方式")):
            return t
        time.sleep(1.5)
    return t


# --------------------------- Pilih paket gratis terlama otomatis ---------------------------
# Tiap akun melihat daftar paket eft berbeda; pindai semua lalu pilih durasi gratis terlama.
EFT_MONTHS = [18, 15, 12, 6, 4, 3, 2, 1]
EFT_SIZES = ["g1.2tb.ai", "g1.2tb", "g1.play", "g1.5tb.ai", "g1.200gb", "g1.100gb"]
PERIOD_CODE = {"P1M": 1, "P2M": 2, "P3M": 3, "P4M": 4, "P6M": 6, "P1Y": 12}


def _months_of(period):
    """Konversi periode seperti P1Y3M / P13W1D / P6M ke jumlah bulan"""
    m = re.fullmatch(r"P(?:(\d+)Y)?(?:(\d+)M)?(?:(\d+)W)?(?:(\d+)D)?", period or "")
    if not m:
        return 0
    y, mo, w, d = (int(x or 0) for x in m.groups())
    return y * 12 + mo + (w * 7 + d) // 30


def probe_longest(serial=""):
    """Pindai keluarga eft, mengembalikan (sku, offerId, bulan, daftar_detail)"""
    U.ensure_adb()
    U.ensure_device(serial or None)
    U.ensure_root()
    U.ensure_network()
    U.ensure_frida_server()

    cand = []
    for base in EFT_SIZES:
        for n in EFT_MONTHS:
            cand.append(f"{base}.{n}months_eft")
    cand = list(dict.fromkeys(cand))

    U.step(f"Memindai {len(cand)} paket uji coba gratis")
    pid = U.launch_app()
    if not pid:
        U.err("Google One gagal dibuka")
        return None

    rows = []
    for i in range(0, len(cand), 24):
        part = cand[i:i + 24]
        U.SCAN_PRODUCTS = "var PRODUCTS=" + json.dumps(part) + ";"
        try:
            r = U.run_trial(pid, wait=18, plan="20x", list_only=True)
        except Exception as e:
            U.warn(f"Galat batch {e}")
            continue
        for o in r.get("offers", []):
            phases = o.get("phases") or []
            free = any(str(p.get("fmt", "")).strip() in ("免费", "Free", "JP¥0", "US$0")
                       or str(p.get("micros")) in ("0", "0.0")
                       for p in phases)
            if not free:
                continue
            first = phases[0] if phases else {}
            months = _months_of(first.get("period", ""))
            rows.append({"sku": o.get("product"), "offer": o.get("id"),
                         "months": months, "phases": phases,
                         "fmt": " → ".join(f"{p.get('fmt')}({p.get('period')})"
                                           for p in phases)})
        if (i // 24) % 2 == 1:
            pid = U.launch_app() or pid

    if not rows:
        U.warn("Akun ini tidak memiliki paket uji coba gratis")
        return None

    rows.sort(key=lambda x: (-x["months"], x["sku"]))
    print()
    print("-- Paket gratis tersedia (urut dari durasi terlama) --")
    for r_ in rows[:12]:
        print(f"  {r_['months']:>2} bln  {r_['sku']:34s} offer={str(r_['offer']):20s} {r_['fmt']}")
    best = rows[0]
    print()
    U.ok(f"Terpilih: {best['sku']} / {best['offer']} ({best['months']} bulan)")
    return best["sku"], best["offer"], best["months"], rows


# --------------------------- Alur utama ---------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trial", default="auto",
                    help="SKU uji coba gratis; auto = pilih otomatis yang terlama (default)")
    ap.add_argument("--offer", default="",
                    help="offerId uji coba gratis; diisi manual bersama --trial")
    ap.add_argument("--ultra", default="g1.20tb.v2", help="SKU target Ultra")
    ap.add_argument("--mode", type=int, default=6, help="Mode pembaruan (default 6 = dijadwalkan, hari ini 0)")
    ap.add_argument("--serial", default="")
    ap.add_argument("--password", default="", help="Kata sandi saat Play meminta verifikasi ulang")
    ap.add_argument("--dry", action="store_true", help="Hanya cek produk + buka layar pembayaran pertama, tidak klik langganan")
    ap.add_argument("--wait", type=int, default=25, help="Detik tunggu per tahap")
    a = ap.parse_args()

    import frida

    # -- auto: pindai semua paket gratis pada akun ini dan pilih yang terlama --
    if a.trial == "auto":
        picked = probe_longest(a.serial)
        if not picked:
            U.err("Akun ini tidak memiliki paket uji coba gratis, silakan coba akun lain")
            return 6
        a.trial, a.offer, _months, _rows = picked
        print()

    U.ensure_adb()
    U.ensure_device(a.serial or None)
    U.ensure_root()
    U.ensure_network()
    U.ensure_frida_server()

    print()
    print(f"  Akun       : {U.current_account()}")
    print(f"  Paket coba : {a.trial}  offer={a.offer}")
    print(f"  Target     : {a.ultra}  mode={a.mode}")
    print(f"  Mode       : {'DRY (tidak klik langganan)' if a.dry else 'Eksekusi nyata'}")
    print()

    pid = U.launch_app()
    if not pid:
        U.err("Google One gagal dibuka")
        return 2
    print(f"  app pid = {pid}")

    js = (COMBO_JS
          .replace("__TRIAL_SKU__", a.trial)
          .replace("__TRIAL_OFFER__", a.offer)
          .replace("__ULTRA_SKU__", a.ultra)
          .replace("__MODE__", str(a.mode)))

    dev = frida.get_usb_device(timeout=10)
    sess = dev.attach(pid)

    state = {"trial_token": None, "new_launched": False, "upgrade_launched": False,
             "purchase_cb": [], "errors": [], "events": []}
    t_trial = {}

    def on_msg(m, _):
        p = m.get("payload") or {}
        state["events"].append(p)
        ev = p.get("ev")
        if ev == "offer":
            mark = " [GRATIS]" if p.get("free") else ""
            U.note(f"[{p.get('pid')}] offer={p.get('oid')} "
                   f"{' -> '.join(p.get('phases') or [])}{mark}")
        elif ev == "query_sent":
            U.note(f"Query {p.get('what')} -> {p.get('sku')}  dt={p.get('dt', 0)}ms")
        elif ev == "launched":
            tag = p.get("tag")
            if p.get("code") == 0:
                U.ok(f"Layar pembayaran terbuka [{tag}]")
                if tag == "new":
                    state["new_launched"] = True
                elif tag == "upgrade":
                    state["upgrade_launched"] = True
            else:
                U.warn(f"Layar pembayaran gagal dibuka [{tag}] code={p.get('code')} {p.get('msg','')}")
        elif ev == "purchase_cb":
            state["purchase_cb"].append(p)
            U.note(f"purchase_cb code={p.get('code')} products={p.get('products')}")
        elif ev == "trial_token":
            state["trial_token"] = p.get("token")
            t_trial["ts"] = time.time()
            U.ok(f"* Token pesanan pertama diterima ({p.get('len')}B) -> langsung kirim pesanan upgrade")
        elif ev == "sup":
            U.note(f"Parameter upgrade {p.get('api')} mode={p.get('mode')}")
        elif ev and ("err" in ev or ev.startswith("no_")):
            state["errors"].append(p)
            U.warn(f"{ev}: {p.get('m') or p}")

    sc = sess.create_script(js)
    sc.on("message", on_msg)
    sc.load()

    try:
        # -- Tahap 1: tunggu layar pembayaran pertama --
        U.step(f"Menunggu layar pembayaran uji coba gratis ({a.trial}, {a.wait} dtk)")
        time.sleep(a.wait)

        if not state["new_launched"]:
            txt = U.screen_text() or ""
            U.warn(f"Layar pembayaran tidak terbuka, halaman saat ini: {txt[:200]}")

        if a.dry:
            txt = U.screen_text() or ""
            print()
            print("-- Layar Pembayaran Uji Coba --")
            print("  " + txt[:600])
            print()
            print("Mode DRY, tombol langganan tidak diklik.")
            return 0

        # -- Klik tombol Langganan pertama --
        U.step("Klik tombol Langganan (paket uji coba gratis)")
        hit, txt = _tap_subscribe(timeout=30, require_free=True)
        if hit == "need_password":
            if a.password:
                U.handle_verify(a.password)
                time.sleep(4)
                hit, txt = _tap_subscribe(timeout=25, require_free=True)
            else:
                U.err("Play meminta kata sandi, tambahkan --password lalu jalankan ulang")
                return 3
        if hit == "not_free":
            U.err(f"Akun ini tidak memenuhi syarat paket uji coba gratis {a.trial} / offer={a.offer}")
            print("  Halaman:", (txt or "")[:400])
            print()
            print("  Penyebab umum:")
            print("    · Akun pernah berlangganan Google One sebelumnya sehingga tidak lagi berhak atas uji coba gratis")
            print("    · offerId tersebut sudah tidak aktif")
            print("    · Wilayah akun tidak mendukung paket ini")
            print("  Silakan coba akun lain yang belum pernah berlangganan.")
            return 5
        if not hit:
            U.err("Tombol Langganan tidak ditemukan")
            print("  Halaman:", (txt or "")[:300])
            return 4
        U.ok("Tombol Langganan diklik")
        print("  Tagihan hari ini:", _price_of(txt) or "(tidak ada / gratis)")

        # -- Tahap 2: tunggu JS mengirim permintaan upgrade --
        U.step("Menunggu callback pesanan pertama + permintaan upgrade otomatis (maks 60 dtk)")
        deadline = time.time() + 60
        while time.time() < deadline:
            time.sleep(1)
            if state["trial_token"] and state["upgrade_launched"]:
                break
            # Di tengah proses mungkin muncul dialog sandi / metode pembayaran cadangan
            t = U.screen_text() or ""
            if "验证" in t and a.password:
                U.handle_verify(a.password)
            elif "开启备用付款方式" in t:
                U.sh("shell", "input keyevent KEYCODE_BACK")
                time.sleep(1)

        if state["trial_token"]:
            U.ok(f"Token pesanan pertama tertangkap: {state['trial_token'][:40]}...")
        else:
            U.warn("Token pesanan pertama tidak tertangkap — pesanan mungkin gagal")

        if not state["upgrade_launched"]:
            txt = U.screen_text() or ""
            U.warn(f"Layar pembayaran upgrade tidak terbuka, halaman saat ini: {txt[:250]}")
            # Cadangan: kirim ulang dari sisi Python
            if state["trial_token"]:
                U.step("Cadangan: kirim ulang upgrade mode %d dari Python" % a.mode)
                try:
                    r = U.run_upgrade(pid, a.ultra, state["trial_token"],
                                      mode=a.mode, offer_id="", wait=18)
                    if (r.get("launched") or {}).get("code") == 0:
                        state["upgrade_launched"] = True
                        U.ok("Layar pembayaran upgrade cadangan berhasil dibuka")
                except Exception as e:
                    U.warn(f"Upaya cadangan gagal: {e}")

        # -- Tahap 3: klik tombol Langganan kedua --
        if state["upgrade_launched"]:
            U.step("Menunggu layar pembayaran upgrade tampil")
            time.sleep(4)
            txt = U.screen_text() or ""
            print()
            print("-- Layar Pembayaran Upgrade --")
            print("  " + txt[:600])
            print()
            hit2, txt2 = _tap_subscribe(timeout=25)
            if hit2 == "need_password" and a.password:
                U.handle_verify(a.password)
                time.sleep(4)
                hit2, txt2 = _tap_subscribe(timeout=25)
            if hit2 and hit2 != "need_password":
                U.ok("Tombol Langganan kedua diklik")
                res = _wait_purchase_ok(timeout=45)
                print()
                print("-- Halaman Hasil --")
                print("  " + (res or "")[:500])
            else:
                U.warn("Tombol Langganan kedua tidak terklik, layar dibiarkan terbuka untuk konfirmasi manual")

    finally:
        try:
            sess.detach()
        except Exception:
            pass

    print()
    print("========== Ringkasan ==========")
    print(f"  Token awal     : {(state['trial_token'] or 'tidak ada')[:50]}")
    print(f"  Upgrade dibuka : {state['upgrade_launched']}")
    if t_trial.get("ts"):
        print(f"  Waktu callback : {time.strftime('%H:%M:%S', time.localtime(t_trial['ts']))}")
    print(f"  Galat          : {[e.get('ev') for e in state['errors']]}")
    print()
    print("  Periksa: https://play.google.com/store/account/subscriptions")
    json.dump(state, open("g1_18m_ultra_result.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1, default=str)
    print("  Tersimpan di g1_18m_ultra_result.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
