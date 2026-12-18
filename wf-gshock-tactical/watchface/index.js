import * as ui from '@zos/ui'
import * as sensor from '@zos/sensor'
import { GLYPH_METRICS, ACCENT_COLORS, DATA_FIELDS, LAYOUT } from './glyphs'

const W = ui.widget || (typeof hmUI !== 'undefined' && hmUI.widget)
const PROP = ui.prop || (typeof hmUI !== 'undefined' && hmUI.prop)
const ALIGN = ui.align || (typeof hmUI !== 'undefined' && hmUI.align)
const SL = ui.show_level || (typeof hmUI !== 'undefined' && hmUI.show_level)
const SYS_STATUS = ui.system_status || (typeof hmUI !== 'undefined' && hmUI.system_status) || {}

const EDIT_ACCENT_ID = 100
const EDIT_SLOT_IDS = [101, 102, 103]
const ACCENT_BASE = 100000
const SLOT_BASES = [100100, 100200, 100300]
const DEFAULT_ACCENT_IDX = 0 // Tactical Original
const DEFAULT_SLOT_IDXS = [0, 1, 2] // HRV, RHR, ENERGY

const DATA_FONT_SLOT = Array.from({ length: 10 }, (_, i) => `data/slot/${i}.png`)
const DATA_FONT_TEMP = Array.from({ length: 10 }, (_, i) => `data/temp/${i}.png`)
const CLOCK_SEC_ARRAY = Array.from({ length: 10 }, (_, i) => `clock_sec/${i}.png`)
const WEATHER_IMAGES = Array.from({ length: 29 }, (_, i) => `icons/weather/${i}.png`)

const SYSTEM_FIELD_DT = {
  hrv: 'HRV',
  bio: 'BIO_CHARGE',
  pai: 'PAI_WEEKLY',
}

