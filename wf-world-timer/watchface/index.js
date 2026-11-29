import * as ui from '@zos/ui'
import * as sensor from '@zos/sensor'
import { GLYPH_METRICS, DATA_FIELDS, BAR_FIELDS } from './glyphs'

const W = ui.widget || (typeof hmUI !== 'undefined' && hmUI.widget)
const PROP = ui.prop || (typeof hmUI !== 'undefined' && hmUI.prop)
const ALIGN = ui.align || (typeof hmUI !== 'undefined' && hmUI.align)
const SL = ui.show_level || (typeof hmUI !== 'undefined' && hmUI.show_level)

const EDIT_FIELD_IDS = [101, 102, 103, 104]
const EDIT_BAR_ID = 105
const FIELD_BASES = [100100, 100200, 100300, 100400]
const BAR_BASE = 100500
const DEFAULT_FIELD_IDXS = [0, 1, 2, 3] // HRV, RHR, BIO, PAI
const DEFAULT_BAR_IDX = 0 // STEPS

const DATA_FONT_LCD = Array.from({ length: 10 }, (_, i) => `data/lcd/${i}.png`)
const DATA_FONT_TEMP = Array.from({ length: 10 }, (_, i) => `data/temp/${i}.png`)
const WEATHER_IMAGES = Array.from({ length: 29 }, (_, i) => `icons/weather/${i}.png`)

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

    // 1. In-Place Watchface Editor (Mask + 4 Biometric Data Slots + 1 Progress Bar Metric)
    // IMPORTANT: Never set show_level: showEdit on WATCHFACE_EDIT_GROUP!
    ui.createWidget(W.WATCHFACE_EDIT_MASK, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: 'editor/mask.png',
      show_level: showEdit,
    })

    const slotCenters = [104, 194, 286, 376]
    const fieldGroups = slotCenters.map((cx, slotIdx) => {
      const base = FIELD_BASES[slotIdx]
      return ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
        edit_id: EDIT_FIELD_IDS[slotIdx],
        x: cx - 44,
        y: 316,
        w: 88,
        h: 62,
        select_image: 'editor/select.png',
        un_select_image: 'editor/unselect.png',
        default_type: base + DEFAULT_FIELD_IDXS[slotIdx],
        optional_types: DATA_FIELDS.map((f, idx) => ({
          type: base + idx,
          preview: `editor/field_${f.key}.png`,
          title_en: `Dato ${slotIdx + 1}: ${f.label}`,
          title_sc: `Dato ${slotIdx + 1}: ${f.label}`,
          title_tc: `Dato ${slotIdx + 1}: ${f.label}`,
        })),
        count: DATA_FIELDS.length,
        tips_BG: 'editor/tips.png',
        tips_x: -34,
        tips_y: -36,
        tips_width: 156,
        tips_margin: 4,
      })
    })

    const barGroup = ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
      edit_id: EDIT_BAR_ID,
      x: 56,
      y: 134,
      w: 218,
      h: 29,
      select_image: 'editor/select_bar.png',
      un_select_image: 'editor/unselect_bar.png',
      default_type: BAR_BASE + DEFAULT_BAR_IDX,
      optional_types: BAR_FIELDS.map((b, idx) => ({
        type: BAR_BASE + idx,
        preview: `editor/bar_${b.key}.png`,
        title_en: `Barra: ${b.label}`,
        title_sc: `Barra: ${b.label}`,
        title_tc: `Barra: ${b.label}`,
      })),
      count: BAR_FIELDS.length,
      tips_BG: 'editor/tips.png',
      tips_x: 31,
      tips_y: -34,
      tips_width: 156,
      tips_margin: 4,
    })

    const readConfig = () => ({
      fields: fieldGroups.map((grp, slotIdx) =>
        DATA_FIELDS[readIndex(grp, FIELD_BASES[slotIdx], DATA_FIELDS.length, DEFAULT_FIELD_IDXS[slotIdx])],
      ),
      bar: BAR_FIELDS[readIndex(barGroup, BAR_BASE, BAR_FIELDS.length, DEFAULT_BAR_IDX)],
    })

    let cfg = readConfig()

    // 2. Backgrounds (Normal Retro World Timer + Pure Black AOD)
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

    // 3. Upper-Left Weather LCD Capsule (50x42 dark icon + tightly cropped °C temp)
    const weatherDt = resolveDataType('WEATHER')
    if (weatherDt !== undefined) {
      ui.createWidget(W.IMG_LEVEL, {
        x: 96,
        y: 77,
        w: 50,
        h: 42,
        image_array: WEATHER_IMAGES,
        image_length: WEATHER_IMAGES.length,
        type: weatherDt,
        show_level: showNormal,
      })
    }

    const weatherCurDt = resolveDataType('WEATHER_CURRENT')
    if (weatherCurDt !== undefined) {
      ui.createWidget(W.TEXT_IMG, {
        x: 150,
        y: 80,
        w: 110,
        h: 38,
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

    // 4. Configurable 7-Segment Horizontal Progress Bar (Default: STEPS) + Circular Battery Ring (Upper-Right)
    const barLabelWidget = ui.createWidget(W.IMG, {
      x: 60,
      y: 140,
      w: 68,
      h: 18,
      src: `bar_labels/${cfg.bar.key}.png`,
      show_level: showNormal,
    })

    const progBarWidget = ui.createWidget(W.IMG, {
      x: 132,
      y: 140,
      w: 138,
      h: 17,
      src: 'batt_bar/0.png',
      show_level: showNormal,
    })

    const battRingWidget = ui.createWidget(W.IMG, {
      x: 281,
      y: 53,
      w: 118,
      h: 118,
      src: 'batt_ring/10.png',
      show_level: showNormal,
    })

    const battPctSprites = Array.from({ length: 4 }, () =>
      ui.createWidget(W.IMG, {
        x: 340,
        y: 100,
        w: 40,
        h: 36,
        src: 'data/batt/0.png',
        show_level: showNormal,
      }),
    )

    // 5. Spanish Date Sprites (Normal inside Main LCD header + Centered Bold White AOD)
    const normDateSprites = Array.from({ length: 4 }, () =>
      ui.createWidget(W.IMG, {
        x: 0,
        y: 183,
        w: 80,
        h: 32,
        src: 'date_norm/wd_6.png',
        show_level: showNormal,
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

    // 6. Optically Centered Casio 7-Segment Digital Clock (Normal Dark Ink + AOD White)
    const normalClockDigits = Array.from({ length: 5 }, () =>
      ui.createWidget(W.IMG, {
        x: 0,
        y: 220,
        w: 72,
        h: 80,
        src: 'clock/0.png',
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

    // 7. 4 Configurable Biometric Data Field Slots (100% crisp custom PNG sprites, zero W.TEXT)
    const slotWidgets = slotCenters.map((cx, idx) => {
      const boxW = 82
      const boxX = cx - boxW / 2
      const initField = cfg.fields[idx]

      const labelWidget = ui.createWidget(W.IMG, {
        x: cx - 38,
        y: 322,
        w: 76,
        h: 20,
        src: `labels/${initField.key}.png`,
        show_level: showNormal,
      })

      const valSprites = Array.from({ length: 5 }, () =>
        ui.createWidget(W.IMG, {
          x: cx,
          y: 342,
          w: 36,
          h: 38,
          src: 'data/lcd/0.png',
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
            y: 342,
            w: boxW,
            h: 32,
            font_array: DATA_FONT_LCD,
            invalid_image: 'data/lcd/invalid.png',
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

      return { cx, labelWidget, valSprites, imgWidgets }
    })

    // 8. Compact Bottom Heart Rate Pill (Heart + BPM baked in bg.png; up to 3 tight digits centered at x=229)
    const hrDt = resolveDataType('HEART')
    if (hrDt !== undefined) {
      ui.createWidget(W.TEXT_IMG, {
        x: 202,
        y: 395,
        w: 54,
        h: 32,
        font_array: DATA_FONT_LCD,
        invalid_image: 'data/lcd/invalid.png',
        align_h: ALIGN.CENTER_H,
        h_space: 1,
        type: hrDt,
        show_level: showNormal,
      })
    }

    // 9. Touch Shortcuts (Weather & Heart Rate)
    if (weatherCurDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: 84,
        y: 70,
        w: 186,
        h: 56,
        src: '',
        type: weatherCurDt,
        show_level: showNormal,
      })
    }
    if (hrDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: 160,
        y: 389,
        w: 160,
        h: 44,
        src: '',
        type: hrDt,
        show_level: showNormal,
      })
    }

    // 10. Sensors & Dynamic Updates
    const timeSensor = new sensor.Time()
    const batterySensor = new sensor.Battery()
    const heartSensor = new sensor.HeartRate()
    const stepSensor = new sensor.Step()
    const calorieSensor = new sensor.Calorie()
    const distanceSensor = safeCreateSensor(sensor.Distance)
    const paiSensor = safeCreateSensor(sensor.Pai)
    const spo2Sensor = safeCreateSensor(sensor.BloodOxygen)
    const baroSensor = safeCreateSensor(sensor.Barometer)

    const readSpo2Value = () => {
      if (!spo2Sensor) return 0
      try {
        const res = spo2Sensor.getCurrent()
        if (res && typeof res.value === 'number' && res.value > 0) {
          return res.value
        }
        if (typeof spo2Sensor.getLastDay === 'function') {
          const arr = spo2Sensor.getLastDay()
          if (Array.isArray(arr)) {
            for (let i = arr.length - 1; i >= 0; i--) {
              if (typeof arr[i] === 'number' && arr[i] > 0) {
                return arr[i]
              }
            }
          }
        }
      } catch (_e) {}
      return 0
    }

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
          const val = readSpo2Value()
          return val > 0 ? `${val}%` : '--'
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

    const updateProgressBar = () => {
      barLabelWidget.setProperty(PROP.SRC, `bar_labels/${cfg.bar.key}.png`)
      let ratio = 0
      try {
        switch (cfg.bar.key) {
          case 'steps': {
            const cur = stepSensor.getCurrent() || 0
            const tgt = (typeof stepSensor.getTarget === 'function' ? stepSensor.getTarget() : 0) || 8000
            ratio = cur / Math.max(1, tgt)
            break
          }
          case 'cal': {
            const cur = calorieSensor.getCurrent() || 0
            const tgt = (typeof calorieSensor.getTarget === 'function' ? calorieSensor.getTarget() : 0) || 500
            ratio = cur / Math.max(1, tgt)
            break
          }
          case 'pai': {
            const total = paiSensor ? (paiSensor.getTotal() || 0) : 0
            ratio = total / 100
            break
          }
          case 'dist': {
            const meters = distanceSensor ? (distanceSensor.getCurrent() || 0) : 0
            ratio = meters / 5000
            break
          }
          case 'spo2': {
            ratio = readSpo2Value() / 100
            break
          }
          case 'batt': {
            ratio = (batterySensor.getCurrent() || 0) / 100
            break
          }
          default:
            ratio = 0
        }
      } catch (_e) {
        ratio = 0
      }
      const clamped = Math.max(0, Math.min(1, ratio))
      const segs = Math.max(0, Math.min(7, Math.round(clamped * 7)))
      progBarWidget.setProperty(PROP.SRC, `batt_bar/${segs}.png`)
    }

    const updateDataSlots = () => {
      slotWidgets.forEach((slot, idx) => {
        const field = cfg.fields[idx]
        slot.labelWidget.setProperty(PROP.SRC, `labels/${field.key}.png`)

        const activeSysWidget = slot.imgWidgets[field.key] || null
        Object.keys(slot.imgWidgets).forEach((k) => {
          const w = slot.imgWidgets[k]
          if (w && k !== field.key) {
            w.setProperty(PROP.VISIBLE, false)
          }
        })

        if (activeSysWidget) {
          slot.valSprites.forEach((w) => w.setProperty(PROP.VISIBLE, false))
          activeSysWidget.setProperty(PROP.VISIBLE, true)
        } else {
          const valStr = formatSlotValue(field.key)
          const useSmall = valStr.length >= 4
          const folder = useSmall ? 'data/lcd_sm' : 'data/lcd'
          const metricSet = useSmall ? GLYPH_METRICS.lcd_sm : GLYPH_METRICS.lcd
          const yPos = useSmall ? 346 : 342
          const items = []
          for (let i = 0; i < valStr.length && i < 5; i++) {
            const key = charToSpriteKey(valStr[i])
            const m = metricSet[key]
            if (m) {
              items.push({ src: `${folder}/${key}.png`, w: m.w, h: m.h, gap: 1 })
            }
          }
          layoutSpriteSeq(slot.valSprites, items, slot.cx, yPos)
        }
      })
    }

    const layoutGlyphRow = (widgets, chars, folder, metricSet, y, gapDigit, gapColon) => {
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

      layoutGlyphRow(normalClockDigits, chars, 'clock', GLYPH_METRICS.normal, 220, 10, 10)
      layoutGlyphRow(aodClockDigits, chars, 'clock_aod', GLYPH_METRICS.aod, 146, 12, 12)
    }

    const updateDate = () => {
      const wd = Math.max(1, Math.min(7, timeSensor.getDay() || 1))
      const dd = String(timeSensor.getDate() || 1).padStart(2, '0')
      const mm = Math.max(1, Math.min(12, timeSensor.getMonth() || 1))

      const nm = GLYPH_METRICS.date_norm
      const nw = nm.wd[String(wd)]
      const nd0 = nm.d[dd[0]]
      const nd1 = nm.d[dd[1]]
      const nmo = nm.m[String(mm)]
      layoutSpriteSeq(normDateSprites, [
        { src: `date_norm/wd_${wd}.png`, w: nw.w, h: nw.h, gap: 8 },
        { src: `date_norm/d_${dd[0]}.png`, w: nd0.w, h: nd0.h, gap: 1 },
        { src: `date_norm/d_${dd[1]}.png`, w: nd1.w, h: nd1.h, gap: 8 },
        { src: `date_norm/m_${mm}.png`, w: nmo.w, h: nmo.h, gap: 0 },
      ], 240, 183)

      const am = GLYPH_METRICS.date_aod
      const aw = am.wd[String(wd)]
      const ad0 = am.d[dd[0]]
      const ad1 = am.d[dd[1]]
      const amo = am.m[String(mm)]
      layoutSpriteSeq(aodDateSprites, [
        { src: `date_aod/wd_${wd}.png`, w: aw.w, h: aw.h, gap: 14 },
        { src: `date_aod/d_${dd[0]}.png`, w: ad0.w, h: ad0.h, gap: 2 },
        { src: `date_aod/d_${dd[1]}.png`, w: ad1.w, h: ad1.h, gap: 14 },
        { src: `date_aod/m_${mm}.png`, w: amo.w, h: amo.h, gap: 0 },
      ], 240, 300)
    }

    const updateBattery = () => {
      const pct = Math.max(0, Math.min(100, batterySensor.getCurrent() || 0))
      const ringSegs = Math.max(0, Math.min(12, Math.round((pct / 100) * 12)))
      battRingWidget.setProperty(PROP.SRC, `batt_ring/${ringSegs}.png`)

      const pctStr = `${pct}%`
      const bm = GLYPH_METRICS.batt
      const items = []
      for (let i = 0; i < pctStr.length; i++) {
        const key = charToSpriteKey(pctStr[i])
        const m = bm[key]
        if (m) items.push({ src: `data/batt/${key}.png`, w: m.w, h: m.h, gap: 1 })
      }
      layoutSpriteSeq(battPctSprites, items, 340, 100)
    }

    const onMetricsUpdate = () => {
      updateProgressBar()
      updateDataSlots()
    }

    const onBatteryChange = () => {
      updateBattery()
      updateProgressBar()
      updateDataSlots()
    }

    const refreshAll = () => {
      cfg = readConfig()
      updateTime()
      updateDate()
      updateBattery()
      updateProgressBar()
      updateDataSlots()
    }

    refreshAll()

    timeSensor.onPerMinute(updateTime)
    timeSensor.onPerDay(updateDate)
    batterySensor.onChange(onBatteryChange)
    heartSensor.onRestingChange(updateDataSlots)
    stepSensor.onChange(onMetricsUpdate)
    calorieSensor.onChange(onMetricsUpdate)
    if (distanceSensor && typeof distanceSensor.onChange === 'function') {
      distanceSensor.onChange(onMetricsUpdate)
    }
    if (paiSensor && typeof paiSensor.onChange === 'function') {
      paiSensor.onChange(onMetricsUpdate)
    }
    if (spo2Sensor && typeof spo2Sensor.onChange === 'function') {
      spo2Sensor.onChange(onMetricsUpdate)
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
        stepSensor.offChange(onMetricsUpdate)
        calorieSensor.offChange(onMetricsUpdate)
        if (distanceSensor && typeof distanceSensor.offChange === 'function') {
          distanceSensor.offChange(onMetricsUpdate)
        }
        if (paiSensor && typeof paiSensor.offChange === 'function') {
          paiSensor.offChange(onMetricsUpdate)
        }
        if (spo2Sensor && typeof spo2Sensor.offChange === 'function') {
          spo2Sensor.offChange(onMetricsUpdate)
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
