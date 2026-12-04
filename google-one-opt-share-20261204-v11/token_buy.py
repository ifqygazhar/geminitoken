#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
token_buy.py — Membuka layar pembayaran di Android menggunakan offer token preset dari ekstensi plug_optimized

Cara kerja:
  launchBillingFlow milik Play Billing membutuhkan sebuah offerToken.
  Jika akun tidak memiliki offer di katalog, token yang diambil dari ekstensi web
  dimasukkan langsung ke ProductDetailsParams.setOfferToken().

Penggunaan:
  python token_buy.py --list
  python token_buy.py --pull ultra30tb_1m
  python token_buy.py --pull ultra30tb_1m --serial 127.0.0.1:<PORT>
"""
import argparse
import json
import sys
import time

import ultra0_opt as U

# TOKENS dari plug_optimized/presets.js
TOKENS = {
    "ultra20tb_12m": "<TOKEN-REDACTED>",
    "ultra20tb_6m":  "<TOKEN-REDACTED>",
    "ultra20tb_3m":  "<TOKEN-REDACTED>",
    "ultra20tb_1m":  "<TOKEN-REDACTED>",
    "ultra30tb_12m": "<TOKEN-REDACTED>",
    "ultra30tb_6m":  "<TOKEN-REDACTED>",
    "ultra30tb_3m":  "<TOKEN-REDACTED>",
    "ultra30tb_1m":  "<TOKEN-REDACTED>",
}

SKUS = {
    "ultra20tb_12m": "g1.play.20tb",
    "ultra20tb_6m":  "g1.play.20tb",
    "ultra20tb_3m":  "g1.play.20tb",
    "ultra20tb_1m":  "g1.play.20tb",
    "ultra30tb_12m": "g1.play.ai.pro",
    "ultra30tb_6m":  "g1.play.ai.pro",
    "ultra30tb_3m":  "g1.play.ai.pro",
    "ultra30tb_1m":  "g1.play.ai.pro",
}

JS = r"""
var dexLoader=null, ctxRef=null, clientRef=null;
var TARGET_SKU="__SKU__";
var OFFER_TOKEN="__TOKEN__";
function L(v){ Java.classFactory.loader=v; }
function S(o){ send(o); }

function getActivity(){
  L(null);
  var found=null;
  try{
    var AT=Java.use("android.app.ActivityThread");
    var ACR=Java.use("android.app.ActivityThread$ActivityClientRecord");
    var at=AT.currentActivityThread();
    var map=at.mActivities.value;
    var n=map.size();
    for(var i=0;i<n;i++){
      var rec=Java.cast(map.valueAt(i), ACR);
      if(!rec) continue;
      var a=null;
      try{ a=rec.activity.value; }catch(e){}
      if(a){ try{ if(!a.isFinishing()){ found=a; break; } }catch(e){ found=a; break; } }
    }
  }catch(e){ S({ev:"act_err", m:String(e).slice(0,120)}); }
  return found;
}

