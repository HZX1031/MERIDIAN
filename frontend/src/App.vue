<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import axios from 'axios'
import {
  ChartCandlestick,
  ChartNoAxesCombined,
  CircleAlert,
  LoaderCircle,
  RefreshCw,
  Search,
  X,
} from 'lucide-vue-next'
import { fetchHistory, fetchQuote, searchSymbols } from './api'
import StockChart from './components/StockChart.vue'
import type { HistoryRange, Quote, StockHistory, SymbolInfo } from './types'

const DEFAULT_SYMBOL = 'SZ399001'
const ranges: HistoryRange[] = ['1D', '5D', '1M', '1Y']
const rangeLabels: Record<HistoryRange, string> = { '1D': '分时 / 1D', '5D': '5D', '1M': '1M', '1Y': '1Y' }
const symbolInput = ref(DEFAULT_SYMBOL)
const selectedSymbol = ref(DEFAULT_SYMBOL)
const presets = ref<SymbolInfo[]>([])
const sidebarQuotes = ref<Record<string, Quote | null>>({})
const quote = ref<Quote | null>(null)
const history = ref<StockHistory | null>(null)
const activeRange = ref<HistoryRange>('1M')
const chartType = ref<'area' | 'candle'>('area')
const isAsharePalette = ref(true)
const loading = ref(false)
const skeletonVisible = ref(false)
const loadingRange = ref(false)
const error = ref('')
const historyError = ref('')
const suggestions = ref<SymbolInfo[]>([])
const suggestionsOpen = ref(false)
const suggestionIndex = ref(-1)
const rangeTabs = ref<HTMLDivElement | null>(null)
const rangeIndicatorTransform = ref('translateX(0) scaleX(1)')
const rangeIndicatorInset = ref('3px')

let selectedController: AbortController | null = null
let rangeController: AbortController | null = null
let presetController: AbortController | null = null
let suggestController: AbortController | null = null
let searchTimer: ReturnType<typeof setTimeout> | undefined
let skeletonTimer: ReturnType<typeof setTimeout> | undefined
let closeSuggestionTimer: ReturnType<typeof setTimeout> | undefined
let rangeObserver: ResizeObserver | null = null
let selectionVersion = 0
let rangeVersion = 0

function errorMessage(cause: unknown, fallback: string) {
  if (axios.isCancel(cause)) return ''
  if (axios.isAxiosError(cause)) {
    const message = cause.response?.data?.error?.message
    return typeof message === 'string' ? message : fallback
  }
  return fallback
}

async function loadStock(symbol: string) {
  const normalized = symbol.trim().toUpperCase()
  if (!normalized) {
    error.value = '请输入股票代码。'
    return
  }
  selectionVersion += 1
  const version = selectionVersion
  selectedController?.abort()
  rangeController?.abort()
  const controller = new AbortController()
  selectedController = controller
  selectedSymbol.value = normalized
  symbolInput.value = normalized
  suggestionsOpen.value = false
  error.value = ''
  historyError.value = ''
  history.value = null
  quote.value = null
  loading.value = true
  skeletonVisible.value = false
  clearTimeout(skeletonTimer)
  skeletonTimer = setTimeout(() => { skeletonVisible.value = true }, 150)
  loadingRange.value = false
  try {
    const [nextQuote, initialHistory] = await Promise.all([
      fetchQuote(normalized, controller.signal),
      fetchHistory(normalized, activeRange.value, controller.signal),
    ])
    if (version !== selectionVersion) return
    if (nextQuote.symbol !== normalized || initialHistory.symbol !== normalized) throw new Error('接口返回的标的与当前选择不一致。')
    let nextHistory = initialHistory
    while (nextHistory.range !== activeRange.value) {
      nextHistory = await fetchHistory(normalized, activeRange.value, controller.signal)
      if (version !== selectionVersion) return
    }
    quote.value = nextQuote
    history.value = nextHistory
  } catch (cause) {
    if (version !== selectionVersion || axios.isCancel(cause)) return
    error.value = errorMessage(cause, '行情请求失败，请检查代码后重试。')
  } finally {
    if (version === selectionVersion) {
      loading.value = false
      skeletonVisible.value = false
      clearTimeout(skeletonTimer)
    }
  }
}

