import * as ui from '@zos/ui'
import * as sensor from '@zos/sensor'
import { GLYPH_METRICS, PALETTE } from './glyphs'

const W = ui.widget || (typeof hmUI !== 'undefined' && hmUI.widget)
const PROP = ui.prop || (typeof hmUI !== 'undefined' && hmUI.prop)
const ALIGN = ui.align || (typeof hmUI !== 'undefined' && hmUI.align)
const SL = ui.show_level || (typeof hmUI !== 'undefined' && hmUI.show_level)

const EDIT_PRIMARY_ID = 101
const EDIT_SECONDARY_ID = 102

const PRIMARY_TYPE_BASE = 100100
const SECONDARY_TYPE_BASE = 100200

const DAYS_EN = ['', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
const MONTHS_EN = ['', 'JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
const DAYS_ES = ['', 'LUN', 'MAR', 'MIE', 'JUE', 'VIE', 'SAB', 'DOM']
const MONTHS_ES = ['', 'ENE', 'FEB', 'MAR', 'ABR', 'MAY', 'JUN', 'JUL', 'AGO', 'SEP', 'OCT', 'NOV', 'DIC']
const DAYS_SC = ['', '周一', '周二', '周三', '周四', '周五', '周六', '周日']
const MONTHS_SC = ['', '1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月']
const DAYS_TC = ['', '週一', '週二', '週三', '週四', '週五', '週六', '週日']
const MONTHS_TC = ['', '1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月']

const WEATHER_TEXT_EN = [
  'CLOUDY', 'SHOWER', 'SNOW', 'CLEAR', 'OVERCAST',
  'L.RAIN', 'L.SNOW', 'RAIN', 'SNOW', 'H.SNOW',
  'H.RAIN', 'SAND', 'SLEET', 'FOG', 'HAZE',
  'STORM', 'BLIZZARD', 'DUST', 'RAIN', 'HAIL',
  'STORM', 'STORM', 'SAND', 'SAND', 'STORM',
  'CLOUDY', 'CLOUDY', 'RAIN', 'CLEAR',
]
const WEATHER_TEXT_ES = [
  'NUBLADO', 'CHUBASCO', 'NIEVE', 'DESPEJADO', 'CUBIERTO',
  'LLOVIZNA', 'NIEVE', 'LLUVIA', 'NIEVE', 'NEVADA',
  'LLUVIA', 'ARENA', 'AGUANIEVE', 'NIEBLA', 'BRUMA',
  'TORMENTA', 'VENTISCA', 'POLVO', 'LLUVIA', 'GRANIZO',
  'TORMENTA', 'TORMENTA', 'ARENA', 'ARENA', 'TORMENTA',
  'NUBLADO', 'NUBLADO', 'LLUVIA', 'DESPEJADO',
]
const WEATHER_TEXT_SC = [
  '多云', '阵雨', '阵雪', '晴', '阴',
  '小雨', '小雪', '中雨', '中雪', '大雪',
  '大雨', '沙尘暴', '雨夹雪', '雾', '霾',
  '雷阵雨', '暴雪', '浮尘', '暴雨', '冰雹',
  '雷阵雨', '大暴雨', '扬沙', '强沙尘', '暴雨',
  '多云', '多云', '雨', '晴',
]
const WEATHER_TEXT_TC = [
  '多雲', '陣雨', '陣雪', '晴', '陰',
  '小雨', '小雪', '中雨', '中雪', '大雪',
  '大雨', '沙塵暴', '雨夾雪', '霧', '霾',
  '雷陣雨', '暴雪', '浮塵', '暴雨', '冰雹',
  '雷陣雨', '大暴雨', '揚沙', '強沙塵', '暴雨',
  '多雲', '多雲', '雨', '晴',
]

const DATA_FONT_WHITE = Array.from({ length: 10 }, (_, i) => `data/white/${i}.png`)
const DATA_FONT_TOP = Array.from({ length: 10 }, (_, i) => `data/top/${i}.png`)
const WEATHER_IMAGES = Array.from({ length: 29 }, (_, i) => `icons/weather/${i}.png`)

const HEART_COLOR = 0xFF435A
const DIVIDER_COLOR = 0x6E6E6E
const SUB_GRAY_HEX = 0xC3C3C3

const SPARK_BOX = { x: 175, y: 398, w: 130, h: 18 }
const FALLBACK_SPARK_REL = [
  { x: 0, y: 12 },
  { x: 10, y: 7 },
  { x: 20, y: 11 },
  { x: 30, y: 4 },
  { x: 40, y: 10 },
  { x: 50, y: 7 },
  { x: 60, y: 13 },
  { x: 70, y: 11 },
  { x: 80, y: 5 },
  { x: 90, y: 12 },
  { x: 100, y: 8 },
  { x: 110, y: 4 },
  { x: 120, y: 9 },
  { x: 130, y: 10 },
]

function getLocaleKey() {
  try {
    const code =
      typeof hmSetting !== 'undefined' && typeof hmSetting.getLanguage === 'function'
        ? hmSetting.getLanguage()
        : 2
    if (code === 0) return 'sc'
    if (code === 1) return 'tc'
    if (code === 3) return 'es'
  } catch (_e) {}
  return 'en'
}

function resolveDataType(key) {
  if (ui.data_type && ui.data_type[key] !== undefined) {
    return ui.data_type[key]
  }
  if (typeof hmUI !== 'undefined' && hmUI.data_type && hmUI.data_type[key] !== undefined) {
    return hmUI.data_type[key]
  }
  return undefined
}

function safeCreateSensor(Ctor) {
  try {
    return Ctor ? new Ctor() : null
  } catch (_e) {
    return null
  }
}

function buildSparklinePoints(todayData, currentMinOfDay) {
  if (!Array.isArray(todayData) || todayData.length === 0) {
    return FALLBACK_SPARK_REL
  }
  const endIdx = Math.min(todayData.length - 1, Math.max(0, currentMinOfDay))
  const windowMins = 180
  const startIdx = Math.max(0, endIdx - windowMins + 1)

  const buckets = 26
  const sliceLen = Math.max(1, endIdx - startIdx + 1)
  const step = sliceLen / buckets
  const averaged = []

  for (let b = 0; b < buckets; b++) {
    const bStart = Math.floor(startIdx + b * step)
    const bEnd = Math.min(endIdx, Math.floor(startIdx + (b + 1) * step))
    let sum = 0
    let cnt = 0
    for (let i = bStart; i <= bEnd; i++) {
      const v = todayData[i]
      if (typeof v === 'number' && v > 25 && v < 240) {
        sum += v
        cnt++
      }
    }
    if (cnt > 0) {
      averaged.push({ idx: b, val: sum / cnt })
    }
  }

  if (averaged.length < 2) {
    return FALLBACK_SPARK_REL
  }

  let minV = Infinity
  let maxV = -Infinity
  for (let i = 0; i < averaged.length; i++) {
    if (averaged[i].val < minV) minV = averaged[i].val
    if (averaged[i].val > maxV) maxV = averaged[i].val
  }

  const span = Math.max(18, maxV - minV)
  const mid = (minV + maxV) / 2
  const low = mid - span / 2
  const high = mid + span / 2

  const padY = 2
  const usableH = SPARK_BOX.h - padY * 2

  return averaged.map((pt, i) => {
    const nx = Math.round((i / (averaged.length - 1)) * SPARK_BOX.w)
    const norm = Math.max(0, Math.min(1, (pt.val - low) / (high - low)))
    const ny = Math.round(padY + (1 - norm) * usableH)
    return { x: nx, y: ny }
  })
}

WatchFace({
  onInit() {
    this._cleanups = []
  },

  build() {
    const showNormal = SL.ONLY_NORMAL
    const showAod = SL.ONLY_AOD
    const showEdit = SL.ONLY_EDIT

    const lang = getLocaleKey()
    const DAYS = lang === 'sc' ? DAYS_SC : lang === 'tc' ? DAYS_TC : lang === 'es' ? DAYS_ES : DAYS_EN
    const MONTHS = lang === 'sc' ? MONTHS_SC : lang === 'tc' ? MONTHS_TC : lang === 'es' ? MONTHS_ES : MONTHS_EN
    const WEATHER_TEXT = lang === 'sc' ? WEATHER_TEXT_SC : lang === 'tc' ? WEATHER_TEXT_TC : lang === 'es' ? WEATHER_TEXT_ES : WEATHER_TEXT_EN
    const DEFAULT_CLEAR = lang === 'sc' || lang === 'tc' ? '晴' : lang === 'es' ? 'DESPEJADO' : 'CLEAR'
    const ENERGY_LABEL = lang === 'sc' || lang === 'tc' ? '能量' : lang === 'es' ? 'ENERGÍA' : 'ENERGY'

    // 1. Editable Color Selectors (Grid Label Accent + Minute Digit Color)
    ui.createWidget(W.WATCHFACE_EDIT_MASK, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: 'editor/mask.png',
      show_level: showEdit,
    })

    const primaryGroup = ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
      edit_id: EDIT_PRIMARY_ID,
      x: 72,
      y: 162,
      w: 156,
      h: 136,
      select_image: 'editor/select.png',
      un_select_image: 'editor/unselect.png',
      default_type: PRIMARY_TYPE_BASE + 0, // Cyan default
      optional_types: PALETTE.map((c, idx) => ({
        type: PRIMARY_TYPE_BASE + idx,
        preview: `editor/primary_${c.key}.png`,
        title_en: `Data: ${c.name}`,
        title_sc: `数据: ${c.nameSc || c.name}`,
        title_tc: `數據: ${c.nameTc || c.name}`,
      })),
      count: PALETTE.length,
      tips_BG: 'editor/tips.png',
      tips_x: 10,
      tips_y: 142,
      tips_width: 136,
      tips_margin: 4,
    })

    const secondaryGroup = ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
      edit_id: EDIT_SECONDARY_ID,
      x: 252,
      y: 162,
      w: 156,
      h: 136,
      select_image: 'editor/select.png',
      un_select_image: 'editor/unselect.png',
      default_type: SECONDARY_TYPE_BASE + 1, // White default
      optional_types: PALETTE.map((c, idx) => ({
        type: SECONDARY_TYPE_BASE + idx,
        preview: `editor/secondary_${c.key}.png`,
        title_en: `Min: ${c.name}`,
        title_sc: `分钟: ${c.nameSc || c.name}`,
        title_tc: `分鐘: ${c.nameTc || c.name}`,
      })),
      count: PALETTE.length,
      tips_BG: 'editor/tips.png',
      tips_x: 10,
      tips_y: 142,
      tips_width: 136,
      tips_margin: 4,
    })

    const readTheme = () => {
      const pRaw = primaryGroup.getProperty(PROP.CURRENT_TYPE)
      const sRaw = secondaryGroup.getProperty(PROP.CURRENT_TYPE)
      const pI = Math.max(0, Math.min(PALETTE.length - 1, (typeof pRaw === 'number' && pRaw >= PRIMARY_TYPE_BASE ? pRaw : PRIMARY_TYPE_BASE + 0) - PRIMARY_TYPE_BASE))
      const sI = Math.max(0, Math.min(PALETTE.length - 1, (typeof sRaw === 'number' && sRaw >= SECONDARY_TYPE_BASE ? sRaw : SECONDARY_TYPE_BASE + 1) - SECONDARY_TYPE_BASE))
      return { primary: PALETTE[pI], secondary: PALETTE[sI] }
    }

    let { primary, secondary } = readTheme()

    // 2. Transparent RGBA Background (Top Battery Capsule + 2x2 Crosshair Grid)
    ui.createWidget(W.IMG, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: 'bg.png',
      show_level: showNormal,
    })

    ui.createWidget(W.FILL_RECT, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      color: 0x000000,
      show_level: showAod,
    })

    // 3. Top Battery Inside Capsule (centered inside x=164..316, y=38..80)
    const battIconWidget = ui.createWidget(W.IMG, {
      x: 182,
      y: 48,
      w: 44,
      h: 22,
      src: 'icons/battery/white/2.png',
      show_level: showNormal,
    })
    const battTextWidget = ui.createWidget(W.TEXT, {
      x: 234,
      y: 40,
      w: 76,
      h: 36,
      text: '--%',
      color: 0xFFFFFF,
      text_size: 28,
      align_h: ALIGN.LEFT,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })

    // 4. Weather Condition Icon + Temp + Supplementary Condition Text | Unified Date
    const weatherDt = resolveDataType('WEATHER')
    if (weatherDt !== undefined) {
      ui.createWidget(W.IMG_LEVEL, {
        x: 92,
        y: 100,
        w: 30,
        h: 28,
        image_array: WEATHER_IMAGES,
        image_length: WEATHER_IMAGES.length,
        type: weatherDt,
        show_level: showNormal,
      })
    }
    const weatherCurDt = resolveDataType('WEATHER_CURRENT')
    if (weatherCurDt !== undefined) {
      ui.createWidget(W.TEXT_IMG, {
        x: 124,
        y: 100,
        w: 60,
        h: 30,
        font_array: DATA_FONT_TOP,
        negative_image: 'data/top/minus.png',
        unit_en: 'data/top/degree.png',
        unit_sc: 'data/top/degree.png',
        unit_tc: 'data/top/degree.png',
        invalid_image: 'data/top/invalid.png',
        align_h: ALIGN.CENTER_H,
        h_space: 1,
        type: weatherCurDt,
        show_level: showNormal,
      })
    }

    const weatherCondWidget = ui.createWidget(W.TEXT, {
      x: 74,
      y: 129,
      w: 116,
      h: 18,
      text: DEFAULT_CLEAR,
      color: SUB_GRAY_HEX,
      text_size: 14,
      align_h: ALIGN.CENTER_H,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })

    ui.createWidget(W.FILL_RECT, {
      x: 200,
      y: 102,
      w: 2,
      h: 42,
      color: DIVIDER_COLOR,
      show_level: showNormal,
    })

    const dateWidget = ui.createWidget(W.TEXT, {
      x: 214,
      y: 104,
      w: 196,
      h: 38,
      text: `${DAYS[7]} 08 ${MONTHS[11]}`,
      color: 0xFFFFFF,
      text_size: 26,
      align_h: ALIGN.LEFT,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })

    const aodDateWidget = ui.createWidget(W.TEXT, {
      x: 90,
      y: 280,
      w: 300,
      h: 34,
      text: `${DAYS[7]} 08 ${MONTHS[11]}`,
      color: 0x9E9E9E,
      text_size: 24,
      align_h: ALIGN.CENTER_H,
      align_v: ALIGN.CENTER_V,
      show_level: showAod,
    })

    // 5. Optically Centered Ultra-Rounded Digital Clock (identical y=166 in Normal & AOD to avoid jump)
    const normalClockDigits = Array.from({ length: 5 }, () =>
      ui.createWidget(W.IMG, {
        x: 0,
        y: 166,
        src: 'clock/white/0.png',
        show_level: showNormal,
      }),
    )

    const aodClockDigits = Array.from({ length: 5 }, () =>
      ui.createWidget(W.IMG, {
        x: 0,
        y: 166,
        src: 'clock_aod/white/0.png',
        show_level: showAod,
      }),
    )

    // 6. 2x2 Open Crosshair Biometric Grid (HRV, RHR, ENERGY, PAI)
    const quadSpecs = [
      { label: 'HRV', dataKey: 'HRV', lx: 82, ly: 282, vx: 168, vy: 278 },
      { label: 'RHR', dataKey: 'RHR', lx: 252, ly: 282, vx: 338, vy: 276 },
      { label: ENERGY_LABEL, dataKey: 'BIO_CHARGE', lx: 82, ly: 322, vx: 168, vy: 318 },
      { label: 'PAI', dataKey: 'PAI_WEEKLY', lx: 252, ly: 322, vx: 338, vy: 318 },
    ]

    let rhrValueWidget = null
    const labelWidgets = []

    quadSpecs.forEach((spec) => {
      labelWidgets.push(
        ui.createWidget(W.TEXT, {
          x: spec.lx,
          y: spec.ly,
          w: 80,
          h: 26,
          text: spec.label,
          color: primary.normalHex,
          text_size: 18,
          align_h: ALIGN.CENTER_H,
          align_v: ALIGN.CENTER_V,
          show_level: showNormal,
        }),
      )

      if (spec.dataKey === 'RHR') {
        rhrValueWidget = ui.createWidget(W.TEXT, {
          x: spec.vx,
          y: spec.vy,
          w: 64,
          h: 34,
          text: '--',
          color: 0xFFFFFF,
          text_size: 30,
          align_h: ALIGN.LEFT,
          align_v: ALIGN.CENTER_V,
          show_level: showNormal,
        })
      } else {
        const dt = resolveDataType(spec.dataKey)
        if (dt !== undefined) {
          ui.createWidget(W.TEXT_IMG, {
            x: spec.vx,
            y: spec.vy + 2,
            w: 64,
            h: 32,
            font_array: DATA_FONT_WHITE,
            invalid_image: 'data/white/invalid.png',
            align_h: ALIGN.LEFT,
            h_space: 1,
            type: dt,
            show_level: showNormal,
          })
        } else {
          ui.createWidget(W.TEXT, {
            x: spec.vx,
            y: spec.vy,
            w: 64,
            h: 34,
            text: '--',
            color: 0xFFFFFF,
            text_size: 30,
            align_h: ALIGN.LEFT,
            align_v: ALIGN.CENTER_V,
            show_level: showNormal,
          })
        }
      }
    })

    // 7. Bottom Heart Rate + Sparkline (within safe round-screen margins)
    ui.createWidget(W.IMG, {
      x: 198,
      y: 362,
      w: 30,
      h: 28,
      src: 'icons/heart.png',
      show_level: showNormal,
    })

    const hrDt = resolveDataType('HEART')
    if (hrDt !== undefined) {
      ui.createWidget(W.TEXT_IMG, {
        x: 236,
        y: 360,
        w: 84,
        h: 32,
        font_array: DATA_FONT_WHITE,
        invalid_image: 'data/white/invalid.png',
        align_h: ALIGN.LEFT,
        h_space: 1,
        type: hrDt,
        show_level: showNormal,
      })
    }

    const sparklineWidget = W.GRADKIENT_POLYLINE
      ? ui.createWidget(W.GRADKIENT_POLYLINE, {
          x: SPARK_BOX.x,
          y: SPARK_BOX.y,
          w: SPARK_BOX.w,
          h: SPARK_BOX.h,
          line_color: HEART_COLOR,
          line_width: 3,
          show_level: showNormal,
        })
      : null

    const sparkDotWidget = ui.createWidget(W.CIRCLE, {
      center_x: -20,
      center_y: -20,
      radius: 3,
      color: HEART_COLOR,
      show_level: showNormal,
    })

    // 8. Touch Shortcuts
    if (hrDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: 170,
        y: 356,
        w: 140,
        h: 48,
        src: '',
        type: hrDt,
        show_level: showNormal,
      })
    }
    if (weatherCurDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: 74,
        y: 98,
        w: 118,
        h: 50,
        src: '',
        type: weatherCurDt,
        show_level: showNormal,
      })
    }

    // 9. Sensors & Dynamic Updates
    const timeSensor = new sensor.Time()
    const batterySensor = new sensor.Battery()
    const heartSensor = new sensor.HeartRate()
    const weatherSensor = safeCreateSensor(sensor.Weather)

    const layoutGlyphRow = (widgets, chars, folderPrefix, accentKey, metricSet, gapDigit, gapColon) => {
      let totalW = 0
      const widths = []
      for (let i = 0; i < 5; i++) {
        const ch = chars[i]
        const w = ch === null ? 0 : (metricSet[ch]?.w || 0)
        widths.push(w)
        if (ch !== null) {
          totalW += w
          if (i < 4) {
            totalW += i === 1 || i === 2 ? gapColon : gapDigit
          }
        }
      }
      let curX = Math.round((480 - totalW) / 2)
      for (let i = 0; i < 5; i++) {
        const ch = chars[i]
        const widget = widgets[i]
        if (ch === null) {
          widget.setProperty(PROP.VISIBLE, false)
          continue
        }
        const colorFolder = i >= 3 ? accentKey : 'white'
        const fname = ch === ':' ? 'colon.png' : `${ch}.png`
        widget.setProperty(PROP.VISIBLE, true)
        widget.setProperty(PROP.X, curX)
        widget.setProperty(PROP.SRC, `${folderPrefix}/${colorFolder}/${fname}`)
        curX += widths[i] + (i === 1 || i === 2 ? gapColon : gapDigit)
      }
    }

    const updateWeatherMeta = () => {
      try {
        const hour = timeSensor.getHours()
        const curMin = hour * 60 + timeSensor.getMinutes()
        let isNight = hour < 6 || hour >= 19
        let condText = DEFAULT_CLEAR

        if (weatherSensor) {
          const info =
            typeof weatherSensor.getForecast === 'function'
              ? weatherSensor.getForecast()
              : typeof weatherSensor.getForecastWeather === 'function'
                ? weatherSensor.getForecastWeather()
                : null

          const fcList = info && info.forecastData && info.forecastData.data
          if (Array.isArray(fcList) && fcList.length > 0) {
            const idx = fcList[0].index
            if (typeof idx === 'number' && idx >= 0 && idx < WEATHER_TEXT.length) {
              condText = WEATHER_TEXT[idx]
              if (idx >= 26 && idx <= 28) isNight = true
            }
          }

          const tideList = info && info.tideData && info.tideData.data
          if (Array.isArray(tideList) && tideList.length > 0) {
            const sr = tideList[0].sunrise
            const ss = tideList[0].sunset
            if (sr && ss && typeof sr.hour === 'number' && typeof ss.hour === 'number') {
              const srMin = sr.hour * 60 + (sr.minute || 0)
              const ssMin = ss.hour * 60 + (ss.minute || 0)
              isNight = curMin < srMin || curMin >= ssMin
            }
          }
        }

        weatherCondWidget.setProperty(PROP.TEXT, condText)
      } catch (_e) {}
    }

    const updateTime = () => {
      const hourFmt = timeSensor.getHourFormat()
      const rawHour = timeSensor.getFormatHour()
      const min = timeSensor.getMinutes()
      const hourStr = hourFmt === 0 ? String(rawHour) : String(rawHour).padStart(2, '0')
      const minStr = String(min).padStart(2, '0')

      const chars = [
        hourStr.length === 2 ? hourStr[0] : null,
        hourStr.length === 2 ? hourStr[1] : hourStr[0],
        ':',
        minStr[0],
        minStr[1],
      ]

      layoutGlyphRow(normalClockDigits, chars, 'clock', secondary.key, GLYPH_METRICS.normal, 6, 10)
      layoutGlyphRow(aodClockDigits, chars, 'clock_aod', secondary.key, GLYPH_METRICS.aod, 6, 10)
      updateWeatherMeta()
    }

    const updateDate = () => {
      const wd = DAYS[timeSensor.getDay()] || DAYS[1]
      const dd = String(timeSensor.getDate()).padStart(2, '0')
      const mm = MONTHS[timeSensor.getMonth()] || MONTHS[1]
      const text = `${wd} ${dd} ${mm}`
      dateWidget.setProperty(PROP.TEXT, text)
      aodDateWidget.setProperty(PROP.TEXT, text)
    }

    const updateBattery = () => {
      const pct = Math.max(0, Math.min(100, batterySensor.getCurrent() || 0))
      const lvlIdx = pct <= 15 ? 0 : pct <= 35 ? 1 : pct <= 60 ? 2 : pct <= 85 ? 3 : 4
      const txt = `${pct}%`
      const textW = txt.length * 16 + 4
      const totalW = 44 + 8 + textW
      const startX = Math.round((480 - totalW) / 2)
      battIconWidget.setProperty(PROP.X, startX)
      battIconWidget.setProperty(PROP.SRC, `icons/battery/white/${lvlIdx}.png`)
      battTextWidget.setProperty(PROP.X, startX + 52)
      battTextWidget.setProperty(PROP.TEXT, txt)
    }

    const updateResting = () => {
      if (!rhrValueWidget) return
      const rhr = heartSensor.getResting()
      rhrValueWidget.setProperty(PROP.TEXT, rhr && rhr > 0 ? String(rhr) : '--')
    }

    const updateSparkline = () => {
      try {
        const today = heartSensor.getToday()
        const curMin = timeSensor.getHours() * 60 + timeSensor.getMinutes()
        if (!sparklineWidget) return
        const pts = buildSparklinePoints(today, curMin)
        sparklineWidget.clear()
        if (pts.length >= 2) {
          sparklineWidget.addLine({ data: pts, count: pts.length })
          const last = pts[pts.length - 1]
          sparkDotWidget.setProperty(PROP.CENTER_X, SPARK_BOX.x + last.x)
          sparkDotWidget.setProperty(PROP.CENTER_Y, SPARK_BOX.y + last.y)
        } else {
          sparkDotWidget.setProperty(PROP.CENTER_X, -20)
          sparkDotWidget.setProperty(PROP.CENTER_Y, -20)
        }
      } catch (_e) {}
    }

    const refreshAll = () => {
      const nextTheme = readTheme()
      if (nextTheme.primary.key !== primary.key || nextTheme.secondary.key !== secondary.key) {
        primary = nextTheme.primary
        secondary = nextTheme.secondary
        labelWidgets.forEach((lw) => lw.setProperty(PROP.COLOR, primary.normalHex))
      }
      updateTime()
      updateDate()
      updateBattery()
      updateResting()
      updateSparkline()
    }

    refreshAll()

    timeSensor.onPerMinute(updateTime)
    timeSensor.onPerDay(updateDate)
    batterySensor.onChange(updateBattery)
    heartSensor.onRestingChange(updateResting)
    heartSensor.onLastChange(updateSparkline)

    ui.createWidget(W.WIDGET_DELEGATE, {
      resume_call: refreshAll,
    })

    this._cleanups.push(() => {
      try {
        timeSensor.offPerMinute(updateTime)
        timeSensor.offPerDay(updateDate)
        batterySensor.offChange(updateBattery)
        heartSensor.offRestingChange(updateResting)
        heartSensor.offLastChange(updateSparkline)
      } catch (_e) {}
    })
  },

  onDestroy() {
    if (this._cleanups) {
      this._cleanups.forEach((fn) => fn())
      this._cleanups = []
    }
  },
})
