import * as ui from '@zos/ui'
import * as sensor from '@zos/sensor'
import { GLYPH_METRICS, SLOT_FONT_METRICS, ACCENT_COLORS, SLOT_METRICS } from './glyphs'

const W = ui.widget || (typeof hmUI !== 'undefined' && hmUI.widget)
const PROP = ui.prop || (typeof hmUI !== 'undefined' && hmUI.prop)
const ALIGN = ui.align || (typeof hmUI !== 'undefined' && hmUI.align)
const SL = ui.show_level || (typeof hmUI !== 'undefined' && hmUI.show_level)

const EDIT_ACCENT_ID = 100
const EDIT_SLOT_IDS = [101, 102, 103]
const ACCENT_BASE = 100000
const SLOT_BASES = [100100, 100200, 100300]
const DEFAULT_ACCENT_IDX = 0 // Alpine Red (#E02204)
const DEFAULT_SLOT_IDXS = [0, 1, 2] // Sunrise, Altitude, Sunset

const TEMP_CUR_FONT = Array.from({ length: 10 }, (_, i) => `data/temp_cur/${i}.png`)
const TEMP_MM_FONT = Array.from({ length: 10 }, (_, i) => `data/temp_mm/${i}.png`)
const SLOT_DIGIT_FONT = Array.from({ length: 10 }, (_, i) => `data/slot/${i}.png`)

const SYSTEM_SLOT_DT = {
  hrv: 'HRV',
  bio: 'BIO_CHARGE',
  pai: 'PAI_WEEKLY',
}

const SLOT_CLICK_DT = {
  sunrise: 'WEATHER_CURRENT',
  sunset: 'WEATHER_CURRENT',
  alt: 'ALTIMETER',
  baro: 'ALTIMETER',
  hr: 'HEART',
  rhr: 'HEART',
  steps: 'STEP',
  kcal: 'CAL',
  dist: 'DISTANCE',
  hrv: 'HRV',
  bio: 'BIO_CHARGE',
  pai: 'PAI_WEEKLY',
  spo2: 'SPO2',
}

const WEEKDAYS = {
  en: ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN'],
  es: ['LUN', 'MAR', 'MIE', 'JUE', 'VIE', 'SAB', 'DOM'],
  sc: ['周一', '周二', '周三', '周四', '周五', '周六', '周日'],
  tc: ['週一', '週二', '週三', '週四', '週五', '週六', '週日'],
}

const MONTHS = {
  en: ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'],
  es: ['ENE', 'FEB', 'MAR', 'ABR', 'MAY', 'JUN', 'JUL', 'AGO', 'SEP', 'OCT', 'NOV', 'DIC'],
  sc: ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'],
  tc: ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'],
}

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