async function loadRange(range: HistoryRange) {
  if (range === activeRange.value && history.value?.range === range) return
  activeRange.value = range
  if (!quote.value) return
  rangeVersion += 1
  const version = rangeVersion
  rangeController?.abort()
  const controller = new AbortController()
  rangeController = controller
  const forSymbol = selectedSymbol.value
  loadingRange.value = true
  historyError.value = ''
  history.value = null
  try {
    const nextHistory = await fetchHistory(forSymbol, range, controller.signal)
    if (version !== rangeVersion || forSymbol !== selectedSymbol.value) return
    if (nextHistory.symbol !== forSymbol || nextHistory.range !== range) throw new Error('接口返回的周期或标的与当前选择不一致。')
    history.value = nextHistory
  } catch (cause) {
    if (version !== rangeVersion || axios.isCancel(cause)) return
    historyError.value = errorMessage(cause, '历史行情加载失败，请重试。')
  } finally {
    if (version === rangeVersion) loadingRange.value = false
  }
}

async function retryCurrent() {
  if (error.value) return loadStock(selectedSymbol.value)
  return loadRange(activeRange.value)
}

function handleSearchInput() {
  const query = symbolInput.value.trim()
  clearTimeout(searchTimer)
  suggestController?.abort()
  suggestionIndex.value = -1
  if (!query) {
    suggestions.value = []
    suggestionsOpen.value = false
    return
  }
  searchTimer = setTimeout(async () => {
    const controller = new AbortController()
    suggestController = controller
    try {
      const results = await searchSymbols(query, controller.signal)
      if (controller.signal.aborted) return
      suggestions.value = results
      suggestionsOpen.value = true
    } catch (cause) {
      if (!axios.isCancel(cause)) {
        suggestions.value = []
        suggestionsOpen.value = false
      }
    }
  }, 250)
}

function onSearchKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    suggestionsOpen.value = false
    suggestionIndex.value = -1
    return
  }
  if (!suggestionsOpen.value || suggestions.value.length === 0) return
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    suggestionIndex.value = (suggestionIndex.value + 1) % suggestions.value.length
  } else if (event.key === 'ArrowUp') {
    event.preventDefault()
    suggestionIndex.value = (suggestionIndex.value - 1 + suggestions.value.length) % suggestions.value.length
  } else if (event.key === 'Enter' && suggestionIndex.value >= 0) {
    event.preventDefault()
    void loadStock(suggestions.value[suggestionIndex.value].symbol)
  }
}

function submitSearch() {
  const highlighted = suggestionIndex.value >= 0 ? suggestions.value[suggestionIndex.value] : null
  void loadStock(highlighted?.symbol ?? symbolInput.value)
}

function clearSearch() {
  symbolInput.value = ''
  suggestions.value = []
  suggestionsOpen.value = false
  suggestionIndex.value = -1
  document.querySelector<HTMLInputElement>('#symbol-search')?.focus()
}

function formatNumber(value: number | null, digits = 2) {
  if (value === null || !Number.isFinite(value)) return '—'
  return new Intl.NumberFormat('zh-CN', { maximumFractionDigits: digits, minimumFractionDigits: digits }).format(value)
}

function formatCompact(value: number | null) {
  if (value === null || !Number.isFinite(value)) return '—'
  if (value >= 1e12) return `${formatNumber(value / 1e12)} 万亿`
  if (value >= 1e8) return `${formatNumber(value / 1e8)} 亿`
  if (value >= 1e4) return `${formatNumber(value / 1e4)} 万`
  return new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 0 }).format(value)
}

function amountLabel(value: number | null) {
  if (value === null) return '—'
  const amount = formatCompact(value)
  return quote.value?.currency && quote.value.currency !== 'POINTS' ? `${quote.value.currency} ${amount}` : amount
}

function signed(value: number) {
  return `${value >= 0 ? '+' : ''}${formatNumber(value)}`
}

function polarityClass(value: number) {
  const upClass = isAsharePalette.value ? 'market-up-ashare' : 'market-up-global'
  const downClass = isAsharePalette.value ? 'market-down-ashare' : 'market-down-global'
  return value >= 0 ? upClass : downClass
}

function quoteTime(value: string) {
  return new Intl.DateTimeFormat('zh-CN', {
    timeZone: 'UTC', year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', timeZoneName: 'short',
  }).format(new Date(value))
}

