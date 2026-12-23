import * as ui from '@zos/ui'
import * as sensor from '@zos/sensor'
import { GLYPH_METRICS, DIAL_THEMES, DATA_FIELDS, LAYOUT } from './glyphs'

const W = ui.widget || (typeof hmUI !== 'undefined' && hmUI.widget)
const PROP = ui.prop || (typeof hmUI !== 'undefined' && hmUI.prop)
const ALIGN = ui.align || (typeof hmUI !== 'undefined' && hmUI.align)
const SL = ui.show_level || (typeof hmUI !== 'undefined' && hmUI.show_level)

const EDIT_DIAL_ID = 100
const EDIT_SLOT_IDS = [101, 102]
const DIAL_BASE = 100000
const SLOT_BASES = [100100, 100200]
const DEFAULT_DIAL_IDX = 0 // Signature Blue
const DEFAULT_SLOT_IDXS = [0, 1] // Left = HRV (0), Right = RHR (1)

const DATA_FONT_SLOT = Array.from({ length: 10 }, (_, i) => `data/slot/${i}.png`)

const SYSTEM_FIELD_DT = {
  hrv: 'HRV',
  bio: 'BIO_CHARGE',
  pai: 'PAI_WEEKLY',
}

const SLOT_CLICK_DT = {
  hrv: 'HRV',
  rhr: 'HEART',
  hr: 'HEART',
  bio: 'BIO_CHARGE',
  pai: 'PAI_WEEKLY',
  steps: 'STEP',
  cal: 'CAL',
  dist: 'DISTANCE',
  spo2: 'SPO2',
  alti: 'ALTIMETER',
}

