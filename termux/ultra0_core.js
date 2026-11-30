// ultra0_core.js - Core Frida hook untuk Android Termux (tanpa Python)
// Dikonfigurasi oleh _termux_common.sh melalui variabel global CFG_*

var TOKENS = {
  "ultra20tb_12m": "AYrTWi65Jbm3KRubLXLLA3Re29zKibSnRbvAJEPfxEIVs/d57w8vEhsU7hSkSAfGyjZH8B7/5aj5UTlidbsEwUH8aPN2RTA6pKiltA==",
  "ultra20tb_6m":  "AYrTWi6lMoHTB2cVb1VC+i3DHvfp1Q9VGblBeF9b1+O8e5+kNws87YdcgNEUJOuHJDp/mitKx1KmBCYurbXIubpM50o4AqgcBB3gMGk85mQ=",
  "ultra20tb_3m":  "AYrTWi6sldhCH+REVXA3inXWB+LuAvtnSPYHMvhbqKmv3TRdQPhoynS4ZTLxPEiaNGnaAmDTqliYzrLwJ3Aq49Vi9ktjNP+xcTF5R9Yn1MQ=",
  "ultra20tb_1m":  "AYrTWi5QWD5gc0ZxMJHAAUvXbYRFJgI6w5vnF9PKIFg1DFQML36iijrmN5Vum7u9ty2JnHvt9JFLgsfGKwScJcfZaKttqn0hSX4Fnpdn9No=",
  "ultra30tb_12m": "AYrTWi51Eo3HG0tq1J6SYr4u3FDCCxb6xSEEWHskaFwSA7Vn4y+Lfqlfy+Lbkx2T/xPi4uCRB71ZIn+weD0kHZsMgS6ogUiZ8hG9SA==",
  "ultra30tb_6m":  "AYrTWi5hXUkLGa1e7nBstxl4Z3cUcYWzHF38Xks304ClJj8yVxeFCwDg/pJg82w8w9xHsk8Wl5WNhYKk26LB9besC0kYJ6AvlXapJA==",
  "ultra30tb_3m":  "AYrTWi4iJ8AzqZkDL53g/dcS7g93mZgiEBJANI0lOucBiUITWEYqCiwLsIXY7P62rmMWb+wFR4WW9tQlFrskR67oCzzwVHghPSs29w==",
  "ultra30tb_1m":  "AYrTWi7nBQ2Zn0z4s+QJOwg9kQRwH3+z+HXpzRqw9IIU4/C48vPvjH32Bub8SHrWq3YX+yI4g1wJgviYiLCobJNqc9DqRd9WZnDdaQ==",
  "ultra20tb_1m_yt": "AYrTWi5QWD5gc0ZxMJHAAUvXbYRFJgI6w5vnF9PKIFg1DFQML36iijrmN5Vum7u9ty2JnHvt9JFLgsfGKwScJcfZaKttqn0hSX4Fnpdn9No=",
  "ultra30tb_1m_yt": "AYrTWi7nBQ2Zn0z4s+QJOwg9kQRwH3+z+HXpzRqw9IIU4/C48vPvjH32Bub8SHrWq3YX+yI4g1wJgviYiLCobJNqc9DqRd9WZnDdaQ==",
  "pro_3m_eft2":   "AYrTWi4K+soBlKJFw0Au1BJK9CZDhEK2+7OKDsdaZALnZU5pSgCGfj/o2GlyIDlitUafgq0Q6BYIJb30XdJvdZZSfkEy+zPvdSrEzFbhefo=",
  "yt":            "AVbCH/eW4Nfp8KBl0zlm7x9PhaiCvpnqwUuL2D8NFPBQgmM9+HuYS1h2xH5lLWU/BsBj775LK5GqK8UHKqoSzhDDz+PqP3paNesqLU0r9i6XCrYa"
};

var SKUS = {
  "ultra20tb_12m": "g1.play.20tb",
  "ultra20tb_6m":  "g1.play.20tb",
  "ultra20tb_3m":  "g1.play.20tb",
  "ultra20tb_1m":  "g1.play.20tb",
  "ultra30tb_12m": "g1.play.ai.pro",
  "ultra30tb_6m":  "g1.play.ai.pro",
  "ultra30tb_3m":  "g1.play.ai.pro",
  "ultra30tb_1m":  "g1.play.ai.pro",
  "ultra20tb_1m_yt": "g1.play.20tb",
  "ultra30tb_1m_yt": "g1.play.ai.pro",
  "pro_3m_eft2":   "g1.2tb.ai.3months_eft.2"
};