function isFahrenheit() {
  try {
    if (typeof hmSetting !== 'undefined' && typeof hmSetting.getTemperatureUnit === 'function') {
      return hmSetting.getTemperatureUnit() === 1
    }
  } catch (_e) {}
  return false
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

function readEditIndex(group, base, len, defaultIdx) {
  try {
    const raw = group.getProperty(PROP.CURRENT_TYPE)
    if (typeof raw !== 'number' || raw < base) return defaultIdx
    return Math.max(0, Math.min(len - 1, raw - base))
  } catch (_e) {
    return defaultIdx
  }
}

function safeCreateSensor(Ctor) {
  try {
    return Ctor ? new Ctor() : null
  } catch (_e) {
    return null
  }
}

function pad2(n) {
  return n < 10 ? `0${n}` : String(n)
}

function charToSlotKey(ch) {
  if (ch === ':') return 'colon'
  if (ch === '.') return 'dot'
  if (ch === '-') return 'dash'
  if (ch === '%') return 'pct'
  if (ch === 'k' || ch === 'K') return 'k'
  return ch
}

function renderSpriteText(widgets, textStr, centerX, y, gap = 2, leftAlignedX = null) {
  const items = []
  let totalW = 0
  for (let i = 0; i < textStr.length; i++) {
    const key = charToSlotKey(textStr[i])
    const m = SLOT_FONT_METRICS[key]
    if (!m) continue
    items.push({ key, w: m.w, h: m.h })
    totalW += m.w
  }
  if (items.length > 1) totalW += gap * (items.length - 1)

  let curX = leftAlignedX !== null ? leftAlignedX : Math.round(centerX - totalW / 2)
  for (let i = 0; i < widgets.length; i++) {
    const w = widgets[i]
    if (i >= items.length) {
      w.setProperty(PROP.VISIBLE, false)
    } else {
      const item = items[i]
      w.setProperty(PROP.MORE, {
        x: curX,
        y,
        w: item.w,
        h: item.h,
        src: `data/slot/${item.key}.png`,
      })
      w.setProperty(PROP.VISIBLE, true)
      curX += item.w + gap
    }
  }
  return totalW
}

WatchFace({
  onInit() {
    this._cleanups = []
  },

  build() {
    const showNormal = SL.ONLY_NORMAL
    const showAod = SL.ONLY_AOD
    const showEdit = SL.ONLY_EDIT

    // Pure black canvas for both Normal and AOD modes
    ui.createWidget(W.FILL_RECT, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      color: 0x000000,
      show_level: showNormal | showAod,
    })

    // 1. On-watch Editor: Mask + Accent Color + 3 Customizable Metric Slots
    ui.createWidget(W.WATCHFACE_EDIT_MASK, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: 'editor/mask.png',
      show_level: showEdit,
    })

    const accentGroup = ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
      edit_id: EDIT_ACCENT_ID,
      x: 110,
      y: 54,
      w: 260,
      h: 86,
      select_image: 'editor/select_accent.png',
      un_select_image: 'editor/unselect_accent.png',
      default_type: ACCENT_BASE + DEFAULT_ACCENT_IDX,
      optional_types: ACCENT_COLORS.map((c, idx) => ({
        type: ACCENT_BASE + idx,
        preview: `editor/accent_${c.key}.png`,
        title_en: c.label,
        title_sc: c.labelSc,
        title_tc: c.labelTc,
      })),
      count: ACCENT_COLORS.length,
      tips_BG: 'editor/tips.png',
      tips_x: 46,
      tips_y: -34,
      tips_width: 168,
      tips_margin: 4,
    })

    const slotCenters = [122, 240, 358]
    const slotGroups = slotCenters.map((cx, slotIdx) => {
      const base = SLOT_BASES[slotIdx]
      const slotNameEn = slotIdx === 0 ? 'Left' : slotIdx === 1 ? 'Center' : 'Right'
      const slotNameSc = slotIdx === 0 ? '左' : slotIdx === 1 ? '中' : '右'
      return ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
        edit_id: EDIT_SLOT_IDS[slotIdx],
        x: cx - 52,
        y: 290,
        w: 104,
        h: 86,
        select_image: 'editor/select_slot.png',
        un_select_image: 'editor/unselect_slot.png',
        default_type: base + DEFAULT_SLOT_IDXS[slotIdx],
        optional_types: SLOT_METRICS.map((m, idx) => ({
          type: base + idx,
          preview: `editor/slot_${m.key}.png`,
          title_en: `${slotNameEn}: ${m.label}`,
          title_sc: `${slotNameSc}: ${m.labelSc}`,
          title_tc: `${slotNameSc}: ${m.labelTc}`,
        })),
        count: SLOT_METRICS.length,
        tips_BG: 'editor/tips.png',
        tips_x: -32,
        tips_y: -36,
        tips_width: 168,
        tips_margin: 4,
      })
    })

    // 2. Row 1: Date (MON  20  OCT)
    const dateWeekdayW = ui.createWidget(W.TEXT, {
      x: 112,
      y: 56,
      w: 92,
      h: 34,
      text: 'MON',
      text_size: 26,
      color: 0xf2f2f2,
      align_h: ALIGN.RIGHT,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })

    const dateDayW = ui.createWidget(W.TEXT, {
      x: 214,
      y: 55,
      w: 52,
      h: 36,
      text: '20',
      text_size: 28,
      color: ACCENT_COLORS[0].hex,
      align_h: ALIGN.CENTER_H,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })

    const dateMonthW = ui.createWidget(W.TEXT, {
      x: 276,
      y: 56,
      w: 92,
      h: 34,
      text: 'OCT',
      text_size: 26,
      color: 0xf2f2f2,
      align_h: ALIGN.LEFT,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })

    // 3. Row 2: Temperature Strip (↓ 12°  |  18°C  |  ↑ 24°)
    const sepLeftW = ui.createWidget(W.IMG, {
      x: 182,
      y: 110,
      w: 3,
      h: 22,
      src: 'icons/temp/red/sep.png',
      show_level: showNormal,
    })

    const sepRightW = ui.createWidget(W.IMG, {
      x: 295,
      y: 110,
      w: 3,
      h: 22,
      src: 'icons/temp/red/sep.png',
      show_level: showNormal,
    })

    const arrowDownW = ui.createWidget(W.IMG, {
      x: 96,
      y: 112,
      w: 12,
      h: 18,
      src: 'icons/temp/red/down.png',
      show_level: showNormal,
    })

    const arrowUpW = ui.createWidget(W.IMG, {
      x: 318,
      y: 112,
      w: 12,
      h: 18,
      src: 'icons/temp/red/up.png',
      show_level: showNormal,
    })

    const weatherLowDt = resolveDataType('WEATHER_LOW')
    const weatherCurDt = resolveDataType('WEATHER_CURRENT')
    const weatherHighDt = resolveDataType('WEATHER_HIGH')
    const curUnitImg = isFahrenheit() ? 'data/temp_cur/degf.png' : 'data/temp_cur/degc.png'

    let lowFallbackW = null
    if (weatherLowDt !== undefined) {
      ui.createWidget(W.TEXT_IMG, {
        x: 112,
        y: 110,
        w: 66,
        h: 25,
        font_array: TEMP_MM_FONT,
        negative_image: 'data/temp_mm/minus.png',
        unit_en: 'data/temp_mm/deg.png',
        unit_sc: 'data/temp_mm/deg.png',
        unit_tc: 'data/temp_mm/deg.png',
        invalid_image: 'data/temp_mm/invalid.png',
        align_h: ALIGN.LEFT,
        h_space: 1,
        type: weatherLowDt,
        show_level: showNormal,
      })
    } else {
      lowFallbackW = ui.createWidget(W.TEXT, {
        x: 112,
        y: 106,
        w: 66,
        h: 30,
        text: '--°',
        text_size: 23,
        color: 0xe0e0e0,
        align_h: ALIGN.LEFT,
        align_v: ALIGN.CENTER_V,
        show_level: showNormal,
      })
    }

    if (weatherCurDt !== undefined) {
      ui.createWidget(W.TEXT_IMG, {
        x: 188,
        y: 108,
        w: 104,
        h: 28,
        font_array: TEMP_CUR_FONT,
        negative_image: 'data/temp_cur/minus.png',
        unit_en: curUnitImg,
        unit_sc: curUnitImg,
        unit_tc: curUnitImg,
        invalid_image: 'data/temp_cur/invalid.png',
        align_h: ALIGN.CENTER_H,
        h_space: 1,
        type: weatherCurDt,
        show_level: showNormal,
      })
    }

    let highFallbackW = null
    if (weatherHighDt !== undefined) {
      ui.createWidget(W.TEXT_IMG, {
        x: 334,
        y: 110,
        w: 66,
        h: 25,
        font_array: TEMP_MM_FONT,
        negative_image: 'data/temp_mm/minus.png',
        unit_en: 'data/temp_mm/deg.png',
        unit_sc: 'data/temp_mm/deg.png',
        unit_tc: 'data/temp_mm/deg.png',
        invalid_image: 'data/temp_mm/invalid.png',
        align_h: ALIGN.LEFT,
        h_space: 1,
        type: weatherHighDt,
        show_level: showNormal,
      })
    } else {
      highFallbackW = ui.createWidget(W.TEXT, {
        x: 334,
        y: 106,
        w: 66,
        h: 30,
        text: '--°',
        text_size: 23,
        color: 0xe0e0e0,
        align_h: ALIGN.LEFT,
        align_v: ALIGN.CENTER_V,
        show_level: showNormal,
      })
    }

    if (weatherCurDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: 84,
        y: 100,
        w: 312,
        h: 42,
        src: '',
        type: weatherCurDt,
        show_level: showNormal,
      })
    }

    // 4. Row 3: Hero Digital Clock (Normal + Outlined AOD at identical Y for zero jump)
    const clockY = 162
    const clockNormalWidgets = Array.from({ length: 5 }, () =>
      ui.createWidget(W.IMG, {
        x: 0,
        y: clockY,
        w: 96,
        h: 112,
        src: 'clock/normal/0.png',
        show_level: showNormal,
      })
    )

    const clockAodWidgets = Array.from({ length: 5 }, () =>
      ui.createWidget(W.IMG, {
        x: 0,
        y: clockY,
        w: 96,
        h: 112,
        src: 'clock/aod/0.png',
        show_level: showAod,
      })
    )

    // 5. Row 4: Three Customizable Metric Columns using Bai Jamjuree sprites
    const slotViews = slotCenters.map((cx) => {
      const boxX = cx - 52
      const iconW = ui.createWidget(W.IMG, {
        x: cx - 17,
        y: 296,
        w: 34,
        h: 34,
        src: 'icons/slot/red/sunrise.png',
        show_level: showNormal,
      })

      // Up to 6 custom-font sprite glyphs per slot (e.g. "06:42", "11608", "12.4")
      const spriteWidgets = Array.from({ length: 6 }, () => {
        const sw = ui.createWidget(W.IMG, {
          x: cx,
          y: 342,
          w: 24,
          h: 28,
          src: 'data/slot/0.png',
          show_level: showNormal,
        })
        sw.setProperty(PROP.VISIBLE, false)
        return sw
      })

      // System-only data types (HRV, BioCharge, PAI) backed by TEXT_IMG using the same Bai Jamjuree font
      const sysWidgets = {}
      Object.keys(SYSTEM_SLOT_DT).forEach((mKey) => {
        const dt = resolveDataType(SYSTEM_SLOT_DT[mKey])
        if (dt !== undefined) {
          const w = ui.createWidget(W.TEXT_IMG, {
            x: boxX,
            y: 342,
            w: 104,
            h: 28,
            font_array: SLOT_DIGIT_FONT,
            invalid_image: 'data/slot/invalid.png',
            align_h: ALIGN.CENTER_H,
            h_space: 2,
            type: dt,
            show_level: showNormal,
          })
          w.setProperty(PROP.VISIBLE, false)
          sysWidgets[mKey] = w
        }
      })

      // Tap shortcut overlays per selectable metric
      const clickWidgets = {}
      const uniqueClickDts = {}
      Object.keys(SLOT_CLICK_DT).forEach((mKey) => {
        const dtName = SLOT_CLICK_DT[mKey]
        const dt = resolveDataType(dtName)
        if (dt !== undefined && !uniqueClickDts[dtName]) {
          const cw = ui.createWidget(W.IMG_CLICK, {
            x: boxX,
            y: 292,
            w: 104,
            h: 82,
            src: '',
            type: dt,
            show_level: showNormal,
          })
          cw.setProperty(PROP.VISIBLE, false)
          uniqueClickDts[dtName] = cw
        }
        if (uniqueClickDts[dtName]) {
          clickWidgets[mKey] = uniqueClickDts[dtName]
        }
      })

      return { cx, iconW, spriteWidgets, sysWidgets, clickWidgets, uniqueClickDts }
    })

    // 6. Row 5: Bottom Battery ([icon] 90%) using Bai Jamjuree sprites
    const battIconW = ui.createWidget(W.IMG, {
      x: 180,
      y: 405,
      w: 36,
      h: 18,
      src: 'icons/batt/5.png',
      show_level: showNormal,
    })

    const battSpriteWidgets = Array.from({ length: 4 }, () => {
      const bw = ui.createWidget(W.IMG, {
        x: 226,
        y: 401,
        w: 24,
        h: 28,
        src: 'data/slot/0.png',
        show_level: showNormal,
      })
      bw.setProperty(PROP.VISIBLE, false)
      return bw
    })

    const battDt = resolveDataType('BATTERY')
    if (battDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: 164,
        y: 392,
        w: 152,
        h: 42,
        src: '',
        type: battDt,
        show_level: showNormal,
      })
    }

    // 7. Sensors
    const timeSensor = safeCreateSensor(sensor.Time)
    const batterySensor = safeCreateSensor(sensor.Battery)
    const weatherSensor = safeCreateSensor(sensor.Weather)
    const baroSensor = safeCreateSensor(sensor.Barometer)
    const hrSensor = safeCreateSensor(sensor.HeartRate)
    const stepSensor = safeCreateSensor(sensor.Step)
    const calSensor = safeCreateSensor(sensor.Calorie)
    const distSensor = safeCreateSensor(sensor.Distance)
    const paiSensor = safeCreateSensor(sensor.Pai)
    const spo2Sensor = safeCreateSensor(sensor.BloodOxygen)

    let activeAccentIdx = DEFAULT_ACCENT_IDX
    let activeSlotIdxs = DEFAULT_SLOT_IDXS.slice()

    const renderClockRow = (widgets, mode, chars) => {
      const metricsMap = GLYPH_METRICS[mode] || {}
      const gap = 8
      let totalW = 0
      const valid = []
      for (let i = 0; i < chars.length; i++) {
        const ch = chars[i]
        if (ch !== null) {
          const m = metricsMap[ch] || { w: 72, h: 104 }
          valid.push({ ch, w: m.w, h: m.h })
          totalW += m.w
        }
      }
      if (valid.length > 1) totalW += gap * (valid.length - 1)

      let curX = Math.round((480 - totalW) / 2)
      let vIdx = 0
      for (let i = 0; i < widgets.length; i++) {
        const w = widgets[i]
        if (chars[i] === null) {
          w.setProperty(PROP.VISIBLE, false)
        } else {
          const item = valid[vIdx++]
          const fname = item.ch === ':' ? 'colon' : item.ch
          w.setProperty(PROP.MORE, {
            x: curX,
            y: clockY,
            w: item.w,
            h: item.h,
            src: `clock/${mode}/${fname}.png`,
          })
          w.setProperty(PROP.VISIBLE, true)
          curX += item.w + gap
        }
      }
    }

    const updateTimeAndDate = () => {
      if (!timeSensor) return
      const is12h = timeSensor.getHourFormat() === 0
      const rawH = timeSensor.getFormatHour()
      const hStr = is12h ? String(rawH) : pad2(rawH)
      const mStr = pad2(timeSensor.getMinutes())
      const chars = [
        hStr.length === 2 ? hStr[0] : null,
        hStr.length === 2 ? hStr[1] : hStr[0],
        ':',
        mStr[0],
        mStr[1],
      ]
      renderClockRow(clockNormalWidgets, 'normal', chars)
      renderClockRow(clockAodWidgets, 'aod', chars)

      const loc = getLocaleKey()
      const wdArr = WEEKDAYS[loc] || WEEKDAYS.en
      const moArr = MONTHS[loc] || MONTHS.en
      const wdIdx = Math.max(0, Math.min(6, (timeSensor.getDay() || 1) - 1))
      const moIdx = Math.max(0, Math.min(11, (timeSensor.getMonth() || 1) - 1))
      const dayStr = pad2(timeSensor.getDate() || 1)

      dateWeekdayW.setProperty(PROP.TEXT, wdArr[wdIdx])
      dateDayW.setProperty(PROP.TEXT, dayStr)
      dateMonthW.setProperty(PROP.TEXT, moArr[moIdx])
    }

    const readForecast = () => {
      if (!weatherSensor) return null
      try {
        if (typeof weatherSensor.getForecast === 'function') return weatherSensor.getForecast()
        if (typeof weatherSensor.getForecastWeather === 'function') return weatherSensor.getForecastWeather()
      } catch (_e) {}
      return null
    }

    const updateWeatherFallback = () => {
      if (!lowFallbackW && !highFallbackW) return
      const info = readForecast()
      const fc = info && info.forecastData && info.forecastData.data && info.forecastData.data[0]
      if (lowFallbackW) {
        const v = fc && typeof fc.low === 'number' ? `${Math.round(fc.low)}°` : '--°'
        lowFallbackW.setProperty(PROP.TEXT, v)
      }
      if (highFallbackW) {
        const v = fc && typeof fc.high === 'number' ? `${Math.round(fc.high)}°` : '--°'
        highFallbackW.setProperty(PROP.TEXT, v)
      }
    }

    const formatMetricValue = (mKey) => {
      switch (mKey) {
        case 'sunrise':
        case 'sunset': {
          const info = readForecast()
          const tide = info && info.tideData && info.tideData.data && info.tideData.data[0]
          const t = tide && tide[mKey]
          if (t && typeof t.hour === 'number' && typeof t.minute === 'number') {
            return `${pad2(t.hour)}:${pad2(t.minute)}`
          }
          return '--:--'
        }
        case 'alt': {
          if (!baroSensor) return '--'
          try {
            const alt = baroSensor.getAltitude()
            if (typeof alt === 'number' && !Number.isNaN(alt) && alt > -1000 && alt < 10000) {
              return String(Math.round(alt))
            }
          } catch (_e) {}
          return '--'
        }
        case 'baro': {
          if (!baroSensor) return '--'
          try {
            const p = baroSensor.getAirPressure()
            if (typeof p === 'number' && !Number.isNaN(p) && p > 300) {
              return String(Math.round(p))
            }
          } catch (_e) {}
          return '--'
        }
        case 'hr': {
          if (!hrSensor) return '--'
          try {
            const v = hrSensor.getCurrent() || hrSensor.getLast()
            return typeof v === 'number' && v > 0 ? String(v) : '--'
          } catch (_e) {}
          return '--'
        }
        case 'rhr': {
          if (!hrSensor) return '--'
          try {
            const v = hrSensor.getResting()
            return typeof v === 'number' && v > 0 ? String(v) : '--'
          } catch (_e) {}
          return '--'
        }
        case 'steps': {
          if (!stepSensor) return '--'
          try {
            const v = stepSensor.getCurrent()
            if (typeof v === 'number' && v >= 0) {
              return v >= 100000 ? `${(v / 1000).toFixed(0)}k` : String(v)
            }
          } catch (_e) {}
          return '--'
        }
        case 'kcal': {
          if (!calSensor) return '--'
          try {
            const v = calSensor.getCurrent()
            return typeof v === 'number' && v >= 0 ? String(Math.round(v)) : '--'
          } catch (_e) {}
          return '--'
        }
        case 'dist': {
          if (!distSensor) return '--'
          try {
            const m = distSensor.getCurrent()
            return typeof m === 'number' && m >= 0 ? (m / 1000).toFixed(1) : '--'
          } catch (_e) {}
          return '--'
        }
        case 'spo2': {
          if (!spo2Sensor) return '--'
          try {
            const cur = spo2Sensor.getCurrent()
            const v = typeof cur === 'object' && cur !== null ? cur.value : cur
            return typeof v === 'number' && v > 0 ? `${v}%` : '--'
          } catch (_e) {}
          return '--'
        }
        case 'pai': {
          if (!paiSensor) return '--'
          try {
            const v = paiSensor.getTotal()
            return typeof v === 'number' && v >= 0 ? String(v) : '--'
          } catch (_e) {}
          return '--'
        }
        default:
          return '--'
      }
    }

    const updateSlots = () => {
      const accentKey = ACCENT_COLORS[activeAccentIdx].key
      for (let i = 0; i < slotViews.length; i++) {
        const view = slotViews[i]
        const mKey = SLOT_METRICS[activeSlotIdxs[i]].key
        view.iconW.setProperty(PROP.MORE, {
          x: view.cx - 17,
          y: 296,
          w: 34,
          h: 34,
          src: `icons/slot/${accentKey}/${mKey}.png`,
        })

        const hasSys = Boolean(view.sysWidgets[mKey])
        Object.keys(view.sysWidgets).forEach((k) => {
          view.sysWidgets[k].setProperty(PROP.VISIBLE, k === mKey)
        })
        if (hasSys) {
          for (let j = 0; j < view.spriteWidgets.length; j++) {
            view.spriteWidgets[j].setProperty(PROP.VISIBLE, false)
          }
        } else {
          renderSpriteText(view.spriteWidgets, formatMetricValue(mKey), view.cx, 342, 2)
        }

        const activeClick = view.clickWidgets[mKey]
        Object.keys(view.uniqueClickDts).forEach((dtName) => {
          const cw = view.uniqueClickDts[dtName]
          cw.setProperty(PROP.VISIBLE, cw === activeClick)
        })
      }
    }

    const updateBattery = () => {
      let pct = 0
      if (batterySensor) {
        try {
          const v = batterySensor.getCurrent()
          if (typeof v === 'number' && !Number.isNaN(v)) {
            pct = Math.max(0, Math.min(100, Math.round(v)))
          }
        } catch (_e) {}
      }
      const lvl = pct <= 5 ? 0 : Math.min(5, Math.max(1, Math.ceil(pct / 20)))
      const textStr = `${pct}%`

      let textW = 0
      for (let i = 0; i < textStr.length; i++) {
        const m = SLOT_FONT_METRICS[charToSlotKey(textStr[i])]
        if (m) textW += m.w
      }
      if (textStr.length > 1) textW += 2 * (textStr.length - 1)

      const totalW = 36 + 10 + textW
      const startX = Math.round(240 - totalW / 2)

      battIconW.setProperty(PROP.MORE, {
        x: startX,
        y: 405,
        w: 36,
        h: 18,
        src: `icons/batt/${lvl}.png`,
      })
      renderSpriteText(battSpriteWidgets, textStr, 240, 401, 2, startX + 46)
    }

    const applyAccentAndConfig = () => {
      activeAccentIdx = readEditIndex(accentGroup, ACCENT_BASE, ACCENT_COLORS.length, DEFAULT_ACCENT_IDX)
      for (let i = 0; i < slotGroups.length; i++) {
        activeSlotIdxs[i] = readEditIndex(slotGroups[i], SLOT_BASES[i], SLOT_METRICS.length, DEFAULT_SLOT_IDXS[i])
      }

      const accent = ACCENT_COLORS[activeAccentIdx]
      dateDayW.setProperty(PROP.COLOR, accent.hex)
      sepLeftW.setProperty(PROP.MORE, { x: 182, y: 110, w: 3, h: 22, src: `icons/temp/${accent.key}/sep.png` })
      sepRightW.setProperty(PROP.MORE, { x: 295, y: 110, w: 3, h: 22, src: `icons/temp/${accent.key}/sep.png` })
      arrowDownW.setProperty(PROP.MORE, { x: 96, y: 112, w: 12, h: 18, src: `icons/temp/${accent.key}/down.png` })
      arrowUpW.setProperty(PROP.MORE, { x: 318, y: 112, w: 12, h: 18, src: `icons/temp/${accent.key}/up.png` })

      updateTimeAndDate()
      updateWeatherFallback()
      updateSlots()
      updateBattery()
    }

    // 8. WIDGET_DELEGATE to refresh immediately after exiting the on-watch editor or waking up
    ui.createWidget(W.WIDGET_DELEGATE, {
      resume_call: () => {
        applyAccentAndConfig()
      },
      pause_call: () => {},
    })

    // 9. Sensor Event Subscriptions with Cleanups
    const subscribe = (inst, onName, offName, cb) => {
      if (!inst || typeof inst[onName] !== 'function') return
      try {
        inst[onName](cb)
        if (typeof inst[offName] === 'function') {
          this._cleanups.push(() => {
            try {
              inst[offName](cb)
            } catch (_e) {}
          })
        }
      } catch (_e) {}
    }

    subscribe(timeSensor, 'onPerMinute', 'offPerMinute', () => {
      updateTimeAndDate()
      updateWeatherFallback()
      updateSlots()
    })
    subscribe(batterySensor, 'onChange', 'offChange', updateBattery)
    subscribe(baroSensor, 'onChange', 'offChange', updateSlots)
    subscribe(hrSensor, 'onCurrentChange', 'offCurrentChange', updateSlots)
    subscribe(hrSensor, 'onRestingChange', 'offRestingChange', updateSlots)
    subscribe(stepSensor, 'onChange', 'offChange', updateSlots)
    subscribe(calSensor, 'onChange', 'offChange', updateSlots)
    subscribe(distSensor, 'onChange', 'offChange', updateSlots)
    subscribe(paiSensor, 'onChange', 'offChange', updateSlots)
    subscribe(spo2Sensor, 'onChange', 'offChange', updateSlots)

    // Initial render
    applyAccentAndConfig()
  },

  onDestroy() {
    if (Array.isArray(this._cleanups)) {
      for (let i = 0; i < this._cleanups.length; i++) {
        this._cleanups[i]()
      }
      this._cleanups = []
    }
  },
})
