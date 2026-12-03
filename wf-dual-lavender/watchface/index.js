import * as ui from '@zos/ui'
import * as sensor from '@zos/sensor'
import { GLYPH_METRICS, PALETTE, CLOCK_COMBOS, DATA_FIELDS } from './glyphs'

const W = ui.widget || (typeof hmUI !== 'undefined' && hmUI.widget)
const PROP = ui.prop || (typeof hmUI !== 'undefined' && hmUI.prop)
const ALIGN = ui.align || (typeof hmUI !== 'undefined' && hmUI.align)
const SL = ui.show_level || (typeof hmUI !== 'undefined' && hmUI.show_level)

const EDIT_SEC_COLOR_ID = 101
const EDIT_LEFT_CLOCK_ID = 102
const EDIT_RIGHT_CLOCK_ID = 103
const EDIT_FIELD_1_ID = 104
const EDIT_FIELD_2_ID = 105
const EDIT_FIELD_3_ID = 106
const EDIT_FIELD_4_ID = 107

const SEC_COLOR_BASE = 100100
const LEFT_CLOCK_BASE = 100200
const RIGHT_CLOCK_BASE = 100300
const FIELD_BASES = [100400, 100500, 100600, 100700]

const DEFAULT_SEC_COLOR_IDX = 0 // Lavender
const DEFAULT_LEFT_CLOCK_IDX = 6 // White + ON Solid / OFF Outline (1*4 + 2)
const DEFAULT_RIGHT_CLOCK_IDX = 2 // Lavender + ON Solid / OFF Outline (0*4 + 2) -> AOD OPR <= 10%
const DEFAULT_FIELD_IDXS = [0, 1, 2, 3] // HRV, RHR, ENERGY, PAI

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

const SYSTEM_FIELD_DT = {
  hrv: 'HRV',
  bio: 'BIO_CHARGE',
  pai: 'PAI_WEEKLY',
}

const HEART_COLOR = 0xFF435A
const TRACK_COLOR = 0x2A2A2A
const DIVIDER_COLOR = 0x6E6E6E
const SUB_LAV_HEX = 0xCDC3E1

