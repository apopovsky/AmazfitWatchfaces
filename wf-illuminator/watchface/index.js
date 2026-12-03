import * as ui from '@zos/ui'
import * as sensor from '@zos/sensor'
import { GLYPH_METRICS, DATA_FIELDS } from './glyphs'

const W = ui.widget || (typeof hmUI !== 'undefined' && hmUI.widget)
const PROP = ui.prop || (typeof hmUI !== 'undefined' && hmUI.prop)
const ALIGN = ui.align || (typeof hmUI !== 'undefined' && hmUI.align)
const SL = ui.show_level || (typeof hmUI !== 'undefined' && hmUI.show_level)

const EDIT_FIELD_IDS = [101, 102, 103, 104]
const FIELD_BASES = [100100, 100200, 100300, 100400]
const DEFAULT_FIELD_IDXS = [0, 1, 2, 3] // HRV, RHR, BIO, PAI

const DATA_FONT_GRID = Array.from({ length: 10 }, (_, i) => `data/grid/${i}.png`)
const DATA_FONT_HR = Array.from({ length: 10 }, (_, i) => `data/hr/${i}.png`)
const DATA_FONT_TEMP = Array.from({ length: 10 }, (_, i) => `data/temp/${i}.png`)
const WEATHER_IMAGES = Array.from({ length: 29 }, (_, i) => `icons/weather/${i}.png`)

const WEATHER_TEXT_EN = [
  'CLOUDY', 'SHOWER', 'SNOW', 'CLEAR', 'OVERCAST',
  'L.RAIN', 'L.SNOW', 'RAIN', 'SNOW', 'H.SNOW',
  'H.RAIN', 'SAND', 'SLEET', 'FOG', 'HAZE',
  'STORM', 'BLIZZARD', 'DUST', 'RAIN', 'HAIL',
  'STORM', 'STORM', 'SAND', 'SAND', 'STORM',
  'CLOUDY', 'CLOUDY', 'RAIN', 'CLEAR',
]