var OFFER_PLANS = {
  "ultra20_3m_90": {sku: "g1.20tb.3months_ip_90p.acq", offer: "introprice", paid: true},
  "ultra20_3m_80": {sku: "g1.20tb.3months_ip_80p.acq", offer: "introprice", paid: true},
  "ultra20_3m_75": {sku: "g1.20tb.3months_ip_75p.acq", offer: "introprice", paid: true},
  "ultra_1m_90":   {sku: "g1.ai.ultra.1month_ip_90p.acq", offer: "introprice", paid: true},
  "ultra_3m_90":   {sku: "g1.ai.ultra.3months_ip_90p.acq", offer: "introprice", paid: true},
  "ultra_3m_80":   {sku: "g1.ai.ultra.3months_ip_80p.acq", offer: "introprice", paid: true},
  "ultra_1m_75":   {sku: "g1.ai.ultra.1month_ip_75p.acq", offer: "introprice", paid: true},
  "ultra_3m_75":   {sku: "g1.ai.ultra.3months_ip_75p.acq", offer: "introprice", paid: true},
  "pro_12m":       {sku: "g1.2tb.ai.subs_variant", offer: "12months-eft", paid: false},
  "pro_6m":        {sku: "g1.2tb.ai.subs_variant", offer: "6months-eft", paid: false},
  "pro_6m_2":      {sku: "g1.2tb.ai.subs_variant", offer: "6months-eft-2", paid: false},
  "pro_6m_ss":     {sku: "g1.2tb.ai.subs_variant", offer: "6months-eft-ss-2026", paid: false},
  "pro_play_3m":   {sku: "g1.play.2tb.ai", offer: "eft-3mo", paid: false},
  "pro_3m_75":     {sku: "g1.2tb.ai.3months_ip_75p.acq", offer: "introprice", paid: true},
  "pro10_1m_90":   {sku: "g1.10tb.1month_ip_90p", offer: "introprice", paid: true},
  "pro10_3m_85":   {sku: "g1.10tb.3months_ip_85p", offer: "introprice", paid: true},
  "plus_6m":       {sku: "g1.2tb.subs_variant", offer: "6months-eft", paid: false},
  "plus_3m":       {sku: "g1.2tb.subs_variant", offer: "3months-eft", paid: false},
  "plus_2tb_6m":   {sku: "g1.2tb.6months_eft", offer: "freetrial", paid: false},
  "plus_2tb_85":   {sku: "g1.2tb.3months_ip_85p.acq", offer: "introprice", paid: true},
  "helium_12m":    {sku: "g1.play.helium", offer: "eft-12mo", paid: false},
  "helium_6m":     {sku: "g1.play.helium", offer: "eft-6mo", paid: false},
  "helium_3m":     {sku: "g1.play.helium", offer: "eft-3mo", paid: false},
  "helium_1m":     {sku: "g1.play.helium", offer: "eft-1mo", paid: false},
  "helium_3m_75":  {sku: "g1.helium.3months_ip_75p.acq", offer: "introprice", paid: true},
  "yt_1m":         {sku: "g1.youtube_premium_individual_add_on", offer: "eft-1mo", paid: false},
  "yt_family":     {sku: "g1.youtube_premium_family_add_on", offer: "eft-1mo", paid: false},
  "yt_lite":       {sku: "g1.youtube_premium_lite_add_on", offer: "eft-1mo", paid: false}
};

var PRODUCTS = ["g1.play.20tb", "g1.play.ai.pro", "g1.30tb"];
var PREFER = "";
var ALLOW_PAID = false;
var OFFER_TOKEN = "";
var ADDON_PRODUCT = "";
var ADDON_PREFER = "";
var ADDON_ALLOW_PAID = false;
var LIST_ONLY = !!(typeof CFG_LIST_ONLY !== "undefined" && CFG_LIST_ONLY);
var STACK = !!(typeof CFG_STACK !== "undefined" && CFG_STACK);
var OLD_TOKEN = (typeof CFG_OLD_TOKEN !== "undefined" && CFG_OLD_TOKEN) ? String(CFG_OLD_TOKEN) : "";
var STACK_MODE = (typeof CFG_STACK_MODE !== "undefined" && CFG_STACK_MODE) ? Number(CFG_STACK_MODE) : 5;

