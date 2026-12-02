export interface Quote {
  symbol: string
  name: string
  market: string
  exchange: string
  currency: string | null
  asset_type: string
  market_status: string
  price: number
  change: number
  change_pct: number
  open: number
  prev_close: number
  high: number
  low: number
  volume: number
  turnover: number
  pe: number | null
  market_cap: number | null
  is_mock: boolean
  as_of: string
}

export interface SymbolInfo {
  symbol: string
  name: string
  market: string
  exchange: string
  currency: string | null
  asset_type: string
}

export type HistoryRange = '1D' | '5D' | '1M' | '1Y'

export interface HistoryPoint {
  time: string | number
  open: number
  high: number
  low: number
  close: number
  volume: number
}

export interface StockHistory {
  symbol: string
  range: HistoryRange
  is_mock: boolean
  as_of: string
  points: HistoryPoint[]
}
