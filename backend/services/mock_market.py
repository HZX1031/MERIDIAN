"""Deterministic, internally consistent educational market data."""

from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
import re
import random


SYMBOLS = (
    {"symbol": "SZ399001", "name": "深证成指", "market": "CN", "exchange": "SZSE", "currency": "POINTS", "asset_type": "index"},
    {"symbol": "SH000001", "name": "上证指数", "market": "CN", "exchange": "SSE", "currency": "POINTS", "asset_type": "index"},
    {"symbol": "AAPL", "name": "苹果公司", "market": "US", "exchange": "NASDAQ", "currency": "USD", "asset_type": "stock"},
    {"symbol": "NVDA", "name": "英伟达", "market": "US", "exchange": "NASDAQ", "currency": "USD", "asset_type": "stock"},
    {"symbol": "TSLA", "name": "特斯拉", "market": "US", "exchange": "NASDAQ", "currency": "USD", "asset_type": "stock"},
    {"symbol": "00700.HK", "name": "腾讯控股", "market": "HK", "exchange": "HKEX", "currency": "HKD", "asset_type": "stock"},
)
SYMBOL_BY_CODE = {item["symbol"]: item for item in SYMBOLS}
SEARCH_PINYIN = {
    "SZ399001": ("shenzhengchengzhi", "szcz"),
    "SH000001": ("shangzhengzhishu", "szzs"),
    "AAPL": ("pingguogongsi", "pggs"),
    "NVDA": ("yingweida", "ywd"),
    "TSLA": ("tesila", "tsl"),
    "00700.HK": ("tengxunkonggu", "txkg"),
}
SYMBOL_RE = re.compile(r"^[A-Z0-9][A-Z0-9.\-]{0,19}$")
RANGES = {"1D", "5D", "1M", "1Y"}
ANCHOR = date(2025, 1, 2)
AS_OF = "2025-01-02T21:00:00Z"
BASE_PRICES = {"SZ399001": 10842.36, "SH000001": 3324.82, "AAPL": 228.68, "NVDA": 145.82, "TSLA": 342.56, "00700.HK": 418.60}


