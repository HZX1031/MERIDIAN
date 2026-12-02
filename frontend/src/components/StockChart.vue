<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import {
  AreaSeries,
  CandlestickSeries,
  ColorType,
  CrosshairMode,
  createChart,
  HistogramSeries,
  type BusinessDay,
  type IChartApi,
  type MouseEventParams,
  type Time,
  type UTCTimestamp,
} from 'lightweight-charts'
import type { HistoryPoint, StockHistory } from '../types'

const props = defineProps<{
  history: StockHistory | null
  chartType: 'area' | 'candle'
  isAsharePalette: boolean
}>()

const host = ref<HTMLDivElement | null>(null)
const hoverPoint = ref<HistoryPoint | null>(null)
const chartError = ref('')
let chart: IChartApi | null = null
let priceSeries: ReturnType<NonNullable<IChartApi>['addSeries']> | null = null
let volumeSeries: ReturnType<NonNullable<IChartApi>['addSeries']> | null = null
let observer: ResizeObserver | null = null

const hoverTime = computed(() => hoverPoint.value ? formatTime(hoverPoint.value.time) : '')

function asChartTime(time: string | number): Time {
  if (typeof time === 'number') return Math.floor(time) as UTCTimestamp
  const [year, month, day] = time.split('-').map(Number)
  return { year, month, day } satisfies BusinessDay
}

function formatTime(time: string | number) {
  if (typeof time === 'string') return time
  return new Intl.DateTimeFormat('zh-CN', {
    timeZone: 'UTC', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit',
  }).format(new Date(time * 1000))
}

function colorFor(open: number, close: number) {
  const up = close >= open
  if (props.isAsharePalette) return up ? '#E98686' : '#49C5A2'
  return up ? '#49C5A2' : '#E98686'
}

function setPriceData() {
  if (!priceSeries || !props.history) return
  const points = props.history.points
  if (props.chartType === 'area') {
    priceSeries.setData(points.map(point => ({ time: asChartTime(point.time), value: point.close })))
  } else {
    priceSeries.setData(points.map(point => ({
      time: asChartTime(point.time), open: point.open, high: point.high, low: point.low, close: point.close,
    })))
  }
}

function createPriceSeries() {
  if (!chart) return
  if (priceSeries) chart.removeSeries(priceSeries)
  if (props.chartType === 'area') {
    priceSeries = chart.addSeries(AreaSeries, {
      lineColor: '#77B0D8', topColor: 'rgba(119,176,216,0.24)', bottomColor: 'rgba(119,176,216,0)',
      lineWidth: 2, priceLineVisible: false, lastValueVisible: true,
      crosshairMarkerRadius: 4, crosshairMarkerBorderColor: '#77B0D8', crosshairMarkerBackgroundColor: '#20252B',
    })
  } else {
    priceSeries = chart.addSeries(CandlestickSeries, {
      upColor: props.isAsharePalette ? '#E98686' : '#49C5A2',
      downColor: props.isAsharePalette ? '#49C5A2' : '#E98686',
      borderUpColor: props.isAsharePalette ? '#E98686' : '#49C5A2',
      borderDownColor: props.isAsharePalette ? '#49C5A2' : '#E98686',
      wickUpColor: props.isAsharePalette ? '#E98686' : '#49C5A2',
      wickDownColor: props.isAsharePalette ? '#49C5A2' : '#E98686',
      priceLineVisible: false, lastValueVisible: true,
    })
  }
  setPriceData()
}

function updateChart() {
  if (!chart || !priceSeries || !volumeSeries) return
  chartError.value = ''
  if (!props.history) {
    hoverPoint.value = null
    priceSeries.setData([])
    volumeSeries.setData([])
    return
  }
  try {
    setPriceData()
    volumeSeries.setData(props.history.points.map(point => ({
      time: asChartTime(point.time), value: point.volume, color: colorFor(point.open, point.close),
    })))
    chart.timeScale().fitContent()
  } catch (error) {
    chartError.value = error instanceof Error ? error.message : '图表数据暂时无法显示'
  }
}

