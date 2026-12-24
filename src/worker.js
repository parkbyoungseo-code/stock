const LIVE_CACHE_SECONDS = 30;

async function fetchJson(url, timeoutMs = 6000) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(url, {
      signal: controller.signal,
      headers: { "User-Agent": "BSCOSMOS-MarketRadar/1.0" },
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } finally {
    clearTimeout(timer);
  }
}

async function handleLiveApi() {
  const [upbitRes, coinbaseRes, fxRes, goldRes] = await Promise.allSettled([
    fetchJson("https://api.upbit.com/v1/ticker?markets=KRW-BTC"),
    fetchJson("https://api.coinbase.com/v2/prices/BTC-USD/spot"),
    fetchJson("https://open.er-api.com/v6/latest/USD"),
    fetchJson("https://api.gold-api.com/price/XAU"),
  ]);

  const payload = {
    updated_at: new Date().toISOString(),
    cache_seconds: LIVE_CACHE_SECONDS,
    btc: null,
    gold: null,
    fx: null,
    errors: [],
  };

  let btcKrw = null;
  let btcKrwChgPct = null;
  let btcUsd = null;
  let usdKrw = null;
  let usdJpy = null;

  if (upbitRes.status === "fulfilled" && Array.isArray(upbitRes.value) && upbitRes.value[0]) {
    const t = upbitRes.value[0];
    btcKrw = Number(t.trade_price);
    btcKrwChgPct = Number(t.signed_change_rate) * 100;
  } else {
    payload.errors.push("upbit_btc_krw");
  }

  if (coinbaseRes.status === "fulfilled" && coinbaseRes.value?.data?.amount) {
    btcUsd = Number(coinbaseRes.value.data.amount);
  } else {
    payload.errors.push("coinbase_btc_usd");
  }

  if (fxRes.status === "fulfilled" && fxRes.value?.rates?.KRW) {
    usdKrw = Number(fxRes.value.rates.KRW);
    usdJpy = Number(fxRes.value.rates.JPY || 0) || null;
    payload.fx = {
      usd_krw: Math.round(usdKrw * 100) / 100,
      jpy_krw_100: usdJpy ? Math.round((usdKrw / usdJpy) * 10000) / 100 : null,
      usd_jpy: usdJpy ? Math.round(usdJpy * 100) / 100 : null,
      source: "open.er-api.com",
      provider_updated_at: fxRes.value.time_last_update_utc || null,
    };
  } else {
    payload.errors.push("open_er_api_usd");
  }

  if (btcUsd || btcKrw) {
    const globalKrw = btcUsd && usdKrw ? btcUsd * usdKrw : null;
    const kimchiPct = globalKrw && btcKrw ? ((btcKrw / globalKrw) - 1) * 100 : null;
    payload.btc = {
      usd: btcUsd ? Math.round(btcUsd * 100) / 100 : null,
      krw_upbit: btcKrw ? Math.round(btcKrw) : null,
      change_pct_24h_krw: btcKrwChgPct !== null ? Math.round(btcKrwChgPct * 100) / 100 : null,
      kimchi_premium_pct: kimchiPct !== null ? Math.round(kimchiPct * 100) / 100 : null,
      source: "Upbit + Coinbase",
    };
  }

  if (goldRes.status === "fulfilled" && goldRes.value?.price) {
    const xauUsd = Number(goldRes.value.price);
    payload.gold = {
      xau_usd: Math.round(xauUsd * 100) / 100,
      krw_per_g_est: usdKrw ? Math.round((xauUsd / 31.1034768) * usdKrw) : null,
      source: "gold-api.com",
      provider_updated_at: goldRes.value.updatedAt || null,
    };
  } else {
    payload.errors.push("gold_api_xau");
  }

  return new Response(JSON.stringify(payload), {
    status: 200,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": `public, max-age=${LIVE_CACHE_SECONDS}`,
      "Access-Control-Allow-Origin": "*",
    },
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/api/live") {
      return handleLiveApi();
    }
    return env.ASSETS.fetch(request);
  },
};