const SLOT_CLICK_DT = {
  hrv: 'HRV',
  rhr: 'HEART',
  bio: 'BIO_CHARGE',
  pai: 'PAI_WEEKLY',
  steps: 'STEP',
  cal: 'CAL',
  dist: 'DISTANCE',
  spo2: 'SPO2',
  alti: 'ALTIMETER',
  batt: 'BATTERY',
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

const WEATHER_TEXT = {
  en: [
    'CLOUDY', 'SHOWER', 'SNOW', 'CLEAR', 'OVERCAST',
    'L.RAIN', 'L.SNOW', 'RAIN', 'SNOW', 'H.SNOW',
    'H.RAIN', 'SAND', 'SLEET', 'FOG', 'HAZE',
    'STORM', 'BLIZZARD', 'DUST', 'RAIN', 'HAIL',
    'STORM', 'STORM', 'SAND', 'SAND', 'STORM',
    'CLOUDY', 'CLOUDY', 'RAIN', 'CLEAR',
  ],
  es: [
    'NUBLADO', 'CHUBASCO', 'NIEVE', 'DESPEJ.', 'CUBIERTO',
    'LLOVIZNA', 'NEVADA', 'LLUVIA', 'NIEVE', 'N.FUERTE',
    'L.FUERTE', 'ARENA', 'AGUANIEVE', 'NIEBLA', 'BRUMA',
    'TORMENTA', 'VENTISCA', 'POLVO', 'LLUVIA', 'GRANIZO',
    'TORMENTA', 'TORMENTA', 'ARENA', 'ARENA', 'TORMENTA',
    'NUBLADO', 'NUBLADO', 'LLUVIA', 'DESPEJ.',
  ],
  sc: [
    '多云', '阵雨', '阵雪', '晴', '阴',
    '小雨', '小雪', '中雨', '中雪', '大雪',
    '大雨', '扬沙', '雨夹雪', '雾', '霾',
    '雷阵雨', '暴雪', '浮尘', '暴雨', '冰雹',
    '强雷雨', '雷雨', '沙尘', '沙尘暴', '雷暴',
    '多云', '多云', '小雨', '晴',
  ],
  tc: [
    '多雲', '陣雨', '陣雪', '晴', '陰',
    '小雨', '小雪', '中雨', '中雪', '大雪',
    '大雨', '揚沙', '雨夾雪', '霧', '霾',
    '雷陣雨', '暴雪', '浮塵', '暴雨', '冰雹',
    '強雷雨', '雷雨', '沙塵', '沙塵暴', '雷暴',
    '多雲', '多雲', '小雨', '晴',
  ],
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

function charToKey(ch) {
  if (ch === '-') return 'dash'
  if (ch === '.') return 'dot'
  if (ch === '%') return 'pct'
  if (ch === 'k' || ch === 'K') return 'k'
  return ch
}

function renderSpriteText(widgets, textStr, fontDir, metricsMap, centerX, y, gap = 1) {
  const items = []
  for (let i = 0; i < textStr.length; i++) {
    const k = charToKey(textStr[i])
    const m = metricsMap[k]
    if (m) {
      items.push({ src: `${fontDir}/${k}.png`, w: m.w, h: m.h })
    }
  }
  let totalW = 0
  for (let i = 0; i < items.length; i++) {
    totalW += items[i].w
    if (i < items.length - 1) totalW += gap
  }
  let curX = Math.round(centerX - totalW / 2)
  for (let i = 0; i < widgets.length; i++) {
    const w = widgets[i]
    if (i >= items.length) {
      w.setProperty(PROP.VISIBLE, false)
      continue
    }
    const it = items[i]
    w.setProperty(PROP.MORE, {
      x: curX,
      y,
      w: it.w,
      h: it.h,
      src: it.src,
    })
    w.setProperty(PROP.VISIBLE, true)
    curX += it.w + gap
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

    // 1. On-Watch Edit Mode (Mask + Multi-Tone Theme + 3 Biometric Slots)
    // IMPORTANT: Never set show_level: showEdit on WATCHFACE_EDIT_GROUP!
    ui.createWidget(W.WATCHFACE_EDIT_MASK, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: 'editor/mask.png',
      show_level: showEdit,
    })

    const edAc = LAYOUT.editAccent || { x: 102, y: 336, w: 276, h: 66 }
    const edTips = LAYOUT.editTips || { w: 228, h: 38 }
    const edSlotCenters = LAYOUT.editSlotCenters || [146, 240, 334]
    const edSlotW = LAYOUT.editSlotW || 84
    const edSlotH = LAYOUT.editSlotH || 74
    const edSlotY = LAYOUT.editSlotY || 82
    const tipsCenterX = Math.round((480 - edTips.w) / 2)

    const accentGroup = ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
      edit_id: EDIT_ACCENT_ID,
      x: edAc.x,
      y: edAc.y,
      w: edAc.w,
      h: edAc.h,
      select_image: 'editor/select_accent.png',
      un_select_image: 'editor/unselect_accent.png',
      default_type: ACCENT_BASE + DEFAULT_ACCENT_IDX,
      optional_types: ACCENT_COLORS.map((c, idx) => ({
        type: ACCENT_BASE + idx,
        preview: `editor/accent_${c.key}.png`,
        title_en: c.shortLabel || `Theme: ${c.label}`,
        title_sc: `主题: ${c.labelSc}`,
        title_tc: `主題: ${c.labelTc}`,
      })),
      count: ACCENT_COLORS.length,
      tips_BG: 'editor/tips.png',
      tips_x: tipsCenterX - edAc.x,
      tips_y: -(edTips.h + 6),
      tips_width: edTips.w,
      tips_margin: 6,
    })

    const slotGroups = edSlotCenters.map((cx, slotIdx) => {
      const base = SLOT_BASES[slotIdx]
      const slotX = cx - Math.floor(edSlotW / 2)
      return ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
        edit_id: EDIT_SLOT_IDS[slotIdx],
        x: slotX,
        y: edSlotY,
        w: edSlotW,
        h: edSlotH,
        select_image: 'editor/select_slot.png',
        un_select_image: 'editor/unselect_slot.png',
        default_type: base + DEFAULT_SLOT_IDXS[slotIdx],
        optional_types: DATA_FIELDS.map((f, idx) => ({
          type: base + idx,
          preview: `editor/field_${f.key}.png`,
          title_en: `Slot ${slotIdx + 1}: ${f.label}`,
          title_sc: `数据${slotIdx + 1}: ${f.labelSc}`,
          title_tc: `數據${slotIdx + 1}: ${f.labelTc}`,
        })),
        count: DATA_FIELDS.length,
        tips_BG: 'editor/tips.png',
        tips_x: tipsCenterX - slotX,
        tips_y: edSlotH + 8,
        tips_width: edTips.w,
        tips_margin: 6,
      })
    })

    const readConfig = () => ({
      accent: ACCENT_COLORS[readEditIndex(accentGroup, ACCENT_BASE, ACCENT_COLORS.length, DEFAULT_ACCENT_IDX)],
      slots: slotGroups.map((grp, idx) =>
        DATA_FIELDS[readEditIndex(grp, SLOT_BASES[idx], DATA_FIELDS.length, DEFAULT_SLOT_IDXS[idx])],
      ),
    })

    let cfg = readConfig()

    // 2. Backgrounds (Normal 3D Base + Multi-Tone Accent Overlay + Pure Black AOD)
    ui.createWidget(W.IMG, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: 'bg_base.png',
      show_level: showNormal,
    })

    const accentOverlay = ui.createWidget(W.IMG, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: `accents/${cfg.accent.key}.png`,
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

    // 3. Top-Right L / M / H Energy (BioCharge) Gauge (1 IMG_LEVEL per theme)
    const bioDt = resolveDataType('BIO_CHARGE')
    const lmhWidgets = {}
    ACCENT_COLORS.forEach((c) => {
      const imgs = [0, 1, 2, 3].map((lvl) => `lmh/${c.key}/${lvl}.png`)
      if (bioDt !== undefined) {
        const w = ui.createWidget(W.IMG_LEVEL, {
          x: LAYOUT.lmh.x,
          y: LAYOUT.lmh.y,
          w: LAYOUT.lmh.w,
          h: LAYOUT.lmh.h,
          image_array: imgs,
          image_length: imgs.length,
          type: bioDt,
          show_level: showNormal,
        })
        w.setProperty(PROP.VISIBLE, c.key === cfg.accent.key)
        lmhWidgets[c.key] = w
      } else {
        const w = ui.createWidget(W.IMG, {
          x: LAYOUT.lmh.x,
          y: LAYOUT.lmh.y,
          w: LAYOUT.lmh.w,
          h: LAYOUT.lmh.h,
          src: imgs[3],
          show_level: showNormal,
        })
        w.setProperty(PROP.VISIBLE, c.key === cfg.accent.key)
        lmhWidgets[c.key] = w
      }
    })

    // 4. Upper-Left LCD: 3 Editable Biometric Slots (HRV, RHR, ENERGY by default)
    const slotH = GLYPH_METRICS.slot_h || 28
    const slotViews = LAYOUT.slotCenters.map((cx, slotIdx) => {
      const labelWidget = ui.createWidget(W.IMG, {
        x: cx - 28,
        y: LAYOUT.slotLblY,
        w: 56,
        h: 17,
        src: `slot_labels/${cfg.slots[slotIdx].key}.png`,
        show_level: showNormal,
      })

      const sysWidgets = {}
      Object.keys(SYSTEM_FIELD_DT).forEach((fkey) => {
        const dt = resolveDataType(SYSTEM_FIELD_DT[fkey])
        if (dt !== undefined) {
          const w = ui.createWidget(W.TEXT_IMG, {
            x: cx - 27,
            y: LAYOUT.slotValY,
            w: 54,
            h: slotH + 2,
            font_array: DATA_FONT_SLOT,
            invalid_image: 'data/slot/invalid.png',
            align_h: ALIGN.CENTER_H,
            h_space: 1,
            type: dt,
            show_level: showNormal,
          })
          w.setProperty(PROP.VISIBLE, false)
          sysWidgets[fkey] = w
        }
      })

      const customSprites = Array.from({ length: 5 }, () =>
        ui.createWidget(W.IMG, {
          x: cx - 10,
          y: LAYOUT.slotValY,
          w: 22,
          h: slotH,
          src: 'data/slot/0.png',
          show_level: showNormal,
        }),
      )
      customSprites.forEach((sp) => sp.setProperty(PROP.VISIBLE, false))

      const initClickDt = resolveDataType(SLOT_CLICK_DT[cfg.slots[slotIdx].key])
      const clickWidget = ui.createWidget(W.IMG_CLICK, {
        x: cx - 27,
        y: 84,
        w: 54,
        h: 48,
        src: '',
        type: initClickDt !== undefined ? initClickDt : resolveDataType('HEART') || 1,
        show_level: showNormal,
      })

      return { cx, labelWidget, sysWidgets, customSprites, clickWidget }
    })

    // 5. Lower Row of Upper LCD: Live Heart Rate (supports 2 & 3 digits cleanly) + 10-Segment Steps Bar
    const hrH = GLYPH_METRICS.hr_h || 32
    const hrSprites = Array.from({ length: 3 }, () =>
      ui.createWidget(W.IMG, {
        x: LAYOUT.hrCenterX - 12,
        y: LAYOUT.hrValY,
        w: 24,
        h: hrH,
        src: 'data/hr/dash.png',
        show_level: showNormal,
      }),
    )

    const heartClickDt = resolveDataType('HEART')
    if (heartClickDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: 58,
        y: 138,
        w: 108,
        h: 50,
        src: '',
        type: heartClickDt,
        show_level: showNormal,
      })
    }

    const stepsBarWidget = ui.createWidget(W.IMG, {
      x: LAYOUT.stepsBar.x,
      y: LAYOUT.stepsBar.y,
      w: LAYOUT.stepsBar.w,
      h: LAYOUT.stepsBar.h,
      src: 'steps_bar/0.png',
      show_level: showNormal,
    })

    const stepClickDt = resolveDataType('STEP')
    if (stepClickDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: 170,
        y: 138,
        w: 112,
        h: 50,
        src: '',
        type: stepClickDt,
        show_level: showNormal,
      })
    }

    // 6. Right Circular 3D PWR Turret Sub-Dial (10-Segment Radial Battery + Center %)
    const pwrHalf = Math.floor(LAYOUT.pwrDialSize / 2)
    const pwrDialWidget = ui.createWidget(W.IMG, {
      x: LAYOUT.pwrCx - pwrHalf,
      y: LAYOUT.pwrCy - pwrHalf,
      w: LAYOUT.pwrDialSize,
      h: LAYOUT.pwrDialSize,
      src: 'pwr_dial/8.png',
      show_level: showNormal,
    })

    const pwrH = GLYPH_METRICS.pwr_h || 17
    const pwrSprites = Array.from({ length: 4 }, () =>
      ui.createWidget(W.IMG, {
        x: LAYOUT.pwrCx - 16,
        y: LAYOUT.pwrCy - Math.floor(pwrH / 2),
        w: 18,
        h: pwrH,
        src: 'data/pwr/0.png',
        show_level: showNormal,
      }),
    )

    const battClickDt = resolveDataType('BATTERY')
    if (battClickDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: LAYOUT.pwrCx - pwrHalf,
        y: LAYOUT.pwrCy - pwrHalf,
        w: LAYOUT.pwrDialSize,
        h: LAYOUT.pwrDialSize,
        src: '',
        type: battClickDt,
        show_level: showNormal,
      })
    }

    // 7. Middle-Left Recessed Matrix Date Pill (Weekday & Month in LED color, Day Number in Accent highlight)
    const dpX = LAYOUT.datePill.x
    const dpY = LAYOUT.datePill.y
    const dpW = LAYOUT.datePill.w
    const dpH = LAYOUT.datePill.h
    const dayColorInit = cfg.accent.dayHex !== undefined ? cfg.accent.dayHex : cfg.accent.hex

    const normDateLeft = ui.createWidget(W.TEXT, {
      x: dpX + 2,
      y: dpY,
      w: 72,
      h: dpH,
      text: 'MON',
      color: cfg.accent.hex,
      text_size: 25,
      align_h: ALIGN.RIGHT,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })

    const normDateDay = ui.createWidget(W.TEXT, {
      x: dpX + 76,
      y: dpY,
      w: 46,
      h: dpH,
      text: '30',
      color: dayColorInit,
      text_size: 26,
      align_h: ALIGN.CENTER_H,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })

    const normDateRight = ui.createWidget(W.TEXT, {
      x: dpX + 124,
      y: dpY,
      w: dpW - 126,
      h: dpH,
      text: 'NOV',
      color: cfg.accent.hex,
      text_size: 25,
      align_h: ALIGN.LEFT,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })

    const aodDateWidget = ui.createWidget(W.TEXT, {
      x: 70,
      y: LAYOUT.aodDateY,
      w: 340,
      h: 36,
      text: 'MON 30 NOV',
      color: 0xF4F4F4,
      text_size: 28,
      align_h: ALIGN.CENTER_H,
      align_v: ALIGN.CENTER_V,
      show_level: showAod,
    })

    // 8. Weather LCD Strip (Temperature + Icon + Localized Condition Text)
    const weatherCurDt = resolveDataType('WEATHER_CURRENT')
    const tempUnitImg = isFahrenheit() ? 'data/temp/degf.png' : 'data/temp/degc.png'
    if (weatherCurDt !== undefined) {
      const tempH = GLYPH_METRICS.temp_h || 23
      ui.createWidget(W.TEXT_IMG, {
        x: 105,
        y: 258,
        w: 68,
        h: tempH + 4,
        font_array: DATA_FONT_TEMP,
        negative_image: 'data/temp/minus.png',
        unit_en: tempUnitImg,
        unit_sc: tempUnitImg,
        unit_tc: tempUnitImg,
        invalid_image: 'data/temp/invalid.png',
        align_h: ALIGN.CENTER_H,
        h_space: 1,
        type: weatherCurDt,
        show_level: showNormal,
      })
    }

    const weatherDt = resolveDataType('WEATHER')
    if (weatherDt !== undefined) {
      ui.createWidget(W.IMG_LEVEL, {
        x: 176,
        y: 257,
        w: 26,
        h: 26,
        image_array: WEATHER_IMAGES,
        image_length: WEATHER_IMAGES.length,
        type: weatherDt,
        show_level: showNormal,
      })
    }

    const weatherCondWidget = ui.createWidget(W.TEXT, {
      x: 204,
      y: 257,
      w: 62,
      h: 26,
      text: 'CLEAR',
      color: 0x000000,
      text_size: 17,
      align_h: ALIGN.CENTER_H,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })

    if (weatherCurDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: 104,
        y: 253,
        w: 164,
        h: 34,
        src: '',
        type: weatherCurDt,
        show_level: showNormal,
      })
    }

    // 9. Alarm Status Indicator (Left Status Column below AM/PM)
    if (SYS_STATUS.ALARM !== undefined) {
      ui.createWidget(W.IMG_STATUS, {
        x: 79,
        y: 327,
        w: 20,
        h: 20,
        src: 'icons/alarm.png',
        type: SYS_STATUS.ALARM,
        show_level: showNormal,
      })
    }

    // 10. Main Hero 7-Segment Clock (Normal) + Large Centered Casio Outlined AOD + Live Seconds
    const ampmWidget = ui.createWidget(W.IMG, {
      x: 73,
      y: 299,
      w: 30,
      h: 15,
      src: 'clock/pm.png',
      show_level: showNormal,
    })

    const colonGap = LAYOUT.clockColonGap !== undefined ? LAYOUT.clockColonGap : 4
    const clockSlotsX = [
      LAYOUT.clockX,
      LAYOUT.clockX + LAYOUT.clockDigitW + LAYOUT.clockGap,
      LAYOUT.clockX + 2 * LAYOUT.clockDigitW + LAYOUT.clockGap + colonGap,
      LAYOUT.clockX + 2 * LAYOUT.clockDigitW + LAYOUT.clockGap + LAYOUT.clockColonW + 2 * colonGap,
      LAYOUT.clockX + 3 * LAYOUT.clockDigitW + 2 * LAYOUT.clockGap + LAYOUT.clockColonW + 2 * colonGap,
    ]

    const normClockDigits = [0, 1, 3, 4].map((slotIdx) =>
      ui.createWidget(W.IMG, {
        x: clockSlotsX[slotIdx],
        y: LAYOUT.clockY,
        w: LAYOUT.clockDigitW,
        h: LAYOUT.clockDigitH,
        src: 'clock/0.png',
        show_level: showNormal,
      }),
    )

    ui.createWidget(W.IMG, {
      x: clockSlotsX[2],
      y: LAYOUT.clockY,
      w: LAYOUT.clockColonW,
      h: LAYOUT.clockDigitH,
      src: 'clock/colon.png',
      show_level: showNormal,
    })

    // Large Centered Casio-Style Outlined AOD Clock (dynamically centered for 12h & 24h)
    const aodClockSprites = Array.from({ length: 5 }, (_, i) =>
      ui.createWidget(W.IMG, {
        x: 40 + i * 80,
        y: LAYOUT.aodClockY,
        w: i === 2 ? LAYOUT.aodColonW : LAYOUT.aodDigitW,
        h: LAYOUT.aodDigitH,
        src: i === 2 ? 'clock_aod/colon.png' : 'clock_aod/0.png',
        show_level: showAod,
      }),
    )

    // Dedicated Live Seconds Sprites (guaranteed to render on all Zepp OS 3.6+ watches!)
    const secDigits = [0, 1].map((idx) =>
      ui.createWidget(W.IMG, {
        x: LAYOUT.secX + idx * (LAYOUT.secDigitW + LAYOUT.secGap),
        y: LAYOUT.secY,
        w: LAYOUT.secDigitW,
        h: LAYOUT.secDigitH,
        src: 'clock_sec/0.png',
        show_level: showNormal,
      }),
    )

    // 11. Hardware Sensors
    const timeSensor = safeCreateSensor(sensor.Time)
    const hrSensor = safeCreateSensor(sensor.HeartRate)
    const stepSensor = safeCreateSensor(sensor.Step)
    const calSensor = safeCreateSensor(sensor.Calorie)
    const distSensor = safeCreateSensor(sensor.Distance)
    const battSensor = safeCreateSensor(sensor.Battery)
    const spo2Sensor = safeCreateSensor(sensor.BloodOxygen)
    const baroSensor = safeCreateSensor(sensor.Barometer)
    const weatherSensor = safeCreateSensor(sensor.Weather)

    const formatSlotValue = (key) => {
      try {
        if (key === 'rhr') {
          const v = hrSensor && typeof hrSensor.getResting === 'function' ? hrSensor.getResting() : 0
          return v > 0 ? String(Math.round(v)) : '--'
        }
        if (key === 'steps') {
          const v = stepSensor ? stepSensor.getCurrent() : 0
          if (v >= 10000) return `${(v / 1000).toFixed(1)}k`
          return String(Math.max(0, Math.round(v)))
        }
        if (key === 'cal') {
          const v = calSensor ? calSensor.getCurrent() : 0
          return String(Math.max(0, Math.round(v)))
        }
        if (key === 'dist') {
          const m = distSensor ? distSensor.getCurrent() : 0
          return (Math.max(0, m) / 1000).toFixed(1)
        }
        if (key === 'spo2') {
          const v = spo2Sensor ? spo2Sensor.getCurrent() : 0
          return v > 0 ? `${Math.round(v)}%` : '--'
        }
        if (key === 'alti') {
          const v = baroSensor && typeof baroSensor.getAltitude === 'function' ? baroSensor.getAltitude() : null
          return typeof v === 'number' && !isNaN(v) ? String(Math.round(v)) : '--'
        }
        if (key === 'batt') {
          const v = battSensor ? battSensor.getCurrent() : 0
          return `${Math.max(0, Math.min(100, Math.round(v)))}%`
        }
      } catch (_e) {}
      return '--'
    }

    const updateSlots = () => {
      slotViews.forEach((view, idx) => {
        const field = cfg.slots[idx]
        view.labelWidget.setProperty(PROP.MORE, {
          x: view.cx - 28,
          y: LAYOUT.slotLblY,
          w: 56,
          h: 17,
          src: `slot_labels/${field.key}.png`,
        })

        const isSys = Boolean(SYSTEM_FIELD_DT[field.key] && view.sysWidgets[field.key])
        Object.keys(view.sysWidgets).forEach((k) => {
          view.sysWidgets[k].setProperty(PROP.VISIBLE, isSys && k === field.key)
        })

        if (isSys) {
          view.customSprites.forEach((sp) => sp.setProperty(PROP.VISIBLE, false))
        } else {
          const valStr = formatSlotValue(field.key)
          renderSpriteText(view.customSprites, valStr, 'data/slot', GLYPH_METRICS.slot, view.cx, LAYOUT.slotValY, 1)
        }

        const clickDt = resolveDataType(SLOT_CLICK_DT[field.key])
        if (clickDt !== undefined) {
          view.clickWidget.setProperty(PROP.MORE, {
            x: view.cx - 27,
            y: 84,
            w: 54,
            h: 48,
            src: '',
            type: clickDt,
          })
        }
      })
    }

    const updateAccent = () => {
      accentOverlay.setProperty(PROP.MORE, {
        x: 0,
        y: 0,
        w: 480,
        h: 480,
        src: `accents/${cfg.accent.key}.png`,
      })
      const dayCol = cfg.accent.dayHex !== undefined ? cfg.accent.dayHex : cfg.accent.hex
      normDateLeft.setProperty(PROP.COLOR, cfg.accent.hex)
      normDateDay.setProperty(PROP.COLOR, dayCol)
      normDateRight.setProperty(PROP.COLOR, cfg.accent.hex)
      ACCENT_COLORS.forEach((c) => {
        if (lmhWidgets[c.key]) {
          lmhWidgets[c.key].setProperty(PROP.VISIBLE, c.key === cfg.accent.key)
        }
      })
    }

    const updateTimeAndDate = () => {
      if (!timeSensor) return
      const is12h = timeSensor.getHourFormat() === 0
      const rawH = timeSensor.getHours()
      const fmtH = is12h ? timeSensor.getFormatHour() : rawH
      const mins = timeSensor.getMinutes()

      const hStr = is12h ? String(fmtH) : (fmtH < 10 ? `0${fmtH}` : String(fmtH))
      const mStr = mins < 10 ? `0${mins}` : String(mins)

      const d0 = hStr.length === 2 ? hStr[0] : null
      const d1 = hStr.length === 2 ? hStr[1] : hStr[0]

      normClockDigits[0].setProperty(PROP.SRC, d0 !== null ? `clock/${d0}.png` : 'clock/ghost.png')
      normClockDigits[1].setProperty(PROP.SRC, `clock/${d1}.png`)
      normClockDigits[2].setProperty(PROP.SRC, `clock/${mStr[0]}.png`)
      normClockDigits[3].setProperty(PROP.SRC, `clock/${mStr[1]}.png`)

      // Large Centered Casio Outlined AOD Clock (4-cell ghost symmetry for 12h & 24h)
      const aodChars = [d0 !== null ? d0 : 'ghost', d1, 'colon', mStr[0], mStr[1]]
      let aodTotalW = 0
      for (let i = 0; i < aodChars.length; i++) {
        aodTotalW += aodChars[i] === 'colon' ? LAYOUT.aodColonW : LAYOUT.aodDigitW
        if (i < aodChars.length - 1) aodTotalW += LAYOUT.aodGap
      }
      let curAodX = Math.round((480 - aodTotalW) / 2)
      for (let i = 0; i < aodClockSprites.length; i++) {
        const sp = aodClockSprites[i]
        if (i >= aodChars.length) {
          sp.setProperty(PROP.VISIBLE, false)
          continue
        }
        const ch = aodChars[i]
        const w = ch === 'colon' ? LAYOUT.aodColonW : LAYOUT.aodDigitW
        sp.setProperty(PROP.MORE, {
          x: curAodX,
          y: LAYOUT.aodClockY,
          w,
          h: LAYOUT.aodDigitH,
          src: `clock_aod/${ch}.png`,
        })
        sp.setProperty(PROP.VISIBLE, true)
        curAodX += w + LAYOUT.aodGap
      }

      if (is12h) {
        ampmWidget.setProperty(PROP.SRC, rawH >= 12 ? 'clock/pm.png' : 'clock/am.png')
        ampmWidget.setProperty(PROP.VISIBLE, true)
      } else {
        ampmWidget.setProperty(PROP.VISIBLE, false)
      }

      const loc = getLocaleKey()
      const wdIdx = Math.max(0, Math.min(6, (timeSensor.getDay() || 1) - 1))
      const moIdx = Math.max(0, Math.min(11, (timeSensor.getMonth() || 1) - 1))
      const dayNum = timeSensor.getDate() || 1
      const wdStr = (WEEKDAYS[loc] || WEEKDAYS.en)[wdIdx]
      const moStr = (MONTHS[loc] || MONTHS.en)[moIdx]
      const dayStr = dayNum < 10 ? `0${dayNum}` : String(dayNum)
      if (loc === 'sc' || loc === 'tc') {
        normDateLeft.setProperty(PROP.TEXT, moStr)
        normDateDay.setProperty(PROP.TEXT, `${dayNum}日`)
        normDateRight.setProperty(PROP.TEXT, wdStr)
        aodDateWidget.setProperty(PROP.TEXT, `${moStr}${dayNum}日 ${wdStr}`)
      } else {
        normDateLeft.setProperty(PROP.TEXT, wdStr)
        normDateDay.setProperty(PROP.TEXT, dayStr)
        normDateRight.setProperty(PROP.TEXT, moStr)
        aodDateWidget.setProperty(PROP.TEXT, `${wdStr} ${dayStr} ${moStr}`)
      }
    }

    const updateHeartRate = () => {
      let bpm = 0
      try {
        if (hrSensor) {
          bpm = hrSensor.getCurrent() || (typeof hrSensor.getLast === 'function' ? hrSensor.getLast() : 0) || 0
        }
      } catch (_e) {}
      const str = bpm > 0 ? String(Math.round(bpm)) : '--'
      renderSpriteText(hrSprites, str, 'data/hr', GLYPH_METRICS.hr, LAYOUT.hrCenterX, LAYOUT.hrValY, 1)
    }

    const updateStepsBar = () => {
      let lvl = 0
      try {
        if (stepSensor) {
          const cur = stepSensor.getCurrent() || 0
          const tgt = stepSensor.getTarget() || 8000
          lvl = Math.max(0, Math.min(10, Math.round((cur / Math.max(1, tgt)) * 10)))
        }
      } catch (_e) {}
      stepsBarWidget.setProperty(PROP.SRC, `steps_bar/${lvl}.png`)
    }

    const updateBattery = () => {
      let pct = 0
      try {
        if (battSensor) pct = Math.max(0, Math.min(100, Math.round(battSensor.getCurrent() || 0)))
      } catch (_e) {}
      const lvl = Math.max(0, Math.min(10, Math.round(pct / 10)))
      pwrDialWidget.setProperty(PROP.SRC, `pwr_dial/${lvl}.png`)
      renderSpriteText(
        pwrSprites,
        `${pct}%`,
        'data/pwr',
        GLYPH_METRICS.pwr,
        LAYOUT.pwrCx,
        LAYOUT.pwrCy - Math.floor(pwrH / 2),
        1,
      )
    }

    const updateSeconds = () => {
      if (!timeSensor) return
      try {
        const sec = timeSensor.getSeconds() || 0
        const sStr = sec < 10 ? `0${sec}` : String(sec)
        secDigits[0].setProperty(PROP.SRC, `clock_sec/${sStr[0]}.png`)
        secDigits[1].setProperty(PROP.SRC, `clock_sec/${sStr[1]}.png`)
      } catch (_e) {}
    }

    const updateWeatherCondition = () => {
      try {
        if (!weatherSensor) return
        const fc =
          typeof weatherSensor.getForecast === 'function'
            ? weatherSensor.getForecast()
            : typeof weatherSensor.getForecastWeather === 'function'
              ? weatherSensor.getForecastWeather()
              : null
        const arr = fc && fc.forecastData && fc.forecastData.data
        const idx = arr && arr.length > 0 && typeof arr[0].index === 'number' ? arr[0].index : -1
        const loc = getLocaleKey()
        const table = WEATHER_TEXT[loc] || WEATHER_TEXT.en
        weatherCondWidget.setProperty(PROP.TEXT, idx >= 0 && idx < table.length ? table[idx] : '--')
      } catch (_e) {}
    }

    let secTimer = null
    const stopSecTimer = () => {
      if (secTimer !== null) {
        try {
          clearInterval(secTimer)
        } catch (_e) {}
        secTimer = null
      }
    }
    const startSecTimer = () => {
      stopSecTimer()
      updateSeconds()
      try {
        secTimer = setInterval(updateSeconds, 1000)
      } catch (_e) {}
    }
    this._cleanups.push(stopSecTimer)

    const refreshAll = () => {
      cfg = readConfig()
      updateAccent()
      updateSlots()
      updateTimeAndDate()
      updateSeconds()
      updateHeartRate()
      updateStepsBar()
      updateBattery()
      updateWeatherCondition()
    }

    // 12. Register Sensor Listeners & Cleanups
    const bindListener = (obj, onMethod, offMethod, cb) => {
      if (obj && typeof obj[onMethod] === 'function') {
        obj[onMethod](cb)
        if (typeof obj[offMethod] === 'function') {
          this._cleanups.push(() => {
            try {
              obj[offMethod](cb)
            } catch (_e) {}
          })
        }
      }
    }

    bindListener(timeSensor, 'onPerMinute', 'offPerMinute', () => {
      updateTimeAndDate()
      updateWeatherCondition()
    })
    bindListener(hrSensor, 'onCurrentChange', 'offCurrentChange', updateHeartRate)
    bindListener(hrSensor, 'onRestingChange', 'offRestingChange', updateSlots)
    bindListener(stepSensor, 'onChange', 'offChange', () => {
      updateStepsBar()
      updateSlots()
    })
    bindListener(calSensor, 'onChange', 'offChange', updateSlots)
    bindListener(distSensor, 'onChange', 'offChange', updateSlots)
    bindListener(spo2Sensor, 'onChange', 'offChange', updateSlots)
    bindListener(baroSensor, 'onChange', 'offChange', updateSlots)
    bindListener(battSensor, 'onChange', 'offChange', () => {
      updateBattery()
      updateSlots()
    })

    // 13. WIDGET_DELEGATE for Post-Edit & Wake Refresh + Active-Only Seconds Timer
    ui.createWidget(W.WIDGET_DELEGATE, {
      resume_call: () => {
        refreshAll()
        startSecTimer()
      },
      pause_call: () => {
        stopSecTimer()
      },
    })

    refreshAll()
    startSecTimer()
  },

  onDestroy() {
    if (this._cleanups) {
      this._cleanups.forEach((fn) => fn())
      this._cleanups = []
    }
  },
})