function onCrosshairMove(param: MouseEventParams<Time>) {
  if (!param.time || !priceSeries || !props.history) {
    hoverPoint.value = null
    return
  }
  const candle = param.seriesData.get(priceSeries)
  if (!candle) {
    hoverPoint.value = null
    return
  }
  const time = param.time
  const key = typeof time === 'number'
    ? time
    : typeof time === 'string'
      ? time
      : `${time.year}-${String(time.month).padStart(2, '0')}-${String(time.day).padStart(2, '0')}`
  hoverPoint.value = props.history.points.find(point => point.time === key) ?? null
}

onMounted(() => {
  if (!host.value) return
  try {
    chart = createChart(host.value, {
      width: host.value.clientWidth, height: host.value.clientHeight, autoSize: false,
      layout: { background: { type: ColorType.Solid, color: '#20252B' }, textColor: '#91A0AC', fontFamily: 'ui-monospace, SFMono-Regular, Consolas, monospace', fontSize: 11, attributionLogo: false },
      grid: { vertLines: { color: '#303943' }, horzLines: { color: '#303943' } },
      crosshair: { mode: CrosshairMode.Normal, vertLine: { color: '#566571', width: 1, style: 2, labelBackgroundColor: '#123B5D' }, horzLine: { color: '#566571', width: 1, style: 2, labelBackgroundColor: '#123B5D' } },
      rightPriceScale: { borderColor: '#3B4652', scaleMargins: { top: 0.12, bottom: 0.12 } },
      timeScale: { borderColor: '#3B4652', timeVisible: true, secondsVisible: false, rightOffset: 3, fixLeftEdge: true, fixRightEdge: true },
      handleScroll: { mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: false },
      handleScale: { axisPressedMouseMove: true, mouseWheel: true, pinch: true },
      kineticScroll: { mouse: true, touch: true },
    })
    priceSeries = null
    createPriceSeries()
    volumeSeries = chart.addSeries(HistogramSeries, {
      priceFormat: { type: 'volume' }, priceScaleId: 'volume', priceLineVisible: false, lastValueVisible: false, base: 0,
    }, 1)
    chart.panes()[0]?.setHeight(Math.max(180, host.value.clientHeight - 78))
    chart.panes()[1]?.setHeight(64)
    chart.panes()[1]?.priceScale('volume').applyOptions({ scaleMargins: { top: 0.15, bottom: 0 } })
    chart.subscribeCrosshairMove(onCrosshairMove)
    observer = new ResizeObserver(entries => {
      const { width, height } = entries[0]?.contentRect ?? { width: 0, height: 0 }
      if (width && height && chart) {
        chart.applyOptions({ width: Math.floor(width), height: Math.floor(height) })
        chart.panes()[0]?.setHeight(Math.max(180, Math.floor(height) - 78))
        chart.panes()[1]?.setHeight(64)
      }
    })
    observer.observe(host.value)
    updateChart()
  } catch (error) {
    chartError.value = error instanceof Error ? error.message : 'Lightweight Charts 初始化失败'
  }
})

watch(() => props.chartType, createPriceSeries)
watch(() => props.isAsharePalette, () => {
  if (props.chartType === 'candle') createPriceSeries()
  updateChart()
})
watch(() => props.history, updateChart)

onBeforeUnmount(() => {
  observer?.disconnect()
  observer = null
  if (chart) {
    chart.unsubscribeCrosshairMove(onCrosshairMove)
    chart.remove()
    chart = null
  }
  priceSeries = null
  volumeSeries = null
})
</script>

<template>
  <div class="chart-shell">
    <div class="chart-readout" aria-live="polite">
      <span v-if="hoverPoint" class="readout-time">{{ hoverTime }}</span>
      <template v-if="hoverPoint">
        <span>开 <b>{{ hoverPoint.open.toFixed(2) }}</b></span>
        <span>高 <b>{{ hoverPoint.high.toFixed(2) }}</b></span>
        <span>低 <b>{{ hoverPoint.low.toFixed(2) }}</b></span>
        <span>收 <b>{{ hoverPoint.close.toFixed(2) }}</b></span>
        <span>量 <b>{{ new Intl.NumberFormat('zh-CN').format(hoverPoint.volume) }}</b></span>
      </template>
      <span v-else class="readout-hint">十字光标悬停查看 OHLC 与成交量</span>
    </div>
    <div ref="host" class="chart-canvas" role="img" aria-label="股票价格和成交量图表，支持触摸或鼠标缩放拖动"></div>
    <p v-if="chartError" class="chart-error" role="alert">{{ chartError }}</p>
  </div>
</template>
