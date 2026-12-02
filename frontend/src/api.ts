import axios from 'axios'
import type { HistoryRange, Quote, StockHistory, SymbolInfo } from './types'

const localApiRoot = (import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:5000').replace(/\/+$/, '')
const apiBaseURL = import.meta.env.PROD ? '/api/v1' : `${localApiRoot}/api/v1`

const http = axios.create({
  baseURL: apiBaseURL,
  timeout: 10_000,
})

export async function fetchQuote(symbol: string, signal?: AbortSignal): Promise<Quote> {
  const response = await http.get<Quote>(`/stocks/${encodeURIComponent(symbol)}/quote`, { signal })
  return response.data
}

export async function fetchHistory(symbol: string, range: HistoryRange, signal?: AbortSignal): Promise<StockHistory> {
  const response = await http.get<StockHistory>(`/stocks/${encodeURIComponent(symbol)}/history`, {
    params: { range }, signal,
  })
  return response.data
}

export async function searchSymbols(query = '', signal?: AbortSignal): Promise<SymbolInfo[]> {
  const response = await http.get<{ items: SymbolInfo[] }>('/stocks/search', {
    params: query ? { q: query } : undefined, signal,
  })
  return response.data.items
}