function resolveDataType(key) {
  if (!key) return undefined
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

function renderSpriteText(widgets, textStr, fontDir, metricsMap, centerX, y, gap = 0) {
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
    const showAod = SL.ONLY_AOD || SL.ONAL_AOD
    const showEdit = SL.ONLY_EDIT

    const leftSub = LAYOUT.leftSub || { cx: 140, cy: 244, r: 55 }
    const rightSub = LAYOUT.rightSub || { cx: 340, cy: 244, r: 55 }
    const battSub = LAYOUT.battSub || { cx: 240, cy: 342, r: 53 }
    const subSpecs = [leftSub, rightSub]

    // 1. On-Watch Edit Mode (Mask + 2 Circular Subdial Metric Groups)
    // IMPORTANT: Never set show_level: showEdit on WATCHFACE_EDIT_GROUP!
    ui.createWidget(W.WATCHFACE_EDIT_MASK, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: 'editor/mask.png',
      show_level: showEdit,
    })

    const edDial = LAYOUT.editDial || { x: 152, y: 76, w: 176, h: 96 }
    const edSize = LAYOUT.editSlotSize || 116
    const edHalf = Math.floor(edSize / 2)
    const edTips = LAYOUT.editTips || { w: 236, h: 36 }
    const tipsCenterX = Math.round((480 - edTips.w) / 2)

    const dialGroup = ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
      edit_id: EDIT_DIAL_ID,
      x: edDial.x,
      y: edDial.y,
      w: edDial.w,
      h: edDial.h,
      select_image: 'editor/select_dial.png',
      un_select_image: 'editor/unselect_dial.png',
      default_type: DIAL_BASE + DEFAULT_DIAL_IDX,
      optional_types: DIAL_THEMES.map((t, idx) => ({
        type: DIAL_BASE + idx,
        preview: `editor/dial_${t.key}.png`,
        title_en: t.title_en,
        title_sc: t.title_sc,
        title_tc: t.title_tc,
      })),
      count: DIAL_THEMES.length,
      tips_BG: 'editor/tips.png',
      tips_x: tipsCenterX - edDial.x,
      tips_y: 236,
      tips_width: edTips.w,
      tips_margin: 6,
    })

    const slotGroups = subSpecs.map((sub, slotIdx) => {
      const base = SLOT_BASES[slotIdx]
      const slotX = sub.cx - edHalf
      const slotY = sub.cy - edHalf
      return ui.createWidget(W.WATCHFACE_EDIT_GROUP, {
        edit_id: EDIT_SLOT_IDS[slotIdx],
        x: slotX,
        y: slotY,
        w: edSize,
        h: edSize,
        select_image: 'editor/select_slot.png',
        un_select_image: 'editor/unselect_slot.png',
        default_type: base + DEFAULT_SLOT_IDXS[slotIdx],
        optional_types: DATA_FIELDS.map((f, idx) => ({
          type: base + idx,
          preview: `editor/field_${f.key}.png`,
          title_en: f.title_en,
          title_sc: f.title_sc,
          title_tc: f.title_tc,
        })),
        count: DATA_FIELDS.length,
        tips_BG: 'editor/tips.png',
        tips_x: tipsCenterX - slotX,
        tips_y: -(edTips.h + 26),
        tips_width: edTips.w,
        tips_margin: 6,
      })
    })

    const readConfig = () => {
      const di = readEditIndex(dialGroup, DIAL_BASE, DIAL_THEMES.length, DEFAULT_DIAL_IDX)
      return {
        dial: DIAL_THEMES[di] || DIAL_THEMES[DEFAULT_DIAL_IDX],
        slots: slotGroups.map((g, idx) => {
          const fi = readEditIndex(g, SLOT_BASES[idx], DATA_FIELDS.length, DEFAULT_SLOT_IDXS[idx])
          return DATA_FIELDS[fi] || DATA_FIELDS[DEFAULT_SLOT_IDXS[idx]]
        }),
      }
    }

    let cfg = readConfig()

    // 2. Dial Backgrounds (Configurable 6-Colorway Carrera Glassbox + Minimal 5-Min Lines AOD)
    const bgWidget = ui.createWidget(W.IMG, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: `bg_${cfg.dial.key}.png`,
      show_level: showNormal,
    })

    ui.createWidget(W.IMG, {
      x: 0,
      y: 0,
      w: 480,
      h: 480,
      src: 'aod_bg.png',
      show_level: showAod,
    })

    // 3. Left & Right Configurable Azurage Subdials (Default: HRV & RHR)
    const slotH = GLYPH_METRICS.slot_h || 34
    const slotViews = subSpecs.map((sub, slotIdx) => {
      const initField = cfg.slots[slotIdx]
      const valY = sub.cy - 14

      const labelWidget = ui.createWidget(W.IMG, {
        x: sub.cx - 39,
        y: sub.cy - 36,
        w: 78,
        h: 18,
        src: `slot_labels/${initField.key}.png`,
        show_level: showNormal,
      })

      const unitWidget = ui.createWidget(W.IMG, {
        x: sub.cx - 26,
        y: sub.cy + 24,
        w: 52,
        h: 16,
        src: `slot_labels/${initField.key}_unit.png`,
        show_level: showNormal,
      })

      // System-backed TEXT_IMG widgets for HRV, BioCharge, PAI
      const sysWidgets = {}
      Object.keys(SYSTEM_FIELD_DT).forEach((fkey) => {
        const dt = resolveDataType(SYSTEM_FIELD_DT[fkey])
        if (dt !== undefined) {
          const w = ui.createWidget(W.TEXT_IMG, {
            x: sub.cx - 43,
            y: valY,
            w: 86,
            h: slotH + 2,
            font_array: DATA_FONT_SLOT,
            invalid_image: 'data/slot/invalid.png',
            align_h: ALIGN.CENTER_H,
            h_space: 0,
            type: dt,
            show_level: showNormal,
          })
          w.setProperty(PROP.VISIBLE, false)
          sysWidgets[fkey] = w
        }
      })

      // Custom sprite digits for RHR, HR, Steps, Kcal, Dist, SpO2, Alti
      const customSprites = Array.from({ length: 5 }, () =>
        ui.createWidget(W.IMG, {
          x: sub.cx - 14,
          y: valY,
          w: 28,
          h: slotH,
          src: 'data/slot/0.png',
          show_level: showNormal,
        }),
      )
      customSprites.forEach((sp) => sp.setProperty(PROP.VISIBLE, false))

      const initClickDt = resolveDataType(SLOT_CLICK_DT[initField.key])
      const clickWidget = ui.createWidget(W.IMG_CLICK, {
        x: sub.cx - sub.r,
        y: sub.cy - sub.r,
        w: sub.r * 2,
        h: sub.r * 2,
        src: '',
        type: initClickDt !== undefined ? initClickDt : resolveDataType('HEART') || 1,
        show_level: showNormal,
      })

      return { sub, valY, labelWidget, unitWidget, sysWidgets, customSprites, clickWidget }
    })

    // 4. Bottom 6 O'Clock Battery Subdial (Analog Chronograph Needle + Digital %)
    const battNeedleWidget = ui.createWidget(W.IMG, {
      x: battSub.cx - 54,
      y: battSub.cy - 54,
      w: 108,
      h: 108,
      src: 'batt_needle/17.png',
      show_level: showNormal,
    })

    const battH = GLYPH_METRICS.batt_h || 24
    const battValY = battSub.cy + 12
    const battSprites = Array.from({ length: 4 }, () =>
      ui.createWidget(W.IMG, {
        x: battSub.cx - 14,
        y: battValY,
        w: 24,
        h: battH,
        src: 'data/batt/0.png',
        show_level: showNormal,
      }),
    )

    const battClickDt = resolveDataType('BATTERY')
    if (battClickDt !== undefined) {
      ui.createWidget(W.IMG_CLICK, {
        x: battSub.cx - battSub.r,
        y: battSub.cy - battSub.r,
        w: battSub.r * 2,
        h: battSub.r * 2,
        src: '',
        type: battClickDt,
        show_level: showNormal,
      })
    }

    // 5. Analog Clock Hands (Normal: Hour + Minute + Sweep Second + Pinion Cap)
    ui.createWidget(W.TIME_POINTER, {
      hour_centerX: 240,
      hour_centerY: 240,
      hour_posX: 12,
      hour_posY: 138,
      hour_path: 'hands/hour.png',
      minute_centerX: 240,
      minute_centerY: 240,
      minute_posX: 10,
      minute_posY: 196,
      minute_path: 'hands/minute.png',
      second_centerX: 240,
      second_centerY: 240,
      second_posX: 7,
      second_posY: 212,
      second_path: 'hands/second.png',
      second_cover_path: 'hands/cap.png',
      second_cover_x: 227,
      second_cover_y: 227,
      show_level: showNormal,
    })

    // 6. AOD Clock Hands (Hour + Minute ONLY — Zero Jump, Low OPR)
    ui.createWidget(W.TIME_POINTER, {
      hour_centerX: 240,
      hour_centerY: 240,
      hour_posX: 12,
      hour_posY: 138,
      hour_path: 'hands/aod_hour.png',
      minute_centerX: 240,
      minute_centerY: 240,
      minute_posX: 10,
      minute_posY: 196,
      minute_path: 'hands/aod_minute.png',
      minute_cover_path: 'hands/aod_cap.png',
      minute_cover_x: 230,
      minute_cover_y: 230,
      show_level: showAod,
    })

    // 7. Hardware Sensors
    const hrSensor = safeCreateSensor(sensor.HeartRate)
    const stepSensor = safeCreateSensor(sensor.Step)
    const calSensor = safeCreateSensor(sensor.Calorie)
    const distSensor = safeCreateSensor(sensor.Distance)
    const battSensor = safeCreateSensor(sensor.Battery)
    const spo2Sensor = safeCreateSensor(sensor.BloodOxygen)
    const baroSensor = safeCreateSensor(sensor.Barometer)

    const formatSlotValue = (key) => {
      try {
        if (key === 'rhr') {
          const v = hrSensor && typeof hrSensor.getResting === 'function' ? hrSensor.getResting() : 0
          return v > 0 ? String(Math.round(v)) : '--'
        }
        if (key === 'hr') {
          let v = hrSensor && typeof hrSensor.getCurrent === 'function' ? hrSensor.getCurrent() : 0
          if (!(v > 0) && hrSensor && typeof hrSensor.getLast === 'function') {
            v = hrSensor.getLast()
          }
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
          return v > 0 ? String(Math.round(v)) : '--'
        }
        if (key === 'alti') {
          const v = baroSensor && typeof baroSensor.getAltitude === 'function' ? baroSensor.getAltitude() : null
          return typeof v === 'number' && !isNaN(v) ? String(Math.round(v)) : '--'
        }
      } catch (_e) {}
      return '--'
    }

    const updateSlots = () => {
      slotViews.forEach((view, idx) => {
        const field = cfg.slots[idx]
        view.labelWidget.setProperty(PROP.MORE, {
          x: view.sub.cx - 39,
          y: view.sub.cy - 36,
          w: 78,
          h: 18,
          src: `slot_labels/${field.key}.png`,
        })
        view.unitWidget.setProperty(PROP.MORE, {
          x: view.sub.cx - 26,
          y: view.sub.cy + 24,
          w: 52,
          h: 16,
          src: `slot_labels/${field.key}_unit.png`,
        })

        const isSys = Boolean(SYSTEM_FIELD_DT[field.key] && view.sysWidgets[field.key])
        Object.keys(view.sysWidgets).forEach((k) => {
          view.sysWidgets[k].setProperty(PROP.VISIBLE, isSys && k === field.key)
        })

        if (isSys) {
          view.customSprites.forEach((sp) => sp.setProperty(PROP.VISIBLE, false))
        } else {
          const valStr = formatSlotValue(field.key)
          renderSpriteText(view.customSprites, valStr, 'data/slot', GLYPH_METRICS.slot, view.sub.cx, view.valY, 0)
        }

        const clickDt = resolveDataType(SLOT_CLICK_DT[field.key])
        if (clickDt !== undefined) {
          view.clickWidget.setProperty(PROP.MORE, {
            x: view.sub.cx - view.sub.r,
            y: view.sub.cy - view.sub.r,
            w: view.sub.r * 2,
            h: view.sub.r * 2,
            src: '',
            type: clickDt,
          })
        }
      })
    }

    const updateBattery = () => {
      let pct = 0
      try {
        pct = battSensor ? battSensor.getCurrent() : 0
      } catch (_e) {}
      pct = Math.max(0, Math.min(100, Math.round(pct)))
      const stepIdx = Math.max(0, Math.min(20, Math.round(pct / 5)))
      battNeedleWidget.setProperty(PROP.MORE, {
        x: battSub.cx - 54,
        y: battSub.cy - 54,
        w: 108,
        h: 108,
        src: `batt_needle/${stepIdx}.png`,
      })
      renderSpriteText(battSprites, `${pct}%`, 'data/batt', GLYPH_METRICS.batt, battSub.cx, battValY, 0)
    }

    const refreshAll = () => {
      cfg = readConfig()
      bgWidget.setProperty(PROP.MORE, {
        x: 0,
        y: 0,
        w: 480,
        h: 480,
        src: `bg_${cfg.dial.key}.png`,
      })
      updateSlots()
      updateBattery()
    }

    // 8. Register Sensor Listeners with Clean Teardown
    const bindListener = (s, onMethod, offMethod, cb) => {
      if (s && typeof s[onMethod] === 'function') {
        try {
          s[onMethod](cb)
          this._cleanups.push(() => {
            try {
              if (typeof s[offMethod] === 'function') s[offMethod](cb)
            } catch (_e) {}
          })
        } catch (_e) {}
      }
    }

    const onSlotChange = () => updateSlots()
    const onBattChange = () => updateBattery()

    bindListener(hrSensor, 'onCurrentChange', 'offCurrentChange', onSlotChange)
    bindListener(hrSensor, 'onRestingChange', 'offRestingChange', onSlotChange)
    bindListener(stepSensor, 'onChange', 'offChange', onSlotChange)
    bindListener(calSensor, 'onChange', 'offChange', onSlotChange)
    bindListener(distSensor, 'onChange', 'offChange', onSlotChange)
    bindListener(spo2Sensor, 'onChange', 'offChange', onSlotChange)
    bindListener(baroSensor, 'onChange', 'offChange', onSlotChange)
    bindListener(battSensor, 'onChange', 'offChange', onBattChange)

    // 9. WIDGET_DELEGATE to Refresh on Wake & Post-Editor Exit
    ui.createWidget(W.WIDGET_DELEGATE, {
      resume_call: () => {
        refreshAll()
      },
      pause_call: () => {},
    })

    // Initial render
    refreshAll()
  },

  onDestroy() {
    if (Array.isArray(this._cleanups)) {
      this._cleanups.forEach((fn) => fn())
      this._cleanups = []
    }
  },
})
