#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
megacart.py — Masukkan semua paket gratis ke dalam satu keranjang dan buka layar pembayaran sekaligus

Cara kerja:
  launchBillingFlow milik Play Billing menerima beberapa ProductDetailsParams,
  masing-masing mewakili satu item di keranjang dengan offerToken sendiri.
  Selama akun memiliki promo tersebut di pool-nya, Play akan menghitung total pesanan menjadi 0.

Penggunaan:
  python megacart.py --list                     Tampilkan semua kandidat
  python megacart.py --sheet                    Buka layar pembayaran (tidak klik langganan)
  python megacart.py --sheet --safe             Hanya gunakan 5 paket yang tidak bentrok
  python megacart.py --sheet --sku g1.play.helium,g1.2tb.ai.subs_variant
  python megacart.py --sheet --serial <SERIAL>
  python megacart.py --sheet --wait 30

Catatan:
  · Beberapa SKU dalam lini produk yang sama akan muncul dengan nama duplikat dan dapat bentrok saat pembayaran
  · Mode --safe hanya memilih satu paket gratis terlama dari setiap lini produk
  · Skrip ini hanya membuka layar pembayaran, tidak pernah mengklik tombol Langganan secara otomatis
"""
import argparse
import json
import re
import subprocess
import sys
import time

import ultra0_opt as U

# ---------------------------------------------------------------- Daftar kandidat
# Format: SKU -> (offer id yang diharapkan, deskripsi, lini produk)
CATALOG = {
    # AI Plus 400GB (helium)
    "g1.play.helium":            ("eft-12mo",      "AI Plus 400GB · Gratis 12 bulan", "helium"),
    "g1.play.helium.student":    ("eft-12mo",      "AI Plus 400GB Pelajar · Gratis 12 bulan", "helium"),
    # AI Plus 2TB
    "g1.play.2tb.ai":            ("eft-3mo",       "AI Plus 2TB · Gratis 3 bulan", "plus2tb"),
    # AI Pro 5TB (beberapa jalur promo terpisah)
    "g1.2tb.ai.subs_variant":    ("12months-eft",  "AI Pro 5TB · Gratis 12 bulan", "pro"),
    "g1.2tb.ai.12months_eft":    ("eft-12months",  "AI Pro 5TB · Gratis 12 bulan (cadangan 1)", "pro"),
    "g1.2tb.ai.4months_eft":     ("eft-4months",   "AI Pro 5TB · Gratis 4 bulan", "pro"),
    "g1.2tb.ai.3months_eft":     ("eft-3months",   "AI Pro 5TB · Gratis 3 bulan", "pro"),
    "g1.2tb.ai.2months_eft":     ("eft-2months",   "AI Pro 5TB · Gratis 2 bulan", "pro"),
    # Penyimpanan saja
    "g1.2tb.1year_eft":          ("freetrial",     "Penyimpanan 2TB · Gratis 1 tahun", "sto2tb"),
    "g1.2tb.3months_eft":        ("freetrial",     "Penyimpanan 2TB · Gratis 3 bulan", "sto2tb"),
    "g1.2tb.1month_eft":         ("freetrial",     "Penyimpanan 2TB · Gratis 1 bulan", "sto2tb"),
    "g1.30gb.1month_eft":        ("eft-1month",    "Penyimpanan 30GB · Gratis 1 bulan", "sto30gb"),
}

# --safe: hanya pilih satu per lini produk (prioritas urutan atas)
SAFE_PICK = {
    "helium":  "g1.play.helium",
    "plus2tb": "g1.play.2tb.ai",
    "pro":     "g1.2tb.ai.subs_variant",
    "sto2tb":  "g1.2tb.1year_eft",
    "sto30gb": "g1.30gb.1month_eft",
}

JS = r"""
var dexLoader=null, ctxRef=null, clientRef=null;
var PRODUCTS=__PRODUCTS__;
var WANT=__WANT__;
function L(v){ Java.classFactory.loader=v; }
function S(o){ send(o); }
function getActivity(){
  L(null); var f=null;
  try{ var AT=Java.use("android.app.ActivityThread");
    var ACR=Java.use("android.app.ActivityThread$ActivityClientRecord");
    var at=AT.currentActivityThread(); var m=at.mActivities.value; var n=m.size();
    for(var i=0;i<n;i++){ var r=Java.cast(m.valueAt(i),ACR); if(!r) continue;
      var a=null; try{a=r.activity.value;}catch(e){}
      if(a){ try{ if(!a.isFinishing()){f=a;break;} }catch(e){f=a;break;} } }
  }catch(e){}
  return f;
}
function boot(){ Java.perform(function(){
  try{
   L(null);
   ctxRef=Java.use("android.app.ActivityThread").currentApplication().getApplicationContext();
   var DCL=Java.use("dalvik.system.DexClassLoader");
   var parent=ctxRef.getClassLoader();
   try{ var g=ctxRef.createPackageContext("com.google.android.gms",0).getClassLoader(); if(g) parent=g; }catch(e){}
   dexLoader=DCL.$new("/data/local/tmp/module_521.apk", ctxRef.getCodeCacheDir().getAbsolutePath(), null, parent);
   L(dexLoader);
   var BC=Java.use("com.android.billingclient.api.BillingClient");
   var PUL=Java.use("com.android.billingclient.api.PurchasesUpdatedListener");
   var Lst=Java.registerClass({name:"mg.A"+Date.now(), implements:[PUL], methods:{
     onPurchasesUpdated:function(r,p){
       var info={ev:"purchase_cb", code:r.getResponseCode()};
       try{ if(p && p.size()>0){
         var PU=Java.use("com.android.billingclient.api.Purchase");
         var pu=Java.cast(p.get(0),PU);
         info.products=String(pu.getProducts());
       } }catch(e){}
       S(info);
     }}});
   var b=BC.newBuilder(ctxRef); b.setListener(Lst.$new());
   try{ b.enablePendingPurchases(); }catch(e){}
   clientRef=b.build();
   var SLL=Java.use("com.android.billingclient.api.BillingClientStateListener");
   var SL=Java.registerClass({name:"mg.B"+Date.now(), implements:[SLL], methods:{
     onBillingSetupFinished:function(r){ if(r.getResponseCode()===0) query(); else S({ev:"setup_fail",code:r.getResponseCode()}); },
     onBillingServiceDisconnected:function(){ S({ev:"disc"}); }}});
   clientRef.startConnection(SL.$new());
  }catch(e){ S({ev:"boot_err", m:String(e).slice(0,180)}); }
});}
function query(){ try{
  L(dexLoader);
  var Prod=Java.use("com.android.billingclient.api.QueryProductDetailsParams$Product");
  var Params=Java.use("com.android.billingclient.api.QueryProductDetailsParams");
  var PDL=Java.use("com.android.billingclient.api.ProductDetailsResponseListener");
  var PL=Java.registerClass({name:"mg.C"+Date.now(), implements:[PDL], methods:{
    onProductDetailsResponse:function(res,list){
      S({ev:"pd", code:res.getResponseCode(), n:(list?list.size():0)});
      if(res.getResponseCode()!==0 || !list) return;
      L(dexLoader);
      var PD=Java.use("com.android.billingclient.api.ProductDetails");
      var pds={};
      for(var i=0;i<list.size();i++){ var pd=Java.cast(list.get(i),PD); pds[String(pd.getProductId())]=pd; }
      launch(pds);
    }}});
  var arr=Java.use("java.util.ArrayList").$new();
  for(var i=0;i<PRODUCTS.length;i++){
    arr.add(Prod.newBuilder().setProductId(PRODUCTS[i]).setProductType("subs").build());
  }
  clientRef.queryProductDetailsAsync(Params.newBuilder().setProductList(arr).build(), PL.$new());
}catch(e){ S({ev:"query_err", m:String(e).slice(0,180)}); }}
function launch(pds){ try{
  L(dexLoader);
  var PDP=Java.use("com.android.billingclient.api.BillingFlowParams$ProductDetailsParams");
  var BFP=Java.use("com.android.billingclient.api.BillingFlowParams");
  var SOD=Java.use("com.android.billingclient.api.ProductDetails$SubscriptionOfferDetails");
  var PP=Java.use("com.android.billingclient.api.ProductDetails$PricingPhase");
  var l=Java.use("java.util.ArrayList").$new();
  for(var i=0;i<PRODUCTS.length;i++){
    var pid=PRODUCTS[i];
    var pd=pds[pid];
    if(!pd){ S({ev:"skip", product:pid, why:"Produk tidak ditemukan"}); continue; }
    var offs=pd.getSubscriptionOfferDetails();
    if(!offs || offs.size()===0){ S({ev:"skip", product:pid, why:"Tidak ada offer"}); continue; }
    var want=WANT[pid]||"";
    var tok="", got="", fmt="";
    for(var j=0;j<offs.size();j++){
      var o=Java.cast(offs.get(j),SOD);
      if(String(o.getOfferId())===want){
        tok=String(o.getOfferToken()); got=String(o.getOfferId());
        var ph=o.getPricingPhases().getPricingPhaseList();
        fmt=String(Java.cast(ph.get(0),PP).getFormattedPrice());
        break;
      }
    }
    if(!tok){
      for(var j=0;j<offs.size();j++){
        var o=Java.cast(offs.get(j),SOD);
        var ph=o.getPricingPhases().getPricingPhaseList();
        var first=Java.cast(ph.get(0),PP);
        if(String(first.getPriceAmountMicros())==="0"){
          tok=String(o.getOfferToken()); got=String(o.getOfferId());
          fmt=String(first.getFormattedPrice());
          break;
        }
      }
    }
    if(!tok){ S({ev:"skip", product:pid, why:"Tidak ada offer gratis"}); continue; }
    S({ev:"add", product:pid, offer:got, price:fmt});
    l.add(PDP.newBuilder().setProductDetails(pd).setOfferToken(tok).build());
  }
  S({ev:"cart", n:l.size()});
  if(l.size()===0){ S({ev:"empty"}); return; }
  var params=BFP.newBuilder().setProductDetailsParamsList(l).build();
  var act=getActivity(); if(!act){ S({ev:"no_activity"}); return; }
  L(null);
  var H=Java.use("android.os.Handler"), Lo=Java.use("android.os.Looper");
  var R=Java.registerClass({name:"mg.R"+Date.now(), implements:[Java.use("java.lang.Runnable")], methods:{
    run:function(){ try{ L(dexLoader); var A=Java.use("android.app.Activity");
      var r2=clientRef.launchBillingFlow(Java.cast(act,A), params);
      S({ev:"launched", code:r2.getResponseCode(), msg:String(r2.getDebugMessage()||"")});
    }catch(e){ S({ev:"launch_err", m:String(e).slice(0,250)}); } }}});
  H.$new(Lo.getMainLooper()).post(R.$new());
}catch(e){ S({ev:"prep_err", m:String(e).slice(0,250)}); }}
var t=0; var iv=setInterval(function(){
  try{ L(null); var a=Java.use("android.app.ActivityThread").currentApplication(); t++;
    if(a||t>10){ clearInterval(iv); boot(); }
  }catch(e){ t++; if(t>10){ clearInterval(iv); try{boot();}catch(e2){} } }
},400);
"""


def pick_skus(mode_safe, explicit):
    if explicit:
        out = []
        for s in explicit:
            s = s.strip()
            if s and s in CATALOG:
                out.append(s)
            elif s:
                print(f"  ⚠️ SKU tidak dikenal diabaikan: {s}")
        return out
    if mode_safe:
        return list(SAFE_PICK.values())
    return list(CATALOG.keys())


def dump_ui():
    U.sh("shell", "uiautomator dump /sdcard/mg.xml >/dev/null 2>&1")
    try:
        r = subprocess.run(
            [U.ADB, "-s", U.SERIAL, "shell", "cat", "/sdcard/mg.xml"],
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=30,
        )
        return r.stdout or ""
    except Exception:
        return ""


def main():
    ap = argparse.ArgumentParser(description="Masukkan beberapa paket gratis ke dalam satu keranjang")
    ap.add_argument("--list", action="store_true", help="Tampilkan daftar kandidat SKU")
    ap.add_argument("--sheet", action="store_true", help="Buka layar pembayaran (tidak klik langganan)")
    ap.add_argument("--safe", action="store_true", help="Hanya pilih satu paket terlama di tiap lini produk")
    ap.add_argument("--sku", default="", help="Tentukan SKU, dipisahkan koma")
    ap.add_argument("--serial", default="", help="Nomor seri perangkat")
    ap.add_argument("--wait", type=int, default=22, help="Detik tunggu setelah membuka layar pembayaran")
    a = ap.parse_args()

    if a.list or not a.sheet:
        print("SKU yang tersedia:")
        for sku, (oid, desc, line) in CATALOG.items():
            print(f"  {sku:28s} {oid:14s} [{line:8s}] {desc}")
        print("\nMode --safe akan memilih:")
        for line, sku in SAFE_PICK.items():
            print(f"  [{line:8s}] {sku}")
        print("\nPenggunaan: python megacart.py --sheet [--safe] [--serial XXX]")
        return 0

    explicit = [s for s in a.sku.split(",") if s.strip()]
    skus = pick_skus(a.safe, explicit)
    if not skus:
        print("Tidak ada SKU yang dapat digunakan")
        return 1

    serial = a.serial or "127.0.0.1:<PORT>"
    U.ensure_adb()
    U.SERIAL = serial
    print(f"Perangkat: {serial}")
    print(f"Akun     : {U.current_account()}")
    print(f"Mode     : {'Aman (satu per lini)' if a.safe else 'Semua'}")
    print(f"SKU      : {len(skus)} item")
    for s in skus:
        print(f"  · {s:28s} {CATALOG[s][1]}")

    U.ensure_module_apk()
    pid = U.launch_app()
    if not pid:
        print("Gagal membuka aplikasi")
        return 1
    print(f"\napp pid: {pid}")

    import frida
    _orig = frida.get_usb_device

    def _patched(timeout=10, **kw):
        try:
            return frida.get_device(serial, timeout=timeout)
        except Exception:
            return _orig(timeout=timeout, **kw)

    frida.get_usb_device = _patched
    dev = frida.get_device(serial, timeout=10)
    sess = dev.attach(pid)

    want = {s: CATALOG[s][0] for s in skus}
    js = JS.replace("__PRODUCTS__", json.dumps(skus)).replace("__WANT__", json.dumps(want))

    def on_msg(m, _d):
        p = m.get("payload") or {}
        ev = p.get("ev", "?")
        if ev == "add":
            print(f"  + {p.get('product'):28s} offer={p.get('offer'):14s} {p.get('price')}")
        elif ev == "skip":
            print(f"  - {p.get('product'):28s} dilewati: {p.get('why')}")
        elif ev == "cart":
            print(f"\n  Keranjang: {p.get('n')} item")
        elif ev == "pd":
            print(f"  Query code={p.get('code')} mengembalikan {p.get('n')} item")
        elif ev == "launched":
            print(f"  >>> Layar pembayaran dibuka code={p.get('code')} {p.get('msg')!r}")
        elif ev == "empty":
            print("  Keranjang kosong")
        elif ev == "purchase_cb":
            print(f"  Callback pembelian code={p.get('code')} products={p.get('products')}")
        elif "err" in ev:
            print(f"  !! {ev}: {p.get('m')}")

    sc = sess.create_script(js)
    sc.on("message", on_msg)
    sc.load()
    time.sleep(a.wait)
    try:
        sess.detach()
    except Exception:
        pass

    time.sleep(3)
    xml = dump_ui()
    txts = [x for x in re.findall(r'text="([^"]+)"', xml) if x.strip()]
    page = " | ".join(dict.fromkeys(txts))
    print("\n=== Layar Pembayaran ===")
    print(page[:900] if page else "(halaman tidak terbaca)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