function boot(){
 Java.perform(function(){
  try{
   L(null);
   ctxRef=Java.use("android.app.ActivityThread").currentApplication().getApplicationContext();
   var DexClassLoader=Java.use("dalvik.system.DexClassLoader");
   // Billing 5.2.1 bergantung pada paket play_billing GMS, parent loader harus dari GMS
   var parent=ctxRef.getClassLoader();
   try{
     var gmsCtx=ctxRef.createPackageContext("com.google.android.gms", 0);
     var gl=gmsCtx.getClassLoader();
     if(gl){ parent=gl; S({ev:"parent", p:"gms"}); }
   }catch(e){ S({ev:"parent", p:"app"}); }
   dexLoader=DexClassLoader.$new("/data/local/tmp/module_521.apk",
      ctxRef.getCodeCacheDir().getAbsolutePath(), null, parent);
   L(dexLoader);
   var BillingClient=Java.use("com.android.billingclient.api.BillingClient");
   var PUL=Java.use("com.android.billingclient.api.PurchasesUpdatedListener");
   var Lst=Java.registerClass({name:"tk.A"+Date.now(), implements:[PUL], methods:{
     onPurchasesUpdated:function(r,p){
       var info={ev:"purchase_cb", code:r.getResponseCode(), msg:String(r.getDebugMessage()||"")};
       try{
         if(p && p.size()>0){
           var PU=Java.use("com.android.billingclient.api.Purchase");
           var pu=Java.cast(p.get(0), PU);
           info.products=String(pu.getProducts());
           info.token=String(pu.getPurchaseToken());
           info.state=String(pu.getPurchaseState());
         }
       }catch(e){ info.err=String(e).slice(0,140); }
       S(info);
     }}});
   var b=BillingClient.newBuilder(ctxRef);
   b.setListener(Lst.$new());
   try{ b.enablePendingPurchases(); }catch(e){}
   clientRef=b.build();
   var SLL=Java.use("com.android.billingclient.api.BillingClientStateListener");
   var SL=Java.registerClass({name:"tk.B"+Date.now(), implements:[SLL], methods:{
     onBillingSetupFinished:function(r){ S({ev:"setup", code:r.getResponseCode()});
        if(r.getResponseCode()===0) query(); },
     onBillingServiceDisconnected:function(){ S({ev:"disc"}); }}});
   clientRef.startConnection(SL.$new());
  }catch(e){ S({ev:"boot_err", m:String(e).slice(0,200)}); }
 });
}

function query(){
 try{
  L(dexLoader);
  var Prod=Java.use("com.android.billingclient.api.QueryProductDetailsParams$Product");
  var Params=Java.use("com.android.billingclient.api.QueryProductDetailsParams");
  var PDL=Java.use("com.android.billingclient.api.ProductDetailsResponseListener");
  var PL=Java.registerClass({name:"tk.C"+Date.now(), implements:[PDL], methods:{
    onProductDetailsResponse:function(res,list){
      S({ev:"pd", code:res.getResponseCode(), n:(list?list.size():0)});
      if(res.getResponseCode()!==0 || !list || list.size()===0){ S({ev:"no_pd"}); return; }
      L(dexLoader);
      var PD=Java.use("com.android.billingclient.api.ProductDetails");
      var pd=Java.cast(list.get(0), PD);
      S({ev:"got_pd", product:String(pd.getProductId())});
      // Daftar offer bawaan (mungkin kosong)
      try{
        var offs=pd.getSubscriptionOfferDetails();
        S({ev:"native_offers", n:(offs?offs.size():0)});
      }catch(e){}
      launch(pd);
    }}});
  var prod=Prod.newBuilder().setProductId(TARGET_SKU)
      .setProductType("subs").build();
  var l=Java.use("java.util.ArrayList").$new(); l.add(prod);
  L(dexLoader);
  clientRef.queryProductDetailsAsync(Params.newBuilder().setProductList(l).build(), PL.$new());
 }catch(e){ S({ev:"query_err", m:String(e).slice(0,200)}); }
}

function launch(pd){
 try{
  L(dexLoader);
  var PDP=Java.use("com.android.billingclient.api.BillingFlowParams$ProductDetailsParams");
  var BFP=Java.use("com.android.billingclient.api.BillingFlowParams");
  var pdp=PDP.newBuilder().setProductDetails(pd)
      .setOfferToken(OFFER_TOKEN).build();
  S({ev:"pdp_built", tokenLen:String(OFFER_TOKEN).length});
  var l=Java.use("java.util.ArrayList").$new(); l.add(pdp);
  var params=BFP.newBuilder().setProductDetailsParamsList(l).build();
  var act=getActivity();
  if(!act){ S({ev:"no_activity"}); return; }
  S({ev:"activity", a:String(act.getClass().getName())});
  L(null);
  var Handler=Java.use("android.os.Handler"); var Looper=Java.use("android.os.Looper");
  var R=Java.registerClass({name:"tk.R"+Date.now(), implements:[Java.use("java.lang.Runnable")], methods:{
    run:function(){
      try{
        L(dexLoader);
        var Activity=Java.use("android.app.Activity");
        var r2=clientRef.launchBillingFlow(Java.cast(act, Activity), params);
        S({ev:"launched", code:r2.getResponseCode(), msg:String(r2.getDebugMessage()||"")});
      }catch(e){ S({ev:"launch_err", m:String(e).slice(0,250)}); }
    }}});
  Handler.$new(Looper.getMainLooper()).post(R.$new());
 }catch(e){ S({ev:"launch_prep_err", m:String(e).slice(0,250)}); }
}