class MockMarketError(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


class MockMarketService:
    def normalize_symbol(self, symbol):
        normalized = symbol.strip().upper()
        if not SYMBOL_RE.fullmatch(normalized):
            raise MockMarketError("INVALID_SYMBOL", "股票代码格式不合法")
        return normalized

    def search(self, query):
        query = query.strip()
        if len(query) > 40:
            raise MockMarketError("INVALID_QUERY", "搜索内容过长")
        if not query:
            return [dict(item) for item in SYMBOLS]
        needle = query.upper()
        pinyin_needle = re.sub(r"[^a-z0-9]", "", query.casefold())
        return [
            dict(item)
            for item in SYMBOLS
            if needle in item["symbol"]
            or query.casefold() in item["name"].casefold()
            or any(pinyin_needle in alias for alias in SEARCH_PINYIN[item["symbol"]])
        ]

    def _metadata(self, symbol):
        normalized = self.normalize_symbol(symbol)
        return normalized, SYMBOL_BY_CODE.get(normalized, {
            "symbol": normalized,
            "name": f"模拟标的 · {normalized}",
            "market": "UNKNOWN",
            "exchange": "UNKNOWN",
            "currency": None,
            "asset_type": "unknown",
        })

    def _rng(self, symbol, purpose):
        seed = int.from_bytes(sha256(f"MERIDIAN-v1:{symbol}:{purpose}".encode()).digest()[:8], "big")
        return random.Random(seed)

    def _base_price(self, symbol):
        if symbol in BASE_PRICES:
            return BASE_PRICES[symbol]
        return 30 + int.from_bytes(sha256(symbol.encode()).digest()[:4], "big") % 40000 / 100

    def _daily_points(self, symbol):
        rng = self._rng(symbol, "daily-v1")
        base = self._base_price(symbol)
        # Generate 252 earlier business-day bars and a shared prior close.
        day = ANCHOR
        dates = []
        while len(dates) < 253:
            if day.weekday() < 5:
                dates.append(day)
            day -= timedelta(days=1)
        dates.reverse()
        close = base * (1 + rng.uniform(-0.035, -0.005))
        points = []
        for idx, trading_day in enumerate(dates[:-1]):
            open_price = close * (1 + rng.uniform(-0.012, 0.012))
            close_price = max(0.01, open_price * (1 + rng.uniform(-0.025, 0.025)))
            high = max(open_price, close_price) * (1 + rng.uniform(0, 0.012))
            low = min(open_price, close_price) * (1 - rng.uniform(0, 0.012))
            points.append({
                "time": trading_day.isoformat(), "open": self._round(open_price),
                "high": self._round(high), "low": self._round(low),
                "close": self._round(close_price), "volume": rng.randint(1_000_000, 80_000_000),
            })
            close = close_price
        # Anchor the penultimate close near the chosen latest quote so the
        # final intraday path represents an ordinary simulated session.
        target_previous_close = base * (1 + rng.uniform(-0.012, 0.012))
        scale = target_previous_close / points[-1]["close"]
        for point in points:
            for field in ("open", "high", "low", "close"):
                point[field] = self._round(point[field] * scale)
        intraday = self._intraday_daily(symbol, target_previous_close)
        points.append({
            "time": ANCHOR.isoformat(),
            "open": intraday[0]["open"],
            "high": max(point["high"] for point in intraday),
            "low": min(point["low"] for point in intraday),
            "close": intraday[-1]["close"],
            "volume": sum(point["volume"] for point in intraday),
        })
        return points

    @staticmethod
    def _round(value):
        return round(float(value), 2)

    def _intraday_daily(self, symbol, previous_close):
        rng = self._rng(symbol, "intraday-v1")
        is_index = symbol in ("SZ399001", "SH000001")
        step_count = 48 if is_index or symbol.endswith(".HK") else 78
        target_close = self._base_price(symbol)
        start = previous_close * (1 + rng.uniform(-0.006, 0.006))
        # Interpolate toward a fixed close while preserving deterministic 5-minute OHLCV.
        close = start
        points = []
        for i in range(step_count):
            open_price = close
            progress = (i + 1) / step_count
            drift = (target_close - close) * (0.16 + progress * 0.10)
            close = max(0.01, close + drift + rng.uniform(-target_close * 0.0007, target_close * 0.0007))
            high = max(open_price, close) * (1 + rng.uniform(0, 0.0014))
            low = min(open_price, close) * (1 - rng.uniform(0, 0.0014))
            volume = rng.randint(100_000, 1_600_000)
            point_time = self._intraday_time(i, step_count, symbol)
            points.append({"time": point_time, "open": self._round(open_price), "high": self._round(high), "low": self._round(low), "close": self._round(close), "volume": volume})
        # Set the final close to the fixed symbol price, then ensure the last candle encloses it.
        last = points[-1]
        last["close"] = target_close
        last["high"] = self._round(max(last["high"], last["open"], target_close))
        last["low"] = self._round(min(last["low"], last["open"], target_close))
        points[-1] = last
        return points

    @staticmethod
    def _intraday_time(index, count, symbol):
        # Intraday points are 5-minute UTC Unix seconds; lunch markets skip 11:30–13:00.
        if count == 48:
            local_minutes = 9 * 60 + 30 + index * 5
            if index >= 24:
                local_minutes += 90
            offset = 8 if symbol in ("SZ399001", "SH000001") else 8
        else:
            local_minutes = 9 * 60 + 30 + index * 5
            offset = -5
        local = datetime.combine(ANCHOR, time(local_minutes // 60, local_minutes % 60))
        utc = local.replace(tzinfo=timezone(timedelta(hours=offset))).astimezone(timezone.utc)
        return int(utc.timestamp())

    def history(self, symbol, requested_range="1M"):
        normalized, _meta = self._metadata(symbol)
        selected_range = requested_range.strip().upper()
        if selected_range not in RANGES:
            raise MockMarketError("INVALID_RANGE", "range 必须为 1D、5D、1M 或 1Y")
        daily = self._daily_points(normalized)
        if selected_range == "1D":
            points = self._intraday_daily(normalized, daily[-2]["close"])
        else:
            count = {"5D": 5, "1M": 22, "1Y": 252}[selected_range]
            points = daily[-count:]
        return {"symbol": normalized, "range": selected_range, "is_mock": True, "as_of": AS_OF, "points": points}

    def quote(self, symbol):
        normalized, meta = self._metadata(symbol)
        daily = self._daily_points(normalized)
        today, yesterday = daily[-1], daily[-2]
        price = today["close"]
        prev_close = yesterday["close"]
        change = self._round(price - prev_close)
        pct = round(change / prev_close * 100, 2)
        is_index = meta["asset_type"] == "index"
        volume = today["volume"]
        turnover = self._round(sum(p["close"] * p["volume"] for p in self._intraday_daily(normalized, prev_close)))
        return {
            **meta,
            "market_status": "simulated",
            "price": price,
            "change": change,
            "change_pct": pct,
            "open": today["open"],
            "prev_close": prev_close,
            "high": today["high"],
            "low": today["low"],
            "volume": volume,
            "turnover": turnover,
            "pe": None if is_index or meta["asset_type"] == "unknown" else round(12 + int.from_bytes(sha256(normalized.encode()).digest()[:2], "big") % 3500 / 100, 2),
            "market_cap": None if is_index or meta["asset_type"] == "unknown" else int(price * (500_000_000 + int.from_bytes(sha256(normalized.encode()).digest()[2:5], "big") * 1000)),
            "is_mock": True,
            "as_of": AS_OF,
        }