function applyConfig() {
  var plan = (typeof CFG_PLAN !== "undefined" && CFG_PLAN) ? String(CFG_PLAN) : "auto";
  var sku = (typeof CFG_SKU !== "undefined" && CFG_SKU) ? String(CFG_SKU) : "";
  var tok = (typeof CFG_OFFER_TOKEN !== "undefined" && CFG_OFFER_TOKEN) ? String(CFG_OFFER_TOKEN) : "";
  var addon = (typeof CFG_ADDON !== "undefined" && CFG_ADDON) ? String(CFG_ADDON) : "";

  if (addon) {
    var aspec = OFFER_PLANS[addon];
    if (!aspec) {
      logMsg("❌ Add-on tidak dikenal: " + addon);
      done("bad_addon");
      return false;
    }
    ADDON_PRODUCT = aspec.sku;
    ADDON_PREFER = aspec.offer;
    ADDON_ALLOW_PAID = !!aspec.paid;
  }

  var targetSku = sku || SKUS[plan] || "";
  var targetTok = tok || TOKENS[plan] || "";

  if (targetTok) {
    if (!targetSku) {
      logMsg("❌ Plan '" + plan + "' membutuhkan --sku");
      done("missing_sku");
      return false;
    }
    PRODUCTS = [targetSku];
    OFFER_TOKEN = targetTok;
  } else if (OFFER_PLANS[plan]) {
    var spec = OFFER_PLANS[plan];
    PRODUCTS = [sku || spec.sku];
    PREFER = spec.offer;
    ALLOW_PAID = !!spec.paid;
  } else if (plan === "20x") {
    PRODUCTS = ["g1.play.ai.pro", "g1.ai.pro", "g1.30tb"];
  } else if (plan === "5x") {
    PRODUCTS = ["g1.play.20tb"];
  } else if (plan.indexOf("pro") === 0) {
    var proMap = {
      "pro12": "12months-eft",
      "pro6":  "6months-eft",
      "pro6b": "6months-eft-2",
      "pro6c": "6months-eft-ss-2026"
    };
    PRODUCTS = ["g1.2tb.ai.subs_variant"];
    PREFER = proMap[plan] || "12months-eft";
  } else if (targetSku) {
    PRODUCTS = [targetSku];
  } else if (plan !== "auto") {
    logMsg("❌ Plan tidak dikenal: " + plan);
    done("unknown_plan");
    return false;
  }
  return true;
}

function logMsg(msg) {
  console.log("[ULTRA] " + msg);
}

function done(status) {
  console.log("[ULTRA_DONE] " + status);
}

var dexLoader = null, ctxRef = null, clientRef = null;
function L(v) { Java.classFactory.loader = v; }
function S(o) {
  var ev = o && o.ev ? o.ev : "";
  if (ev === "offer") {
    logMsg("offer " + o.id + " -> " + o.micros + " (" + (o.period || "") + ")");
    logMsg("    token=" + (o.token || ""));
  } else if (ev === "chosen") {
    logMsg("Dipilih: " + o.product + " | offer=" + o.id + (o.period ? " (" + o.period + ")" : ""));
  } else if (ev === "addon_attached") {
    logMsg("✅ Add-on terpasang: " + o.product + " (" + o.id + ")");
  } else if (ev === "no_addon") {
    logMsg("⚠️ Add-on tidak ditemukan: " + o.product + " (" + o.prefer + ")");
  } else if (ev === "old_purchase") {
    logMsg("✅ Purchase lama terbaca: " + o.head + "... (" + o.products + ")");
  } else if (ev === "no_purchase") {
    logMsg("⚠️ Langganan aktif lama tidak ditemukan di queryPurchases");
  } else if (ev === "launched") {
    logMsg("✅ Halaman pembayaran dibuka: code=" + o.code + (o.msg ? " msg=" + o.msg : ""));
    done(o.code === 0 ? "launched" : "launch_code_" + o.code);
  } else if (ev === "list_only") {
    done("listed");
  } else if (ev === "no_trial") {
    logMsg("⚠️ Tidak ada offer yang memenuhi syarat pada katalog ini");
    done("no_trial");
  } else if (ev === "pd") {
    logMsg("ProductDetails response: code=" + o.code + ", jumlah=" + o.n);
    if (o.code !== 0 || o.n === 0) done("pd_empty");
  } else if (ev === "setup") {
    logMsg("BillingClient setup: code=" + o.code);
    if (o.code !== 0) done("setup_err_" + o.code);
  } else if (ev === "no_activity") {
    logMsg("❌ Activity Google One tidak ditemukan (coba buka Google One manual dulu)");
    done("no_activity");
  } else if (ev === "boot_err" || ev === "query_err" || ev === "launch_err" || ev === "launch_outer_err" || ev === "boot_fail") {
    logMsg("❌ " + ev + ": " + (o.m || ""));
    done(ev);
  }
}