var __t=0;
var iv=setInterval(function(){
  try{
    L(null);
    var a=Java.use("android.app.ActivityThread").currentApplication();
    __t++;
    if(a || __t>10){ clearInterval(iv); S({ev:"boot_start", app:!!a}); boot(); }
  }catch(e){
    __t++;
    if(__t>10){ clearInterval(iv); try{ boot(); }catch(e2){ S({ev:"boot_fail", m:String(e2).slice(0,160)}); } }
  }
},400);
"""


def run(serial, preset, wait=30):
    U.ensure_adb()
    U.SERIAL = serial
    sku = SKUS[preset]
    token = TOKENS[preset]
    print(f"Perangkat : {serial}")
    print(f"Preset    : {preset}")
    print(f"Produk    : {sku}")
    print(f"token     : {token[:40]}... ({len(token)} karakter)")
    print()

    U.ensure_module_apk()
    pid = U.launch_app()
    if not pid:
        print("Gagal membuka aplikasi")
        return 1
    print(f"app pid: {pid}")

    import frida
    # Jika perangkat fisik dan emulator terhubung bersamaan, pilih berdasarkan serial
    dev = None
    try:
        dev = frida.get_device(serial, timeout=10)
    except Exception:
        pass
    if dev is None:
        dev = frida.get_usb_device(timeout=10)
    print(f"Perangkat frida: {dev.id}")
    sess = dev.attach(pid)
    js = JS.replace("__SKU__", sku).replace("__TOKEN__", token)

    events = []

    def on_msg(m, _):
        p = m.get("payload") or {}
        events.append(p)
        ev = p.get("ev", "?")
        if ev == "setup":
            print(f"  BillingClient setup code={p.get('code')}")
        elif ev == "pd":
            print(f"  Query produk code={p.get('code')} mengembalikan {p.get('n')} item")
        elif ev == "native_offers":
            print(f"  Jumlah offer bawaan={p.get('n')} (0 berarti tidak ada promo di katalog)")
        elif ev == "got_pd":
            print(f"  ProductDetails diterima: {p.get('product')}")
        elif ev == "launched":
            print(f"  >>> Layar pembayaran dibuka code={p.get('code')} msg={p.get('msg')!r}")
        elif ev in ("launch_err", "launch_prep_err", "query_err", "boot_err"):
            print(f"  !! {ev}: {p.get('m')}")
        elif ev == "purchase_cb":
            print(f"  purchase_cb code={p.get('code')} products={p.get('products')}")

    sc = sess.create_script(js)
    sc.on("message", on_msg)
    sc.load()
    time.sleep(wait)
    try:
        sess.detach()
    except Exception:
        pass
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true", help="Tampilkan semua preset")
    ap.add_argument("--pull", default="", help="Buka layar pembayaran untuk preset tertentu")
    ap.add_argument("--serial", default="", help="Nomor seri perangkat")
    ap.add_argument("--wait", type=int, default=30)
    a = ap.parse_args()

    if a.list or not a.pull:
        print("Preset tersedia:")
        for k in TOKENS:
            print(f"  {k:16s}  {SKUS[k]}")
        print("\nPenggunaan: python token_buy.py --pull ultra30tb_1m --serial 127.0.0.1:<PORT>")
        return 0

    if a.pull not in TOKENS:
        print(f"Preset tidak dikenal: {a.pull}, gunakan --list untuk melihat pilihan")
        return 1

    serial = a.serial or U.pick_serial()
    return run(serial, a.pull, a.wait)


if __name__ == "__main__":
    sys.exit(main())