async function loadPresets() {
  presetController?.abort()
  const controller = new AbortController()
  presetController = controller
  try {
    presets.value = await searchSymbols('', controller.signal)
    await Promise.all(presets.value.map(async item => {
      try {
        const itemQuote = await fetchQuote(item.symbol, controller.signal)
        if (!controller.signal.aborted) sidebarQuotes.value = { ...sidebarQuotes.value, [item.symbol]: itemQuote }
      } catch (cause) {
        if (!axios.isCancel(cause) && !controller.signal.aborted) sidebarQuotes.value = { ...sidebarQuotes.value, [item.symbol]: null }
      }
    }))
  } catch (cause) {
    if (!axios.isCancel(cause)) presets.value = []
  }
}

onMounted(() => {
  void loadPresets()
  void loadStock(DEFAULT_SYMBOL)
})

function closeSuggestions() {
  clearTimeout(closeSuggestionTimer)
  closeSuggestionTimer = window.setTimeout(() => { suggestionsOpen.value = false }, 120)
}

function syncRangeIndicator() {
  const group = rangeTabs.value
  const activeIndex = ranges.indexOf(activeRange.value)
  const activeButton = group?.querySelector<HTMLButtonElement>(`[data-range-index="${activeIndex}"]`)
  if (!group || !activeButton) return
  const groupRect = group.getBoundingClientRect()
  const buttonRect = activeButton.getBoundingClientRect()
  const inset = Number.parseFloat(getComputedStyle(group).paddingLeft) || 0
  rangeIndicatorInset.value = `${inset}px`
  const offset = buttonRect.left - groupRect.left - inset
  const scale = buttonRect.width / 88
  rangeIndicatorTransform.value = `translateX(${offset}px) scaleX(${scale})`
}

watch(activeRange, () => void nextTick(syncRangeIndicator))
watch(() => quote.value?.symbol, () => void nextTick(syncRangeIndicator))
watch(rangeTabs, async group => {
  rangeObserver?.disconnect()
  rangeObserver = null
  if (!group) return
  await nextTick()
  syncRangeIndicator()
  rangeObserver = new ResizeObserver(syncRangeIndicator)
  rangeObserver.observe(group)
}, { flush: 'post' })