function periodRank(p) {
  var m = {"P1Y": 12, "P12M": 12, "P6M": 6, "P3M": 3, "P1M": 1};
  return m[String(p)] || 0;
}

function getActivity() {
  L(null);
  var found = null;
  try {
    Java.choose("android.app.Activity", {
      onMatch: function(a) { try { if (!found && !a.isFinishing()) found = a; } catch (e) {} },
      onComplete: function() {}
    });
  } catch (e) { S({ev: "choose_err", m: String(e).slice(0, 80)}); }
  return found;
}

function boot() {
  Java.perform(function() {
    try {
      L(null);
      ctxRef = Java.use("android.app.ActivityThread").currentApplication().getApplicationContext();
      var DexClassLoader = Java.use("dalvik.system.DexClassLoader");
      dexLoader = DexClassLoader.$new("/data/local/tmp/module_521.apk",
        ctxRef.getCodeCacheDir().getAbsolutePath(), null, ctxRef.getClassLoader());
      L(dexLoader);
      var BillingClient = Java.use("com.android.billingclient.api.BillingClient");
      var PUL = Java.use("com.android.billingclient.api.PurchasesUpdatedListener");
      var Lst = Java.registerClass({
        name: "rc.A" + Date.now(), implements: [PUL], methods: {
          onPurchasesUpdated: function(r, p) {
            logMsg("purchase_cb: code=" + r.getResponseCode() + " msg=" + String(r.getDebugMessage() || ""));
          }
        }
      });
      var b = BillingClient.newBuilder(ctxRef);
      b.setListener(Lst.$new());
      try { b.enablePendingPurchases(); } catch (e) {}
      clientRef = b.build();
      var SLL = Java.use("com.android.billingclient.api.BillingClientStateListener");
      var SL = Java.registerClass({
        name: "rc.B" + Date.now(), implements: [SLL], methods: {
          onBillingSetupFinished: function(r) {
            S({ev: "setup", code: r.getResponseCode()});
            if (r.getResponseCode() === 0) query();
          },
          onBillingServiceDisconnected: function() { S({ev: "disc"}); }
        }
      });
      clientRef.startConnection(SL.$new());
      logMsg("Menghubungkan BillingClient untuk SKU: " + PRODUCTS.join(", "));
    } catch (e) { S({ev: "boot_err", m: String(e).slice(0, 200)}); }
  });
}