const SPARK_BOX = { x: 175, y: 396, w: 130, h: 18 }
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

    // 1. In-Place Watchface Editor (Mask + 7 Editable Zones, Option B unified Clock Color+Style)
    ui.createWidget(W.WATCHFACE_EDIT_MASK, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: 'editor/mask.png',
      show_level: showEdit,
    })

    const secColorGroup = ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
      edit_id: EDIT_SEC_COLOR_ID,
      x: 118,
      y: 36,
      w: 244,
      h: 112,
      select_image: 'editor/select_244x112.png',
      un_select_image: 'editor/unselect_244x112.png',
      default_type: SEC_COLOR_BASE + DEFAULT_SEC_COLOR_IDX,
      optional_types: PALETTE.map((c, idx) => ({
        type: SEC_COLOR_BASE + idx,
        preview: `editor/sec_${c.key}.png`,
        title_en: `Theme: ${c.name}`,
        title_sc: `主题: ${c.nameSc || c.name}`,
        title_tc: `主題: ${c.nameTc || c.name}`,
      })),
      count: PALETTE.length,
      tips_BG: 'editor/tips.png',
      tips_x: 40,
      tips_y: 116,
      tips_width: 164,
      tips_margin: 4,
    })

    const leftClockGroup = ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
      edit_id: EDIT_LEFT_CLOCK_ID,
      x: 42,
      y: 162,
      w: 184,
      h: 122,
      select_image: 'editor/select_184x122.png',
      un_select_image: 'editor/unselect_184x122.png',
      default_type: LEFT_CLOCK_BASE + DEFAULT_LEFT_CLOCK_IDX,
      optional_types: CLOCK_COMBOS.map((cb, idx) => ({
        type: LEFT_CLOCK_BASE + idx,
        preview: `editor/left_${cb.comboKey}.png`,
        title_en: cb.title,
        title_sc: cb.titleSc || cb.title,
        title_tc: cb.titleTc || cb.title,
      })),
      count: CLOCK_COMBOS.length,
      tips_BG: 'editor/tips.png',
      tips_x: 10,
      tips_y: -34,
      tips_width: 164,
      tips_margin: 4,
    })

    const rightClockGroup = ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
      edit_id: EDIT_RIGHT_CLOCK_ID,
      x: 254,
      y: 162,
      w: 184,
      h: 122,
      select_image: 'editor/select_184x122.png',
      un_select_image: 'editor/unselect_184x122.png',
      default_type: RIGHT_CLOCK_BASE + DEFAULT_RIGHT_CLOCK_IDX,
      optional_types: CLOCK_COMBOS.map((cb, idx) => ({
        type: RIGHT_CLOCK_BASE + idx,
        preview: `editor/right_${cb.comboKey}.png`,
        title_en: cb.title,
        title_sc: cb.titleSc || cb.title,
        title_tc: cb.titleTc || cb.title,
      })),
      count: CLOCK_COMBOS.length,
      tips_BG: 'editor/tips.png',
      tips_x: 10,
      tips_y: -34,
      tips_width: 164,
      tips_margin: 4,
    })

    const fieldEditSpecs = [
      { id: EDIT_FIELD_1_ID, x: 70 },
      { id: EDIT_FIELD_2_ID, x: 154 },
      { id: EDIT_FIELD_3_ID, x: 244 },
      { id: EDIT_FIELD_4_ID, x: 328 },
    ]

    const fieldGroups = fieldEditSpecs.map((spec, slotIdx) => {
      const base = FIELD_BASES[slotIdx]
      return ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
        edit_id: spec.id,
        x: spec.x,
        y: 282,
        w: 82,
        h: 66,
        select_image: 'editor/select_82x66.png',
        un_select_image: 'editor/unselect_82x66.png',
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
        tips_x: -41,
        tips_y: -34,
        tips_width: 164,
        tips_margin: 4,
      })
    })

    const readConfig = () => {
      const secColor = PALETTE[readIndex(secColorGroup, SEC_COLOR_BASE, PALETTE.length, DEFAULT_SEC_COLOR_IDX)]
      const leftCombo = CLOCK_COMBOS[readIndex(leftClockGroup, LEFT_CLOCK_BASE, CLOCK_COMBOS.length, DEFAULT_LEFT_CLOCK_IDX)]
      const rightCombo = CLOCK_COMBOS[readIndex(rightClockGroup, RIGHT_CLOCK_BASE, CLOCK_COMBOS.length, DEFAULT_RIGHT_CLOCK_IDX)]
      return {
        secColor,
        leftColor: { key: leftCombo.colorKey, normalHex: leftCombo.normalHex, aodHex: leftCombo.aodHex },
        rightColor: { key: rightCombo.colorKey, normalHex: rightCombo.normalHex, aodHex: rightCombo.aodHex },
        leftStyle: { normalSolid: leftCombo.normalSolid, aodSolid: leftCombo.aodSolid },
        rightStyle: { normalSolid: rightCombo.normalSolid, aodSolid: rightCombo.aodSolid },
        fields: fieldGroups.map((grp, slotIdx) =>
          DATA_FIELDS[readIndex(grp, FIELD_BASES[slotIdx], DATA_FIELDS.length, DEFAULT_FIELD_IDXS[slotIdx])],
        ),
      }
    }

    let cfg = readConfig()

    // 2. Background (Top Battery Capsule in secondary) + Left & Right Biometric Pills
    const bgWidget = ui.createWidget(W.IMG, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: `bg_${cfg.secColor.key}.png`,
      show_level: showNormal,
    })

    const leftPillWidget = ui.createWidget(W.IMG, {
      x: 68,
      y: 282,
      w: 168,
      h: 66,
      src: `pills/pill_${cfg.leftColor.key}.png`,
      show_level: showNormal,
    })

    const rightPillWidget = ui.createWidget(W.IMG, {
      x: 244,
      y: 282,
      w: 168,
      h: 66,
      src: `pills/pill_${cfg.rightColor.key}.png`,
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

    // 3. Slim Left & Right Perimeter Progress Arcs (Secondary color)
    const stepsArcSpec = {
      center_x: 240,
      center_y: 240,
      radius: 228,
      line_width: 7,
      start_angle: 222,
      end_angle: 318,
      color: cfg.secColor.normalHex,
    }
    const calArcSpec = {
      center_x: 240,
      center_y: 240,
      radius: 228,
      line_width: 7,
      start_angle: 138,
      end_angle: 42,
      color: cfg.secColor.normalHex,
    }

    ui.createWidget(W.ARC_PROGRESS, {
      ...stepsArcSpec,
      color: TRACK_COLOR,
      level: 100,
      show_level: showNormal,
    })
    const stepsArc = ui.createWidget(W.ARC_PROGRESS, {
      ...stepsArcSpec,
      level: 0,
      show_level: showNormal,
    })

    ui.createWidget(W.ARC_PROGRESS, {
      ...calArcSpec,
      color: TRACK_COLOR,
      level: 100,
      show_level: showNormal,
    })
    const calArc = ui.createWidget(W.ARC_PROGRESS, {
      ...calArcSpec,
      level: 0,
      show_level: showNormal,
    })

    // 4. Top Battery Inside Capsule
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

    // 5. Weather Condition Icon + Temp + Supplementary Condition Text | Unified Date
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
      color: SUB_LAV_HEX,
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

    const dateWidgetDayName = ui.createWidget(W.TEXT, {
      x: 214,
      y: 104,
      w: 64,
      h: 38,
      text: DAYS[7],
      color: cfg.secColor.normalHex,
      text_size: 26,
      align_h: ALIGN.LEFT,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })
    const dateWidgetDayNum = ui.createWidget(W.TEXT, {
      x: 278,
      y: 104,
      w: 40,
      h: 38,
      text: '08',
      color: 0xFFFFFF,
      text_size: 26,
      align_h: ALIGN.CENTER_H,
      align_v: ALIGN.CENTER_V,
      show_level: showNormal,
    })
    const dateWidgetMonth = ui.createWidget(W.TEXT, {
      x: 318,
      y: 104,
      w: 72,
      h: 38,
      text: MONTHS[11],
      color: cfg.secColor.normalHex,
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

    // 6. Optically Centered Digital Clock (identical y=166 in Normal & AOD to avoid jump)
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

    // 7. 4 Configurable Biometric Data Field Slots inside Dual Pills
    const colCenters = [111, 193, 287, 369]
    const slotWidgets = colCenters.map((cx, idx) => {
      const boxW = 78
      const boxX = cx - boxW / 2
      const isRightPill = idx >= 2
      const initField = cfg.fields[idx]

      const labelWidget = ui.createWidget(W.TEXT, {
        x: boxX,
        y: 287,
        w: boxW,
        h: 20,
        text: initField.label,
        color: isRightPill ? cfg.rightColor.normalHex : cfg.leftColor.normalHex,
        text_size: initField.label.length >= 5 ? 16 : 18,
        align_h: ALIGN.CENTER_H,
        align_v: ALIGN.CENTER_V,
        show_level: showNormal,
      })

      const textValueWidget = ui.createWidget(W.TEXT, {
        x: boxX,
        y: 306,
        w: boxW,
        h: 34,
        text: '--',
        color: 0xFFFFFF,
        text_size: 30,
        align_h: ALIGN.CENTER_H,
        align_v: ALIGN.CENTER_V,
        show_level: showNormal,
      })
      textValueWidget.setProperty(PROP.VISIBLE, false)

      const imgWidgets = {}
      Object.keys(SYSTEM_FIELD_DT).forEach((fieldKey) => {
        const dt = resolveDataType(SYSTEM_FIELD_DT[fieldKey])
        if (dt !== undefined) {
          const w = ui.createWidget(W.TEXT_IMG, {
            x: boxX,
            y: 309,
            w: boxW,
            h: 32,
            font_array: DATA_FONT_WHITE,
            invalid_image: 'data/white/invalid.png',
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

      return { labelWidget, textValueWidget, imgWidgets }
    })

    // 8. Bottom Heart Rate + Sparkline (within safe round-screen margins)
    ui.createWidget(W.IMG, {
      x: 198,
      y: 358,
      w: 30,
      h: 28,
      src: 'icons/heart.png',
      show_level: showNormal,
    })

    const hrDt = resolveDataType('HEART')
    if (hrDt !== undefined) {
      ui.createWidget(W.TEXT_IMG, {
        x: 236,
        y: 356,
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

    // 9. Touch Shortcuts
    if (hrDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: 170,
        y: 352,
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
            if (res && typeof res.value === 'number' && res.value > 0) {
              return `${res.value}%`
            }
            if (typeof spo2Sensor.getLastDay === 'function') {
              const arr = spo2Sensor.getLastDay()
              if (Array.isArray(arr)) {
                for (let i = arr.length - 1; i >= 0; i--) {
                  if (typeof arr[i] === 'number' && arr[i] > 0) {
                    return `${arr[i]}%`
                  }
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
          } catch (_e) {
            return '--'
          }
        }
        default:
          return '--'
      }
    }

    const updateDataSlots = () => {
      slotWidgets.forEach((slot, idx) => {
        const field = cfg.fields[idx]
        const labelColor = idx >= 2 ? cfg.rightColor.normalHex : cfg.leftColor.normalHex
        const lblText = field.key === 'bio' ? ENERGY_LABEL : field.label
        slot.labelWidget.setProperty(PROP.TEXT, lblText)
        slot.labelWidget.setProperty(PROP.TEXT_SIZE, lblText.length >= 5 ? 16 : 18)
        slot.labelWidget.setProperty(PROP.COLOR, labelColor)

        const activeSysWidget = slot.imgWidgets[field.key] || null
        Object.keys(slot.imgWidgets).forEach((k) => {
          const w = slot.imgWidgets[k]
          if (w && k !== field.key) {
            w.setProperty(PROP.VISIBLE, false)
          }
        })

        if (activeSysWidget) {
          slot.textValueWidget.setProperty(PROP.VISIBLE, false)
          activeSysWidget.setProperty(PROP.VISIBLE, true)
        } else {
          const valStr = formatSlotValue(field.key)
          const textSize = valStr.length <= 3 ? 31 : valStr.length === 4 ? 25 : 21
          slot.textValueWidget.setProperty(PROP.VISIBLE, true)
          slot.textValueWidget.setProperty(PROP.TEXT_SIZE, textSize)
          slot.textValueWidget.setProperty(PROP.TEXT, valStr)
        }
      })
    }

    const layoutGlyphRow = (
      widgets,
      chars,
      isAod,
      leftColorKey,
      rightColorKey,
      leftOutline,
      rightOutline,
      metricSet,
      gapDigit,
      gapColon,
    ) => {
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
        let folder
        let colorKey
        if (i < 2) {
          folder = isAod
            ? (leftOutline ? 'clock_aod_outline' : 'clock_aod')
            : (leftOutline ? 'clock_outline' : 'clock')
          colorKey = leftColorKey
        } else if (i === 2) {
          folder = isAod ? 'clock_aod' : 'clock'
          colorKey = 'white'
        } else {
          folder = isAod
            ? (rightOutline ? 'clock_aod_outline' : 'clock_aod')
            : (rightOutline ? 'clock_outline' : 'clock')
          colorKey = rightColorKey
        }
        const fname = ch === ':' ? 'colon.png' : `${ch}.png`
        widget.setProperty(PROP.VISIBLE, true)
        widget.setProperty(PROP.X, curX)
        widget.setProperty(PROP.SRC, `${folder}/${colorKey}/${fname}`)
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

      const leftNormalOutline = !cfg.leftStyle.normalSolid
      const leftAodOutline = !cfg.leftStyle.aodSolid
      const rightNormalOutline = !cfg.rightStyle.normalSolid
      const rightAodOutline = !cfg.rightStyle.aodSolid

      layoutGlyphRow(
        normalClockDigits,
        chars,
        false,
        cfg.leftColor.key,
        cfg.rightColor.key,
        leftNormalOutline,
        rightNormalOutline,
        GLYPH_METRICS.normal,
        6,
        10,
      )
      layoutGlyphRow(
        aodClockDigits,
        chars,
        true,
        cfg.leftColor.key,
        cfg.rightColor.key,
        leftAodOutline,
        rightAodOutline,
        GLYPH_METRICS.aod,
        6,
        10,
      )
      updateWeatherMeta()
    }

    const updateDate = () => {
      const wd = DAYS[timeSensor.getDay()] || DAYS[1]
      const dd = String(timeSensor.getDate()).padStart(2, '0')
      const mm = MONTHS[timeSensor.getMonth()] || MONTHS[1]
      dateWidgetDayName.setProperty(PROP.TEXT, wd)
      dateWidgetDayNum.setProperty(PROP.TEXT, dd)
      dateWidgetMonth.setProperty(PROP.TEXT, mm)
      aodDateWidget.setProperty(PROP.TEXT, `${wd} ${dd} ${mm}`)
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

    const updateProgressArcs = () => {
      const curSteps = stepSensor.getCurrent() || 0
      const tgtSteps = Math.max(1, stepSensor.getTarget() || 8000)
      const rawSteps = Math.round((curSteps * 100) / tgtSteps)
      const lvlSteps = curSteps > 0 ? Math.max(4, Math.min(100, rawSteps)) : 0
      stepsArc.setProperty(PROP.MORE, {
        ...stepsArcSpec,
        level: lvlSteps,
      })

      const curCal = calorieSensor.getCurrent() || 0
      const tgtCal = Math.max(1, calorieSensor.getTarget() || 500)
      const rawCal = Math.round((curCal * 100) / tgtCal)
      const lvlCal = curCal > 0 ? Math.max(4, Math.min(100, rawCal)) : 0
      calArc.setProperty(PROP.MORE, {
        ...calArcSpec,
        level: lvlCal,
      })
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

    const applyTheme = (next) => {
      if (next.secColor.key !== cfg.secColor.key) {
        stepsArcSpec.color = next.secColor.normalHex
        calArcSpec.color = next.secColor.normalHex
        bgWidget.setProperty(PROP.SRC, `bg_${next.secColor.key}.png`)
        dateWidgetDayName.setProperty(PROP.COLOR, next.secColor.normalHex)
        dateWidgetMonth.setProperty(PROP.COLOR, next.secColor.normalHex)
      }
      if (next.leftColor.key !== cfg.leftColor.key) {
        leftPillWidget.setProperty(PROP.SRC, `pills/pill_${next.leftColor.key}.png`)
      }
      if (next.rightColor.key !== cfg.rightColor.key) {
        rightPillWidget.setProperty(PROP.SRC, `pills/pill_${next.rightColor.key}.png`)
      }
      cfg = next
    }

    const refreshAll = () => {
      applyTheme(readConfig())
      updateTime()
      updateDate()
      updateBattery()
      updateProgressArcs()
      updateDataSlots()
      updateSparkline()
    }

    refreshAll()

    const onBatteryChange = () => {
      updateBattery()
      updateDataSlots()
    }
    const onStepChange = () => {
      updateProgressArcs()
      updateDataSlots()
    }
    const onCalorieChange = () => {
      updateProgressArcs()
      updateDataSlots()
    }
    const onSlotSensorChange = () => {
      updateDataSlots()
    }

    timeSensor.onPerMinute(refreshAll)
    timeSensor.onPerDay(updateDate)
    batterySensor.onChange(onBatteryChange)
    heartSensor.onRestingChange(onSlotSensorChange)
    heartSensor.onLastChange(updateSparkline)
    stepSensor.onChange(onStepChange)
    calorieSensor.onChange(onCalorieChange)
    if (distanceSensor && typeof distanceSensor.onChange === 'function') {
      distanceSensor.onChange(onSlotSensorChange)
    }
    if (spo2Sensor && typeof spo2Sensor.onChange === 'function') {
      spo2Sensor.onChange(onSlotSensorChange)
    }
    if (baroSensor && typeof baroSensor.onChange === 'function') {
      baroSensor.onChange(onSlotSensorChange)
    }

    ui.createWidget(W.WIDGET_DELEGATE, {
      resume_call: refreshAll,
    })

    this._cleanups.push(() => {
      try {
        if (typeof timeSensor.offPerMinute === 'function') timeSensor.offPerMinute(refreshAll)
        if (typeof timeSensor.offPerDay === 'function') timeSensor.offPerDay(updateDate)
        batterySensor.offChange(onBatteryChange)
        heartSensor.offRestingChange(onSlotSensorChange)
        heartSensor.offLastChange(updateSparkline)
        stepSensor.offChange(onStepChange)
        calorieSensor.offChange(onCalorieChange)
        if (distanceSensor && typeof distanceSensor.offChange === 'function') {
          distanceSensor.offChange(onSlotSensorChange)
        }
        if (spo2Sensor && typeof spo2Sensor.offChange === 'function') {
          spo2Sensor.offChange(onSlotSensorChange)
        }
        if (baroSensor && typeof baroSensor.offChange === 'function') {
          baroSensor.offChange(onSlotSensorChange)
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