const SYSTEM_FIELD_DT = {
  hrv: 'HRV',
  bio: 'BIO_CHARGE',
  pai: 'PAI_WEEKLY',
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

function readIndex(group, base, len, defaultIdx) {
  const raw = group.getProperty(PROP.CURRENT_TYPE)
  if (typeof raw !== 'number' || raw < base) return defaultIdx
  return Math.max(0, Math.min(len - 1, raw - base))
}

function safeCreateSensor(Ctor) {
  try {
    return Ctor ? new Ctor() : null
  } catch (_e) {
    return null
  }
}

function charToSpriteKey(ch) {
  if (ch === '.') return 'dot'
  if (ch === '%') return 'pct'
  if (ch === '-') return 'dash'
  return ch
}

function layoutSpriteSeq(widgets, items, centerX, y) {
  let totalW = 0
  for (let i = 0; i < items.length; i++) {
    totalW += items[i].w
    if (i < items.length - 1) totalW += items[i].gap
  }
  let curX = Math.round(centerX - totalW / 2)
  for (let i = 0; i < widgets.length; i++) {
    const widget = widgets[i]
    if (i >= items.length) {
      widget.setProperty(PROP.VISIBLE, false)
      continue
    }
    const item = items[i]
    widget.setProperty(PROP.MORE, {
      x: curX,
      y,
      w: item.w,
      h: item.h,
      src: item.src,
    })
    widget.setProperty(PROP.VISIBLE, true)
    curX += item.w + item.gap
  }
}

WatchFace({
  onInit() {
    this._cleanups = []
  },

  build() {
    const showNormal = SL.ONLY_NORMAL
    const showAod = SL.ONLY_AOD
    const showEdit = SL.ONLY_EDIT

    // 1. In-Place Watchface Editor (Mask + 4 Customizable Biometric Slots in 2x2 RED Grid)
    // IMPORTANT: Never set show_level: showEdit on WATCHFACE_EDIT_GROUP!
    ui.createWidget(W.WATCHFACE_EDIT_MASK, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: 'editor/mask.png',
      show_level: showEdit,
    })

    const gridSpecs = [
      { cx: 106, y: 134, editX: 61, editY: 133 },
      { cx: 192, y: 134, editX: 149, editY: 133 },
      { cx: 106, y: 180, editX: 61, editY: 179 },
      { cx: 192, y: 180, editX: 149, editY: 179 },
    ]

    const fieldGroups = gridSpecs.map((spec, slotIdx) => {
      const base = FIELD_BASES[slotIdx]
      return ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
        edit_id: EDIT_FIELD_IDS[slotIdx],
        x: spec.editX,
        y: spec.editY,
        w: 86,
        h: 44,
        select_image: 'editor/select.png',
        un_select_image: 'editor/unselect.png',
        default_type: base + DEFAULT_FIELD_IDXS[slotIdx],
        optional_types: DATA_FIELDS.map((f, idx) => ({
          type: base + idx,
          preview: `editor/field_${f.key}.png`,
          title_en: `Slot ${slotIdx + 1}: ${f.label}`,
          title_sc: `数据${slotIdx + 1}: ${f.labelSc || f.label}`,
          title_tc: `數據${slotIdx + 1}: ${f.labelTc || f.label}`,
        })),
        count: DATA_FIELDS.length,
        tips_BG: 'editor/tips.png',
        tips_x: -20,
        tips_y: -34,
        tips_width: 156,
        tips_margin: 4,
      })
    })

    const readFields = () =>
      fieldGroups.map((grp, slotIdx) =>
        DATA_FIELDS[readIndex(grp, FIELD_BASES[slotIdx], DATA_FIELDS.length, DEFAULT_FIELD_IDXS[slotIdx])],
      )

    let activeFields = readFields()

    // 2. Backgrounds (Normal AE-1000W Illuminator + Pure Black AOD)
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

    // 3. YELLOW Zone: Upper-Left Weather LCD (28x24 weather icon + temp + condition text)
    const weatherDt = resolveDataType('WEATHER')
    if (weatherDt !== undefined) {
      ui.createWidget(W.IMG_LEVEL, {
        x: 122,
        y: 81,
        w: 28,
        h: 24,
        image_array: WEATHER_IMAGES,
        image_length: WEATHER_IMAGES.length,
        type: weatherDt,
        show_level: showNormal,
      })
    }

    const weatherCurDt = resolveDataType('WEATHER_CURRENT')
    if (weatherCurDt !== undefined) {
      ui.createWidget(W.TEXT_IMG, {
        x: 152,
        y: 82,
        w: 74,
        h: 24,
        font_array: DATA_FONT_TEMP,
        negative_image: 'data/temp/minus.png',
        unit_en: 'data/temp/degc.png',
        unit_sc: 'data/temp/degc.png',
        unit_tc: 'data/temp/degc.png',
        invalid_image: 'data/temp/invalid.png',
        align_h: ALIGN.CENTER_H,
        h_space: 1,
        type: weatherCurDt,
        show_level: showNormal,
      })
    }

    const weatherCondWidget = ui.createWidget(W.TEXT, {
      x: 108,
      y: 106,
      w: 120,
      h: 15,
      text: 'CLEAR',
      color: 0x222820,
      text_size: 12,
      align_h: ALIGN.CENTER_H,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })

    // 4. GREEN Zone: Circular Battery Radar Dial (146x146 at 253,79 -> center 326,152)
    const battDialWidget = ui.createWidget(W.IMG, {
      x: 253,
      y: 79,
      w: 146,
      h: 146,
      src: 'batt_dial/10.png',
      show_level: showNormal,
    })

    const battPctSprites = Array.from({ length: 4 }, () =>
      ui.createWidget(W.IMG, {
        x: 326,
        y: 141,
        w: 36,
        h: 30,
        src: 'data/batt/0.png',
        show_level: showNormal,
      }),
    )

    // 5. RED Zone: 2x2 Configurable Biometric Grid (4 slots, 100% custom PNG sprites)
    const slotWidgets = gridSpecs.map((spec, idx) => {
      const boxW = 78
      const boxX = spec.cx - boxW / 2
      const initField = activeFields[idx]

      const labelWidget = ui.createWidget(W.IMG, {
        x: spec.cx - 37,
        y: spec.y + 2,
        w: 74,
        h: 16,
        src: `labels/${initField.key}.png`,
        show_level: showNormal,
      })

      const valSprites = Array.from({ length: 5 }, () =>
        ui.createWidget(W.IMG, {
          x: spec.cx,
          y: spec.y + 17,
          w: 32,
          h: 28,
          src: 'data/grid/0.png',
          show_level: showNormal,
        }),
      )
      valSprites.forEach((w) => w.setProperty(PROP.VISIBLE, false))

      const imgWidgets = {}
      Object.keys(SYSTEM_FIELD_DT).forEach((fieldKey) => {
        const dt = resolveDataType(SYSTEM_FIELD_DT[fieldKey])
        if (dt !== undefined) {
          const w = ui.createWidget(W.TEXT_IMG, {
            x: boxX,
            y: spec.y + 17,
            w: boxW,
            h: 26,
            font_array: DATA_FONT_GRID,
            invalid_image: 'data/grid/invalid.png',
            align_h: ALIGN.CENTER_H,
            h_space: 1,
            type: dt,
            show_level: showNormal,
          })
          w.setProperty(PROP.VISIBLE, false)
          imgWidgets[fieldKey] = w
        } else {
          imgWidgets[fieldKey] = null
        }
      })

      return { cx: spec.cx, y: spec.y, labelWidget, valSprites, imgWidgets }
    })

    // 6. LOWER HERO: Mode Indicator (24H/AM/PM) + 7-Segment Clock + Live Heart Rate
    const modeWidget = ui.createWidget(W.IMG, {
      x: 52,
      y: 260,
      w: 34,
      h: 20,
      src: 'mode/24h.png',
      show_level: showNormal,
    })

    const normalClockDigits = Array.from({ length: 5 }, () =>
      ui.createWidget(W.IMG, {
        x: 0,
        y: 250,
        w: 68,
        h: 82,
        src: 'clock/0.png',
        show_level: showNormal,
      }),
    )

    const hrDt = resolveDataType('HEART')
    if (hrDt !== undefined) {
      ui.createWidget(W.TEXT_IMG, {
        x: 348,
        y: 288,
        w: 72,
        h: 36,
        font_array: DATA_FONT_HR,
        invalid_image: 'data/hr/invalid.png',
        align_h: ALIGN.CENTER_H,
        h_space: 1,
        type: hrDt,
        show_level: showNormal,
      })
    }

    // 7. Bottom Date Strip (Normal: SAB | 28 NOV using bold font) + AOD Clock & Date
    const normWdWidget = ui.createWidget(W.IMG, {
      x: 130,
      y: 358,
      w: 84,
      h: 36,
      src: 'date_norm/wd_6.png',
      show_level: showNormal,
    })

    const normDateRightSprites = Array.from({ length: 3 }, () =>
      ui.createWidget(W.IMG, {
        x: 240,
        y: 358,
        w: 84,
        h: 36,
        src: 'date_norm/d_0.png',
        show_level: showNormal,
      }),
    )

    const aodClockDigits = Array.from({ length: 5 }, () =>
      ui.createWidget(W.IMG, {
        x: 0,
        y: 146,
        w: 96,
        h: 124,
        src: 'clock_aod/0.png',
        show_level: showAod,
      }),
    )

    const aodDateSprites = Array.from({ length: 4 }, () =>
      ui.createWidget(W.IMG, {
        x: 0,
        y: 300,
        w: 120,
        h: 52,
        src: 'date_aod/wd_6.png',
        show_level: showAod,
      }),
    )

    // 8. Touch Shortcuts (Weather & Heart Rate)
    if (weatherCurDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: 88,
        y: 80,
        w: 156,
        h: 42,
        src: '',
        type: weatherCurDt,
        show_level: showNormal,
      })
    }
    if (hrDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: 348,
        y: 250,
        w: 76,
        h: 82,
        src: '',
        type: hrDt,
        show_level: showNormal,
      })
    }

    // 9. Sensors & Dynamic Updates
    const timeSensor = new sensor.Time()
    const batterySensor = new sensor.Battery()
    const heartSensor = new sensor.HeartRate()
    const stepSensor = new sensor.Step()
    const calorieSensor = new sensor.Calorie()
    const distanceSensor = safeCreateSensor(sensor.Distance)
    const paiSensor = safeCreateSensor(sensor.Pai)
    const spo2Sensor = safeCreateSensor(sensor.BloodOxygen)
    const baroSensor = safeCreateSensor(sensor.Barometer)
    const weatherSensor = safeCreateSensor(sensor.Weather)

    const formatSlotValue = (fieldKey) => {
      switch (fieldKey) {
        case 'rhr': {
          try {
            const rhr = heartSensor.getResting()
            return rhr && rhr > 0 ? String(rhr) : '--'
          } catch (_e) {
            return '--'
          }
        }
        case 'steps': {
          try {
            const v = stepSensor.getCurrent()
            return typeof v === 'number' && v >= 0 ? String(v) : '--'
          } catch (_e) {
            return '--'
          }
        }
        case 'cal': {
          try {
            const v = calorieSensor.getCurrent()
            return typeof v === 'number' && v >= 0 ? String(v) : '--'
          } catch (_e) {
            return '--'
          }
        }
        case 'dist': {
          if (!distanceSensor) return '--'
          try {
            const meters = distanceSensor.getCurrent()
            if (typeof meters !== 'number' || meters < 0) return '--'
            const km = meters / 1000
            return km >= 100 ? String(Math.round(km)) : km.toFixed(1)
          } catch (_e) {
            return '--'
          }
        }
        case 'spo2': {
          if (!spo2Sensor) return '--'
          try {
            const res = spo2Sensor.getCurrent()
            if (res && typeof res.value === 'number' && res.value > 0) return `${res.value}%`
            if (typeof spo2Sensor.getLastDay === 'function') {
              const arr = spo2Sensor.getLastDay()
              if (Array.isArray(arr)) {
                for (let i = arr.length - 1; i >= 0; i--) {
                  if (typeof arr[i] === 'number' && arr[i] > 0) return `${arr[i]}%`
                }
              }
            }
          } catch (_e) {}
          return '--'
        }
        case 'alti': {
          if (!baroSensor) return '--'
          try {
            const alt = baroSensor.getAltitude()
            if (typeof alt === 'number' && !Number.isNaN(alt) && alt > -1000 && alt < 10000) {
              return String(Math.round(alt))
            }
          } catch (_e) {}
          return '--'
        }
        case 'batt': {
          try {
            const pct = Math.max(0, Math.min(100, batterySensor.getCurrent() || 0))
            return `${pct}%`
          } catch (_e) {
            return '--'
          }
        }
        case 'pai': {
          if (!paiSensor) return '--'
          try {
            const total = paiSensor.getTotal()
            return typeof total === 'number' && total >= 0 ? String(total) : '--'
          } catch (_e) {}
          return '--'
        }
        default:
          return '--'
      }
    }

    const updateDataSlots = () => {
      slotWidgets.forEach((slot, idx) => {
        const field = activeFields[idx]
        slot.labelWidget.setProperty(PROP.SRC, `labels/${field.key}.png`)

        const activeSysWidget = slot.imgWidgets[field.key] || null
        Object.keys(slot.imgWidgets).forEach((k) => {
          const w = slot.imgWidgets[k]
          if (w && k !== field.key) w.setProperty(PROP.VISIBLE, false)
        })

        if (activeSysWidget) {
          slot.valSprites.forEach((w) => w.setProperty(PROP.VISIBLE, false))
          activeSysWidget.setProperty(PROP.VISIBLE, true)
        } else {
          const valStr = formatSlotValue(field.key)
          const useSmall = valStr.length >= 4
          const folder = useSmall ? 'data/grid_sm' : 'data/grid'
          const metricSet = useSmall ? GLYPH_METRICS.grid_sm : GLYPH_METRICS.grid
          const yPos = useSmall ? slot.y + 19 : slot.y + 17
          const items = []
          for (let i = 0; i < valStr.length && i < 5; i++) {
            const key = charToSpriteKey(valStr[i])
            const m = metricSet[key]
            if (m) items.push({ src: `${folder}/${key}.png`, w: m.w, h: m.h, gap: 1 })
          }
          layoutSpriteSeq(slot.valSprites, items, slot.cx, yPos)
        }
      })
    }

    const layoutGlyphRow = (widgets, chars, folder, metricSet, centerX, y, gapDigit, gapColon) => {
      let totalW = 0
      const widths = []
      for (let i = 0; i < 5; i++) {
        const ch = chars[i]
        const w = ch === null ? 0 : (metricSet[ch]?.w || 0)
        widths.push(w)
        if (ch !== null) {
          totalW += w
          if (i < 4) totalW += i === 1 || i === 2 ? gapColon : gapDigit
        }
      }
      let curX = Math.round(centerX - totalW / 2)
      for (let i = 0; i < 5; i++) {
        const ch = chars[i]
        const widget = widgets[i]
        if (ch === null) {
          widget.setProperty(PROP.VISIBLE, false)
          continue
        }
        const m = metricSet[ch]
        const fname = ch === ':' ? 'colon.png' : `${ch}.png`
        widget.setProperty(PROP.MORE, {
          x: curX,
          y,
          w: m.w,
          h: m.h,
          src: `${folder}/${fname}`,
        })
        widget.setProperty(PROP.VISIBLE, true)
        curX += widths[i] + (i === 1 || i === 2 ? gapColon : gapDigit)
      }
    }

    const updateWeatherMeta = () => {
      try {
        const hour = timeSensor.getHours()
        const curMin = hour * 60 + timeSensor.getMinutes()
        let isNight = hour < 6 || hour >= 19
        let condText = 'CLEAR'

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
            if (typeof idx === 'number' && idx >= 0 && idx < WEATHER_TEXT_EN.length) {
              condText = WEATHER_TEXT_EN[idx]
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
      const hrs24 = timeSensor.getHours()
      const min = timeSensor.getMinutes()

      const modeSrc = hourFmt === 0 ? (hrs24 >= 12 ? 'mode/pm.png' : 'mode/am.png') : 'mode/24h.png'
      modeWidget.setProperty(PROP.SRC, modeSrc)

      const hourStr = hourFmt === 0 ? String(rawHour) : String(rawHour).padStart(2, '0')
      const minStr = String(min).padStart(2, '0')
      const chars = [
        hourStr.length === 2 ? hourStr[0] : null,
        hourStr.length === 2 ? hourStr[1] : hourStr[0],
        ':',
        minStr[0],
        minStr[1],
      ]

      layoutGlyphRow(normalClockDigits, chars, 'clock', GLYPH_METRICS.normal, 218, 250, 8, 8)
      layoutGlyphRow(aodClockDigits, chars, 'clock_aod', GLYPH_METRICS.aod, 240, 192, 8, 8)
      updateWeatherMeta()
    }

    const updateDate = () => {
      const wd = Math.max(1, Math.min(7, timeSensor.getDay() || 1))
      const dd = String(timeSensor.getDate() || 1).padStart(2, '0')
      const mm = Math.max(1, Math.min(12, timeSensor.getMonth() || 1))

      const nm = GLYPH_METRICS.date_norm
      const nw = nm.wd[String(wd)]
      normWdWidget.setProperty(PROP.MORE, {
        x: Math.round(166 - nw.w / 2),
        y: 358,
        w: nw.w,
        h: nw.h,
        src: `date_norm/wd_${wd}.png`,
      })

      const nd0 = nm.d[dd[0]]
      const nd1 = nm.d[dd[1]]
      const nmo = nm.m[String(mm)]
      layoutSpriteSeq(normDateRightSprites, [
        { src: `date_norm/d_${dd[0]}.png`, w: nd0.w, h: nd0.h, gap: 1 },
        { src: `date_norm/d_${dd[1]}.png`, w: nd1.w, h: nd1.h, gap: 7 },
        { src: `date_norm/m_${mm}.png`, w: nmo.w, h: nmo.h, gap: 0 },
      ], 292, 358)

      const am = GLYPH_METRICS.date_aod
      const aw = am.wd[String(wd)]
      const ad0 = am.d[dd[0]]
      const ad1 = am.d[dd[1]]
      const amo = am.m[String(mm)]
      layoutSpriteSeq(aodDateSprites, [
        { src: `date_aod/wd_${wd}.png`, w: aw.w, h: aw.h, gap: 10 },
        { src: `date_aod/d_${dd[0]}.png`, w: ad0.w, h: ad0.h, gap: 2 },
        { src: `date_aod/d_${dd[1]}.png`, w: ad1.w, h: ad1.h, gap: 10 },
        { src: `date_aod/m_${mm}.png`, w: amo.w, h: amo.h, gap: 0 },
      ], 240, 294)
    }

    const updateBattery = () => {
      const pct = Math.max(0, Math.min(100, batterySensor.getCurrent() || 0))
      const segs = Math.max(0, Math.min(12, Math.round((pct / 100) * 12)))
      battDialWidget.setProperty(PROP.SRC, `batt_dial/${segs}.png`)

      const pctStr = `${pct}%`
      const bm = GLYPH_METRICS.batt
      const items = []
      for (let i = 0; i < pctStr.length; i++) {
        const key = charToSpriteKey(pctStr[i])
        const m = bm[key]
        if (m) items.push({ src: `data/batt/${key}.png`, w: m.w, h: m.h, gap: 1 })
      }
      layoutSpriteSeq(battPctSprites, items, 326, 141)
    }

    const onBatteryChange = () => {
      updateBattery()
      updateDataSlots()
    }

    const refreshAll = () => {
      activeFields = readFields()
      updateTime()
      updateDate()
      updateBattery()
      updateDataSlots()
    }

    refreshAll()

    timeSensor.onPerMinute(updateTime)
    timeSensor.onPerDay(updateDate)
    batterySensor.onChange(onBatteryChange)
    heartSensor.onRestingChange(updateDataSlots)
    stepSensor.onChange(updateDataSlots)
    calorieSensor.onChange(updateDataSlots)
    if (distanceSensor && typeof distanceSensor.onChange === 'function') {
      distanceSensor.onChange(updateDataSlots)
    }
    if (paiSensor && typeof paiSensor.onChange === 'function') {
      paiSensor.onChange(updateDataSlots)
    }
    if (spo2Sensor && typeof spo2Sensor.onChange === 'function') {
      spo2Sensor.onChange(updateDataSlots)
    }
    if (baroSensor && typeof baroSensor.onChange === 'function') {
      baroSensor.onChange(updateDataSlots)
    }

    ui.createWidget(W.WIDGET_DELEGATE, {
      resume_call: refreshAll,
    })

    this._cleanups.push(() => {
      try {
        timeSensor.offPerMinute(updateTime)
        timeSensor.offPerDay(updateDate)
        batterySensor.offChange(onBatteryChange)
        heartSensor.offRestingChange(updateDataSlots)
        stepSensor.offChange(updateDataSlots)
        calorieSensor.offChange(updateDataSlots)
        if (distanceSensor && typeof distanceSensor.offChange === 'function') {
          distanceSensor.offChange(updateDataSlots)
        }
        if (paiSensor && typeof paiSensor.offChange === 'function') {
          paiSensor.offChange(updateDataSlots)
        }
        if (spo2Sensor && typeof spo2Sensor.offChange === 'function') {
          spo2Sensor.offChange(updateDataSlots)
        }
        if (baroSensor && typeof baroSensor.offChange === 'function') {
          baroSensor.offChange(updateDataSlots)
        }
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
