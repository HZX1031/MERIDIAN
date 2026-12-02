# MERIDIAN REST API 契约（Phase 0/1）

根路径：`/api/v1`。所有成功响应均为 JSON；模拟行情固定锚点 `2025-01-02T21:00:00Z`，不表示实时数据。

- `GET /health` → `{ status, data_source, timestamp }`
- `GET /stocks/search?q=NV` → `{ items: SymbolInfo[] }`；q 省略或空值返回六个预设标的。预设标的支持代码、中文名、拼音全拼和拼音首字母匹配，忽略拼音中的空格、连字符及大小写。
- `GET /stocks/{symbol}/quote` → `Quote`，包含价格、涨跌、八项指标、`is_mock` 与 `as_of`。
- `GET /stocks/{symbol}/history?range=1M` → `{ symbol, range, is_mock, as_of, points }`；range 为 `1D | 5D | 1M | 1Y`。

预设代码：`SZ399001`、`SH000001`、`AAPL`、`NVDA`、`TSLA`、`00700.HK`。代码 trim 后大写，保留前导零、点号和连字符。格式合法的未知代码返回 `UNKNOWN` 元数据及明确命名的模拟标的。非法 symbol/range 返回 HTTP 400：`{ error: { code, message } }`。

`change = price - prev_close`；`change_pct = change / prev_close * 100`，以百分数表达。1D 为 5 分钟点（整数 Unix 秒，UTC）；日线时间为 `YYYY-MM-DD`。日线最后一点由同一分时序列聚合，报价、`as_of` 与历史末收盘保持一致。