function query() {
  try {
    L(dexLoader);
    var Prod = Java.use("com.android.billingclient.api.QueryProductDetailsParams$Product");
    var Params = Java.use("com.android.billingclient.api.QueryProductDetailsParams");
    var PDL = Java.use("com.android.billingclient.api.ProductDetailsResponseListener");
    var PL = Java.registerClass({
      name: "rc.C" + Date.now(), implements: [PDL], methods: {
        onProductDetailsResponse: function(res, list) {
          S({ev: "pd", code: res.getResponseCode(), n: (list ? list.size() : 0)});
          if (res.getResponseCode() !== 0 || !list || list.size() === 0) return;
          L(dexLoader);
          var PD = Java.use("com.android.billingclient.api.ProductDetails");
          var SOD = Java.use("com.android.billingclient.api.ProductDetails$SubscriptionOfferDetails");
          var PP = Java.use("com.android.billingclient.api.ProductDetails$PricingPhase");
          var best = null, addBest = null;
          for (var i = 0; i < list.size(); i++) {
            var pd = Java.cast(list.get(i), PD);
            var pid = String(pd.getProductId());
            var offs = pd.getSubscriptionOfferDetails();
            if (!offs) { logMsg("no_offers: " + pid); continue; }
            for (var j = 0; j < offs.size(); j++) {
              var o = Java.cast(offs.get(j), SOD);
              var oid = String(o.getOfferId());
              var tok = String(o.getOfferToken());
              var ph = o.getPricingPhases().getPricingPhaseList();
              var first = Java.cast(ph.get(0), PP);
              var micros = String(first.getPriceAmountMicros());
              var period = String(first.getBillingPeriod());
              S({ev: "offer", product: pid, id: oid, micros: micros, period: period, token: tok});
              var rank = periodRank(period);
              if (ADDON_PRODUCT && pid === ADDON_PRODUCT) {
                if (micros !== "0" && !ADDON_ALLOW_PAID) continue;
                if (ADDON_PREFER && oid !== ADDON_PREFER) continue;
                if (!addBest || rank > addBest.rank || (ADDON_PREFER && oid === ADDON_PREFER)) {
                  addBest = {pd: pd, offer: o, product: pid, id: oid, rank: rank, period: period, token: tok};
                }
                continue;
              }
              if (micros !== "0" && !ALLOW_PAID) continue;
              if (!best || rank > best.rank || (PREFER && oid === PREFER)) {
                if (PREFER && oid !== PREFER) continue;
                best = {pd: pd, offer: o, product: pid, id: oid, rank: rank, period: period, token: tok};
              }
            }
          }
          if (ADDON_PRODUCT && !addBest) { S({ev: "no_addon", product: ADDON_PRODUCT, prefer: ADDON_PREFER}); }
          if (OFFER_TOKEN) {
            var targetPd = null;
            for (var m = 0; m < list.size(); m++) {
              var cand = Java.cast(list.get(m), PD);
              if (String(cand.getProductId()) === PRODUCTS[0]) { targetPd = cand; break; }
            }
            if (!targetPd) targetPd = Java.cast(list.get(0), PD);
            S({ev: "chosen", product: String(targetPd.getProductId()), id: "preset_token", token: OFFER_TOKEN});
            if (LIST_ONLY) { S({ev: "list_only"}); return; }
            if (OLD_TOKEN) {
              launch(targetPd, OFFER_TOKEN, OLD_TOKEN, addBest);
            } else if (STACK) {
              launchWithStack(targetPd, OFFER_TOKEN, addBest);
            } else {
              launch(targetPd, OFFER_TOKEN, "", addBest);
            }
            return;
          }
          if (!best) { S({ev: "no_trial"}); return; }
          S({ev: "chosen", product: best.product, id: best.id, period: best.period});
          if (LIST_ONLY) { S({ev: "list_only"}); return; }
          if (OLD_TOKEN) {
            launch(best.pd, best.offer, OLD_TOKEN, addBest);
          } else if (STACK) {
            launchWithStack(best.pd, best.offer, addBest);
          } else {
            launch(best.pd, best.offer, "", addBest);
          }
        }
      }
    });
    var arr = Java.use("java.util.ArrayList").$new();
    for (var k = 0; k < PRODUCTS.length; k++) {
      arr.add(Prod.newBuilder().setProductId(PRODUCTS[k]).setProductType("subs").build());
    }
    if (ADDON_PRODUCT && PRODUCTS.indexOf(ADDON_PRODUCT) < 0) {
      arr.add(Prod.newBuilder().setProductId(ADDON_PRODUCT).setProductType("subs").build());
    }
    L(dexLoader);
    clientRef.queryProductDetailsAsync(Params.newBuilder().setProductList(arr).build(), PL.$new());
  } catch (e) { S({ev: "query_err", m: String(e).slice(0, 200)}); }
}

