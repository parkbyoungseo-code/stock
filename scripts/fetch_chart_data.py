#!/usr/bin/env python3
"""Fetch real daily OHLC series for the 4 stock timing assets from Yahoo Finance public chart API.

Writes public/chart-data.json (static JSON, no secrets) relative to the repo root.
Run daily (08:00 KST) from a checkout of parkbyoungseo-code/stock, then commit/push.
Source timeline: Yahoo Finance public chart endpoint (query2 host), range=1y, interval=1d.
"""
import json, os, time, urllib.request, urllib.parse, datetime, sys

OUT_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public", "chart-data.json")

KST = datetime.timezone(datetime.timedelta(hours=9))
SYMBOLS = [
    ("samsung_005930", "005930.KS", "삼성전자", "KRW", "005930 · KOSPI"),
    ("usd_krw", "KRW=X", "달러 (USD/KRW)", "KRW", "USD/KRW · Yahoo KRW=X"),
    ("gold_xau_krx", "GC=F", "금 (COMEX 선물 GC=F)", "USD", "GC=F · COMEX 금 선물 (현물 XAU 기준 가격선과 베이시스 차이 있음)"),
    ("ionq", "IONQ", "아이온큐 (IONQ)", "USD", "IONQ · NYSE"),
]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"


def fetch(symbol):
    url = ("https://query2.finance.yahoo.com/v8/finance/chart/"
           + urllib.parse.quote(symbol, safe="")
           + "?range=1y&interval=1d&includePrePost=false&events=div%2Csplit")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return url, json.loads(r.read().decode("utf-8"))


out = {
    "meta": {
        "title": "주요 4자산 일봉 시계열 (Lightweight Charts 정적 데이터)",
        "fetched_at_kst": datetime.datetime.now(KST).isoformat(timespec="seconds"),
        "source": "Yahoo Finance public chart API (query2.finance.yahoo.com/v8/finance/chart/{symbol}?range=1y&interval=1d)",
        "interval": "1d",
        "range": "1y",
        "note": "종가 기준 일봉(OHLC). 조회 시점의 최신 확정/진행 중 일봉을 그대로 저장. 투자 권유 아님.",
        "failed": [],
    },
    "assets": {},
}

for asset_id, symbol, name, currency, ticker in SYMBOLS:
    try:
        url, j = fetch(symbol)
        res = j["chart"]["result"][0]
        meta = res["meta"]
        ts = res.get("timestamp") or []
        q = res["indicators"]["quote"][0]
        bars = []
        for i, t in enumerate(ts):
            o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
            if None in (o, h, l, c):
                continue
            d = datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%d")
            bar = {"time": d, "open": round(o, 4), "high": round(h, 4), "low": round(l, 4), "close": round(c, 4)}
            if q.get("volume") and q["volume"][i] is not None:
                bar["volume"] = int(q["volume"][i])
            bars.append(bar)
        # dedupe + ascending by date
        seen = {}
        for b in bars:
            seen[b["time"]] = b
        bars = [seen[k] for k in sorted(seen)]
        out["assets"][asset_id] = {
            "id": asset_id,
            "symbol": symbol,
            "name": name,
            "ticker": ticker,
            "currency": meta.get("currency", currency),
            "exchangeName": meta.get("fullExchangeName") or meta.get("exchangeName"),
            "exchangeTimezoneName": meta.get("exchangeTimezoneName"),
            "instrumentType": meta.get("instrumentType"),
            "regularMarketPrice": meta.get("regularMarketPrice"),
            "chartPreviousClose": meta.get("chartPreviousClose"),
            "firstBar": bars[0] if bars else None,
            "lastBar": bars[-1] if bars else None,
            "bar_count": len(bars),
            "source_url": url,
            "bars": bars,
        }
        print(f"OK {asset_id:15s} {symbol:10s} bars={len(bars):3d} first={bars[0]['time'] if bars else '-'} last={bars[-1]['time'] if bars else '-'} lastClose={bars[-1]['close'] if bars else '-'} cur={meta.get('currency')} tz={meta.get('exchangeTimezoneName')}")
    except Exception as e:
        out["meta"]["failed"].append({"asset_id": asset_id, "symbol": symbol, "error": str(e)})
        print(f"FAIL {asset_id:15s} {symbol:10s} {e}")
    time.sleep(1.5)

with open(OUT_PATH, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
print("wrote " + OUT_PATH)