onBeforeUnmount(() => {
  selectedController?.abort()
  rangeController?.abort()
  presetController?.abort()
  suggestController?.abort()
  clearTimeout(searchTimer)
  clearTimeout(skeletonTimer)
  clearTimeout(closeSuggestionTimer)
  rangeObserver?.disconnect()
})
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <a class="brand" href="#" aria-label="MERIDIAN 经纬">
        <span class="brand-mark" aria-hidden="true"><span></span><span></span><span></span></span>
        <span class="brand-word">MERIDIAN <i>· 经纬</i></span>
      </a>

      <form class="search-form" role="search" @submit.prevent="submitSearch">
        <Search :size="18" aria-hidden="true" />
        <label class="sr-only" for="symbol-search">搜索股票代码或名称</label>
        <input
          id="symbol-search"
          v-model="symbolInput"
          autocomplete="off"
          placeholder="搜索代码、名称或拼音"
          aria-autocomplete="list"
          :aria-expanded="suggestionsOpen"
          aria-controls="symbol-suggestions"
          @input="handleSearchInput"
          @keydown="onSearchKeydown"
          @focus="suggestionsOpen = suggestions.length > 0"
          @blur="closeSuggestions"
        />
        <button v-if="symbolInput" class="clear-button icon-button" type="button" aria-label="清空搜索" @click="clearSearch"><X :size="16" /></button>
        <button class="search-button" type="submit" :disabled="loading" aria-label="查询行情">
          <LoaderCircle v-if="loading" :size="17" class="spin" aria-hidden="true" />
          <Search v-else :size="17" aria-hidden="true" />
          <span>查询</span>
        </button>
        <Transition name="suggestion">
        <div v-if="suggestionsOpen" id="symbol-suggestions" class="suggestion-list" role="listbox" aria-label="匹配的预设标的">
          <button
            v-for="(item, index) in suggestions"
            :key="item.symbol"
            type="button"
            class="suggestion-item"
            :class="{ 'is-active': index === suggestionIndex }"
            role="option"
            :aria-selected="index === suggestionIndex"
            @mousedown.prevent="loadStock(item.symbol)"
          >
            <span class="suggestion-name">{{ item.name }}</span>
            <span class="suggestion-symbol">{{ item.symbol }}</span>
          </button>
          <p v-if="suggestions.length === 0" class="suggestion-empty">预设标的中没有匹配项，可按 Enter 查询模拟标的</p>
        </div>
        </Transition>
      </form>

      <div class="topbar-actions">
        <span class="mock-pill"><span class="status-dot"></span><span>模拟行情</span></span>
        <button class="palette-toggle" type="button" role="switch" :aria-checked="isAsharePalette" @click="isAsharePalette = !isAsharePalette">
          <span class="palette-switch-track" aria-hidden="true"><span :class="{ checked: isAsharePalette }"></span></span>
          <span>{{ isAsharePalette ? 'A 股配色' : '国际配色' }}</span>
        </button>
      </div>
    </header>

    <div class="workspace">
      <aside class="watchlist" aria-label="预设关注标的">
        <div class="watchlist-heading"><span>市场关注</span><span class="watch-count">{{ presets.length.toString().padStart(2, '0') }}</span></div>
        <div class="watchlist-items">
          <button
            v-for="item in presets"
            :key="item.symbol"
            type="button"
            class="watch-row"
            :class="{ selected: selectedSymbol === item.symbol }"
            :aria-pressed="selectedSymbol === item.symbol"
            @click="loadStock(item.symbol)"
          >
            <span class="watch-name">{{ item.name }}</span>
            <span class="watch-symbol">{{ item.symbol }}</span>
            <span class="watch-price">{{ sidebarQuotes[item.symbol] ? formatNumber(sidebarQuotes[item.symbol]!.price) : '—' }}</span>
            <span v-if="sidebarQuotes[item.symbol]" class="watch-change" :class="polarityClass(sidebarQuotes[item.symbol]!.change_pct)">
              {{ signed(sidebarQuotes[item.symbol]!.change_pct) }}%
            </span>
            <span v-else class="watch-change muted-value">—</span>
          </button>
          <div v-if="presets.length === 0" class="watch-empty">正在载入预设标的…</div>
        </div>
        <div class="watchlist-note">固定预设列表 · 模拟数据</div>
      </aside>

      <main class="main-panel">
        <div class="market-context">{{ quote?.market === 'CN' ? '中国' : quote?.market === 'US' ? '美国' : quote?.market === 'HK' ? '中国香港' : quote?.market ?? '市场' }} · {{ quote?.asset_type === 'index' ? '指数' : quote?.asset_type === 'stock' ? '股票' : '模拟标的' }}<span v-if="quote"> / {{ quote.exchange }}</span></div>

        <section v-if="error" class="error-banner" role="alert">
          <CircleAlert :size="20" aria-hidden="true" />
          <div class="error-message"><strong>暂时无法显示行情</strong><span>{{ error }}</span></div>
          <button class="retry-button" type="button" :disabled="loading" @click="retryCurrent">
            <LoaderCircle v-if="loading" :size="16" class="spin" />
            <RefreshCw v-else :size="16" />重试
          </button>
        </section>

        <Transition name="market-content">
        <section v-if="quote && !error" class="market-content">
          <section class="quote-header" aria-live="polite">
            <div class="quote-identity">
              <h1>{{ quote.name }}</h1>
              <p class="quote-symbol">{{ quote.symbol }} <span>·</span> {{ quote.asset_type === 'index' ? '指数点' : quote.currency ?? '币种未知' }} <span>·</span> {{ quote.is_mock ? '模拟数据' : '未知来源' }}</p>
            </div>
            <div class="quote-price-block">
              <div class="quote-price">{{ formatNumber(quote.price) }}</div>
              <div class="quote-change" :class="polarityClass(quote.change)">{{ signed(quote.change) }} <span>({{ signed(quote.change_pct) }}%)</span></div>
            </div>
          </section>

          <section class="chart-card" aria-label="行情走势">
            <div class="chart-toolbar">
              <div ref="rangeTabs" class="range-tabs" role="group" aria-label="图表时间周期" :style="{ '--range-indicator-transform': rangeIndicatorTransform, '--range-indicator-inset': rangeIndicatorInset }">
                <span class="range-indicator" aria-hidden="true"></span>
                <button v-for="(range, index) in ranges" :key="range" :data-range-index="index" type="button" :class="{ active: activeRange === range }" :aria-pressed="activeRange === range" @click="loadRange(range)">{{ rangeLabels[range] }}</button>
              </div>
              <div class="chart-type-tabs" role="group" aria-label="图表类型">
                <button type="button" :class="{ active: chartType === 'area' }" :aria-pressed="chartType === 'area'" aria-label="面积走势" title="面积走势" @click="chartType = 'area'"><ChartNoAxesCombined :size="17" /><span>走势</span></button>
                <button type="button" :class="{ active: chartType === 'candle' }" :aria-pressed="chartType === 'candle'" aria-label="K 线图" title="K 线图" @click="chartType = 'candle'"><ChartCandlestick :size="17" /><span>K 线</span></button>
              </div>
            </div>
            <div class="chart-body">
              <StockChart :history="history" :chart-type="chartType" :is-ashare-palette="isAsharePalette" />
              <div v-if="loadingRange" class="chart-loading" aria-live="polite"><LoaderCircle :size="16" class="spin" />正在载入 {{ rangeLabels[activeRange] }} 数据…</div>
              <div v-if="historyError" class="chart-error-overlay" role="alert">
                <CircleAlert :size="18" /><span>{{ historyError }}</span>
                <button class="retry-button" type="button" :disabled="loadingRange" @click="loadRange(activeRange)">
                  <LoaderCircle v-if="loadingRange" :size="15" class="spin" />
                  <RefreshCw v-else :size="15" />重试
                </button>
              </div>
            </div>
          </section>

          <section class="statistics-section" aria-labelledby="statistics-title">
            <div class="statistics-heading"><h2 id="statistics-title">关键行情指标</h2><span>KEY STATISTICS</span></div>
            <div class="metric-grid">
              <div class="metric"><span>今开</span><strong>{{ formatNumber(quote.open) }}</strong></div>
              <div class="metric"><span>昨收</span><strong>{{ formatNumber(quote.prev_close) }}</strong></div>
              <div class="metric"><span>最高</span><strong>{{ formatNumber(quote.high) }}</strong></div>
              <div class="metric"><span>最低</span><strong>{{ formatNumber(quote.low) }}</strong></div>
              <div class="metric"><span>成交量</span><strong>{{ formatCompact(quote.volume) }}<small>{{ quote.asset_type === 'index' ? ' 份' : ' 股' }}</small></strong></div>
              <div class="metric"><span>成交额</span><strong>{{ amountLabel(quote.turnover) }}</strong></div>
              <div class="metric"><span>市盈率</span><strong>{{ quote.pe === null ? '—' : `${formatNumber(quote.pe)}×` }}</strong></div>
              <div class="metric"><span>总市值</span><strong>{{ quote.market_cap === null ? '—' : amountLabel(quote.market_cap) }}</strong></div>
            </div>
          </section>
          <footer class="data-footnote">
            <span>数据来源：Mock · 模拟行情，非实时数据 · 仅用于课程项目演示</span>
            <span>数据时间 {{ quoteTime(quote.as_of) }}</span>
            <a class="chart-attribution" href="https://www.tradingview.com/" target="_blank" rel="noreferrer">图表由 TradingView Lightweight Charts 提供</a>
          </footer>
        </section>
        </Transition>

        <section v-if="!quote && loading && skeletonVisible" class="loading-workspace" aria-label="正在载入行情" aria-live="polite">
          <div class="skeleton-identity"><div class="skeleton skeleton-title"></div><div class="skeleton skeleton-symbol"></div><div class="skeleton skeleton-price"></div></div>
          <div class="skeleton-chart"><div class="skeleton skeleton-toolbar"></div><div class="skeleton skeleton-plot"></div></div>
          <div class="skeleton-metrics"><div v-for="i in 8" :key="i" class="skeleton skeleton-metric"></div></div>
          <p><LoaderCircle :size="16" class="spin" />正在从 Flask 获取模拟报价与历史行情…</p>
        </section>
        <section v-if="!quote && !loading && !error" class="empty-workspace"><span class="empty-mark">M</span><strong>选择或搜索一个标的</strong><span>行情将由 Flask Mock API 返回</span></section>
      </main>
    </div>
  </div>
</template>