function launchWithStack(pd, offer, addBest) {
  try {
    L(dexLoader);
    var QP = Java.use("com.android.billingclient.api.QueryPurchasesParams");
    var PRL = Java.use("com.android.billingclient.api.PurchasesResponseListener");
    var cls = Java.registerClass({
      name: "rc.P" + Date.now(), implements: [PRL], methods: {
        onQueryPurchasesResponse: function(br, purchases) {
          try {
            var list = Java.cast(purchases, Java.use("java.util.List"));
            if (list.size() === 0) { S({ev: "no_purchase"}); launch(pd, offer, "", addBest); return; }
            var pu = Java.cast(list.get(0), Java.use("com.android.billingclient.api.Purchase"));
            var tok = String(pu.getPurchaseToken());
            S({ev: "old_purchase", head: tok.slice(0, 16), products: String(pu.getProducts())});
            launch(pd, offer, tok, addBest);
          } catch (e) { logMsg("stack_query_err: " + e); launch(pd, offer, "", addBest); }
        }
      }
    });
    var qp = QP.newBuilder().setProductType("subs").build();
    clientRef.queryPurchasesAsync(qp, cls.$new());
  } catch (e) { logMsg("stack_outer_err: " + e); launch(pd, offer, "", addBest); }
}

function launch(pd, offer, oldTok, addBest) {
  try {
    L(dexLoader);
    var PDP = Java.use("com.android.billingclient.api.BillingFlowParams$ProductDetailsParams");
    var BFP = Java.use("com.android.billingclient.api.BillingFlowParams");
    var offerTok = (typeof offer === "string") ? offer : String(offer.getOfferToken());
    var pdp = PDP.newBuilder().setProductDetails(pd).setOfferToken(offerTok).build();
    var l = Java.use("java.util.ArrayList").$new();
    l.add(pdp);
    if (addBest && String(addBest.product) !== String(pd.getProductId())) {
      var addTok = String(addBest.offer.getOfferToken());
      l.add(PDP.newBuilder().setProductDetails(addBest.pd).setOfferToken(addTok).build());
      S({ev: "addon_attached", product: addBest.product, id: addBest.id});
    }
    var b = BFP.newBuilder().setProductDetailsParamsList(l);
    if (oldTok) {
      try {
        var SUP = Java.use("com.android.billingclient.api.BillingFlowParams$SubscriptionUpdateParams");
        var md = STACK_MODE || 5;
        var sb = SUP.newBuilder();
        try { sb = sb.setReplaceProrationMode(md); }
        catch (e1) { sb = sb.setReplaceSkusProrationMode(md); }
        var sup = sb.setOldPurchaseToken(String(oldTok)).build();
        b = b.setSubscriptionUpdateParams(sup);
        logMsg("Mode stack aktif: proration=" + md + ", oldToken=" + String(oldTok).slice(0, 16) + "...");
      } catch (e) { logMsg("stack_param_err: " + e); }
    }
    var params = b.build();
    var act = getActivity();
    if (!act) { S({ev: "no_activity"}); return; }
    L(null);
    var Handler = Java.use("android.os.Handler");
    var Looper = Java.use("android.os.Looper");
    var R = Java.registerClass({
      name: "rc.R" + Date.now(), implements: [Java.use("java.lang.Runnable")], methods: {
        run: function() {
          try {
            L(dexLoader);
            var Activity = Java.use("android.app.Activity");
            var r2 = clientRef.launchBillingFlow(Java.cast(act, Activity), params);
            S({ev: "launched", code: r2.getResponseCode(), msg: String(r2.getDebugMessage() || "")});
          } catch (e) { S({ev: "launch_err", m: String(e).slice(0, 200)}); }
        }
      }
    });
    Handler.$new(Looper.getMainLooper()).post(R.$new());
  } catch (e) { S({ev: "launch_outer_err", m: String(e).slice(0, 200)}); }
}

if (applyConfig()) {
  var __tries = 0;
  var iv = setInterval(function() {
    try {
      L(null);
      var a = Java.use("android.app.ActivityThread").currentApplication();
      __tries++;
      if (a || __tries > 10) { clearInterval(iv); boot(); }
    } catch (e) {
      __tries++;
      if (__tries > 10) {
        clearInterval(iv);
        try { boot(); } catch (e2) { S({ev: "boot_fail", m: String(e2).slice(0, 160)}); }
      }
    }
  }, 400);
}
