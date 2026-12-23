#!/usr/bin/env python3
"""
High-detail procedural horological asset generator for TAG Heuer Carrera Glassbox (480x480).
Generates 6 official TAG Heuer Carrera Chronograph Glassbox colorways:
  1. Signature Blue (41mm / 39mm CBS2212) — default
  2. Black Motorsport (41mm Black & Red accents)
  3. Teal Green (41mm Teal / Dato Green)
  4. Silver Panda (39mm CBS2216 — silver sunburst dial + black azurage subdials)
  5. Smoky Purple (39mm CBS2219 — fume plum-purple sunburst + black azurage subdials)
  6. 18K Gold (39mm CBS2240 — champagne gold sunburst + black azurage subdials)
"""

import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets", "rocky")
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")
WF_DIR = os.path.join(BASE_DIR, "watchface")
LOGO_PATH = os.path.join(SCRIPTS_DIR, "tag_logo.png")

SIZE = 480
CX, CY = 240, 240
SAFE_R = 238  # 2px perimeter safe margin

# Subdial geometry (480x480)
LEFT_SUB = (140, 244, 55)    # (cx, cy, radius) -> Metric 1 (default HRV)
RIGHT_SUB = (340, 244, 55)   # (cx, cy, radius) -> Metric 2 (default RHR)
BATT_SUB = (240, 342, 53)    # (cx, cy, radius) -> Battery

DIAL_THEMES = [
    {
        "key": "blue",
        "title_en": "Dial: Signature Blue",
        "title_sc": "表盘: 经典蓝",
        "title_tc": "錶盤: 經典藍",
        "swatch": (22, 74, 140),
        "main_base": (6.0, 22.0, 54.0),
        "main_gain": (38.0, 82.0, 118.0),
        "main_spec": (12.0, 22.0, 24.0),
        "track_base": (8.0, 28.0, 64.0),
        "track_gain": (28.0, 68.0, 108.0),
        "tachy_base": (7.0, 24.0, 56.0),
        "tachy_gain": (24.0, 58.0, 96.0),
        "sub_base": (4.0, 18.0, 46.0),
        "sub_gain": (26.0, 64.0, 102.0),
        "ring_base": (155.0, 175.0, 205.0),
        "ring_gain": (85.0, 70.0, 50.0),
        "fume": False,
        "light_dial": False,
        "red_track_accent": False,
        "gold_trim": False,
        "carrera_col": (242, 246, 252, 255),
        "tachy_col": (238, 244, 252, 250),
        "tick_maj_col": (246, 250, 255, 255),
        "tick_min_col": (206, 220, 238, 205),
    },
    {
        "key": "black",
        "title_en": "Dial: Black Motorsport",
        "title_sc": "表盘: 竞速黑红",
        "title_tc": "錶盤: 競速黑紅",
        "swatch": (24, 26, 30),
        "main_base": (10.0, 11.0, 14.0),
        "main_gain": (32.0, 34.0, 38.0),
        "main_spec": (16.0, 16.0, 18.0),
        "track_base": (12.0, 13.0, 16.0),
        "track_gain": (26.0, 28.0, 32.0),
        "tachy_base": (9.0, 10.0, 12.0),
        "tachy_gain": (22.0, 24.0, 28.0),
        "sub_base": (6.0, 7.0, 9.0),
        "sub_gain": (24.0, 26.0, 30.0),
        "ring_base": (165.0, 170.0, 178.0),
        "ring_gain": (75.0, 72.0, 68.0),
        "fume": False,
        "light_dial": False,
        "red_track_accent": True,
        "gold_trim": False,
        "carrera_col": (244, 246, 250, 255),
        "tachy_col": (240, 242, 246, 250),
        "tick_maj_col": (248, 250, 252, 255),
        "tick_min_col": (196, 200, 208, 205),
    },
    {
        "key": "teal",
        "title_en": "Dial: Teal Green",
        "title_sc": "表盘: 墨绿青",
        "title_tc": "錶盤: 墨綠青",
        "swatch": (14, 96, 88),
        "main_base": (4.0, 32.0, 30.0),
        "main_gain": (22.0, 88.0, 82.0),
        "main_spec": (14.0, 28.0, 26.0),
        "track_base": (6.0, 38.0, 36.0),
        "track_gain": (20.0, 74.0, 68.0),
        "tachy_base": (5.0, 32.0, 30.0),
        "tachy_gain": (16.0, 62.0, 58.0),
        "sub_base": (3.0, 24.0, 23.0),
        "sub_gain": (18.0, 66.0, 62.0),
        "ring_base": (162.0, 192.0, 188.0),
        "ring_gain": (78.0, 58.0, 60.0),
        "fume": False,
        "light_dial": False,
        "red_track_accent": False,
        "gold_trim": False,
        "carrera_col": (240, 248, 246, 255),
        "tachy_col": (236, 246, 244, 250),
        "tick_maj_col": (244, 252, 250, 255),
        "tick_min_col": (196, 224, 220, 205),
    },
    {
        "key": "panda",
        "title_en": "Dial: Silver Panda",
        "title_sc": "表盘: 银盘熊猫",
        "title_tc": "錶盤: 銀盤熊貓",
        "swatch": (212, 218, 226),
        "main_base": (152.0, 158.0, 166.0),
        "main_gain": (74.0, 74.0, 72.0),
        "main_spec": (24.0, 24.0, 22.0),
        "track_base": (14.0, 16.0, 20.0),
        "track_gain": (32.0, 34.0, 38.0),
        "tachy_base": (10.0, 12.0, 15.0),
        "tachy_gain": (26.0, 28.0, 32.0),
        "sub_base": (8.0, 9.0, 12.0),
        "sub_gain": (26.0, 28.0, 32.0),
        "ring_base": (145.0, 150.0, 158.0),
        "ring_gain": (90.0, 88.0, 84.0),
        "fume": False,
        "light_dial": True,
        "red_track_accent": True,
        "gold_trim": False,
        "carrera_col": (24, 28, 34, 255),
        "tachy_col": (242, 244, 248, 250),
        "tick_maj_col": (246, 248, 252, 255),
        "tick_min_col": (198, 204, 212, 205),
    },
    {
        "key": "purple",
        "title_en": "Dial: Smoky Purple",
        "title_sc": "表盘: 烟熏紫",
        "title_tc": "錶盤: 煙燻紫",
        "swatch": (108, 46, 126),
        "main_base": (14.0, 6.0, 20.0),
        "main_gain": (92.0, 42.0, 108.0),
        "main_spec": (26.0, 14.0, 30.0),
        "track_base": (14.0, 8.0, 18.0),
        "track_gain": (28.0, 16.0, 34.0),
        "tachy_base": (10.0, 6.0, 14.0),
        "tachy_gain": (22.0, 14.0, 28.0),
        "sub_base": (7.0, 5.0, 10.0),
        "sub_gain": (26.0, 20.0, 32.0),
        "ring_base": (182.0, 168.0, 192.0),
        "ring_gain": (68.0, 72.0, 58.0),
        "fume": True,
        "light_dial": False,
        "red_track_accent": False,
        "gold_trim": False,
        "carrera_col": (244, 240, 248, 255),
        "tachy_col": (240, 236, 246, 250),
        "tick_maj_col": (246, 242, 252, 255),
        "tick_min_col": (208, 196, 220, 205),
    },
    {
        "key": "gold",
        "title_en": "Dial: 18K Gold",
        "title_sc": "表盘: 18K黄金",
        "title_tc": "錶盤: 18K黃金",
        "swatch": (198, 166, 98),
        "main_base": (118.0, 94.0, 50.0),
        "main_gain": (96.0, 82.0, 48.0),
        "main_spec": (28.0, 24.0, 14.0),
        "track_base": (18.0, 15.0, 10.0),
        "track_gain": (38.0, 32.0, 20.0),
        "tachy_base": (14.0, 12.0, 8.0),
        "tachy_gain": (30.0, 26.0, 16.0),
        "sub_base": (9.0, 8.0, 7.0),
        "sub_gain": (28.0, 25.0, 20.0),
        "ring_base": (196.0, 168.0, 102.0),
        "ring_gain": (52.0, 56.0, 44.0),
        "fume": False,
        "light_dial": True,
        "red_track_accent": False,
        "gold_trim": True,
        "carrera_col": (28, 22, 12, 255),
        "tachy_col": (236, 214, 162, 250),
        "tick_maj_col": (244, 224, 174, 255),
        "tick_min_col": (204, 184, 138, 205),
    },
    {
        "key": "skipper",
        "title_en": "Dial: Skipper Regatta",
        "title_sc": "表盘: 帆船蓝",
        "title_tc": "錶盤: 帆船藍",
        "swatch": (16, 68, 128),
        "main_base": (5.0, 24.0, 58.0),
        "main_gain": (28.0, 74.0, 118.0),
        "main_spec": (12.0, 22.0, 28.0),
        "track_base": (7.0, 30.0, 68.0),
        "track_gain": (24.0, 62.0, 104.0),
        "tachy_base": (6.0, 26.0, 60.0),
        "tachy_gain": (20.0, 54.0, 92.0),
        "sub_base": (4.0, 20.0, 48.0),
        "sub_gain": (22.0, 58.0, 96.0),
        "ring_base": (165.0, 185.0, 210.0),
        "ring_gain": (80.0, 65.0, 45.0),
        "fume": False,
        "light_dial": False,
        "red_track_accent": False,
        "orange_accent": True,
        "skipper_regatta": True,
        "gold_trim": False,
        "carrera_col": (242, 246, 252, 255),
        "tachy_col": (238, 244, 252, 250),
        "tick_maj_col": (246, 250, 255, 255),
        "tick_min_col": (206, 220, 238, 205),
    },
    {
        "key": "ice",
        "title_en": "Dial: Glacier Ice",
        "title_sc": "表盘: 冰川蓝",
        "title_tc": "錶盤: 冰川藍",
        "swatch": (152, 198, 224),
        "main_base": (106.0, 152.0, 182.0),
        "main_gain": (84.0, 74.0, 64.0),
        "main_spec": (30.0, 26.0, 22.0),
        "track_base": (14.0, 20.0, 28.0),
        "track_gain": (30.0, 40.0, 52.0),
        "tachy_base": (10.0, 15.0, 22.0),
        "tachy_gain": (24.0, 32.0, 42.0),
        "sub_base": (8.0, 11.0, 16.0),
        "sub_gain": (26.0, 30.0, 38.0),
        "ring_base": (165.0, 195.0, 218.0),
        "ring_gain": (75.0, 55.0, 36.0),
        "fume": False,
        "light_dial": True,
        "red_track_accent": False,
        "gold_trim": False,
        "carrera_col": (16, 26, 38, 255),
        "tachy_col": (236, 246, 254, 250),
        "tick_maj_col": (244, 250, 255, 255),
        "tick_min_col": (194, 214, 230, 205),
    },
    {
        "key": "sand",
        "title_en": "Dial: Taupe Sand",
        "title_sc": "表盘: 暖沙棕",
        "title_tc": "錶盤: 暖沙棕",
        "swatch": (176, 156, 132),
        "main_base": (124.0, 108.0, 90.0),
        "main_gain": (76.0, 68.0, 58.0),
        "main_spec": (24.0, 20.0, 16.0),
        "track_base": (26.0, 20.0, 16.0),
        "track_gain": (40.0, 32.0, 26.0),
        "tachy_base": (20.0, 15.0, 12.0),
        "tachy_gain": (32.0, 26.0, 20.0),
        "sub_base": (18.0, 13.0, 10.0),
        "sub_gain": (34.0, 26.0, 20.0),
        "ring_base": (192.0, 174.0, 152.0),
        "ring_gain": (54.0, 54.0, 50.0),
        "fume": False,
        "light_dial": True,
        "red_track_accent": False,
        "gold_trim": False,
        "carrera_col": (30, 22, 16, 255),
        "tachy_col": (240, 232, 222, 250),
        "tick_maj_col": (246, 240, 232, 255),
        "tick_min_col": (204, 192, 178, 205),
    },
    {
        "key": "orange",
        "title_en": "Dial: Porsche Orange",
        "title_sc": "表盘: 竞速黑橙",
        "title_tc": "錶盤: 競速黑橙",
        "swatch": (236, 108, 24),
        "main_base": (12.0, 13.0, 16.0),
        "main_gain": (30.0, 32.0, 36.0),
        "main_spec": (16.0, 16.0, 18.0),
        "track_base": (14.0, 15.0, 18.0),
        "track_gain": (26.0, 28.0, 32.0),
        "tachy_base": (10.0, 11.0, 14.0),
        "tachy_gain": (22.0, 24.0, 28.0),
        "sub_base": (7.0, 8.0, 10.0),
        "sub_gain": (24.0, 26.0, 30.0),
        "ring_base": (228.0, 104.0, 24.0),
        "ring_gain": (27.0, 48.0, 26.0),
        "fume": False,
        "light_dial": False,
        "red_track_accent": False,
        "orange_accent": True,
        "orange_track_ring": True,
        "gold_trim": False,
        "carrera_col": (246, 248, 252, 255),
        "tachy_col": (244, 246, 250, 250),
        "tick_maj_col": (248, 250, 252, 255),
        "tick_min_col": (196, 200, 208, 205),
    },
]

DATA_FIELDS = [
    {"key": "hrv",   "label": "HRV",    "unit": "ms",  "title_en": "HRV",           "title_sc": "HRV",    "title_tc": "HRV",    "sample": "68"},
    {"key": "rhr",   "label": "RHR",    "unit": "bpm", "title_en": "Resting HR",    "title_sc": "静息心率", "title_tc": "靜息心率", "sample": "54"},
    {"key": "hr",    "label": "HR",     "unit": "bpm", "title_en": "Heart Rate",    "title_sc": "心率",   "title_tc": "心率",   "sample": "72"},
    {"key": "bio",   "label": "ENERGY", "unit": "",    "title_en": "BioCharge",     "title_sc": "身体电量", "title_tc": "身體電量", "sample": "84"},
    {"key": "pai",   "label": "PAI",    "unit": "",    "title_en": "PAI",           "title_sc": "PAI",    "title_tc": "PAI",    "sample": "112"},
    {"key": "steps", "label": "STEPS",  "unit": "",    "title_en": "Steps",         "title_sc": "步数",   "title_tc": "步數",   "sample": "8.4k"},
    {"key": "cal",   "label": "KCAL",   "unit": "",    "title_en": "Calories",      "title_sc": "热量",   "title_tc": "熱量",   "sample": "620"},
    {"key": "dist",  "label": "DIST",   "unit": "km",  "title_en": "Distance",      "title_sc": "距离",   "title_tc": "距離",   "sample": "6.2"},
    {"key": "spo2",  "label": "SPO2",   "unit": "%",   "title_en": "Blood Oxygen",  "title_sc": "血氧",   "title_tc": "血氧",   "sample": "98"},
    {"key": "alti",  "label": "ALTI",   "unit": "m",   "title_en": "Altitude",      "title_sc": "海拔",   "title_tc": "海拔",   "sample": "412"},
]


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def load_font(candidates, size):
    for name in candidates:
        p = os.path.join(r"C:\Windows\Fonts", name)
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


FONT_GEO_BOLD = ["GOTHICB.TTF", "bahnschrift.ttf", "segoeuib.ttf", "arialbd.ttf"]
FONT_DIN = ["bahnschrift.ttf", "ARIALNB.TTF", "segoeuib.ttf", "arialbd.ttf"]


def apply_circle_mask(img, radius=SAFE_R):
    """Apply smooth anti-aliased circular alpha mask with zero leakage outside radius+0.5."""
    w, h = img.size
    scale = 4
    mask_hi = Image.new("L", (w * scale, h * scale), 0)
    d = ImageDraw.Draw(mask_hi)
    cx, cy = w * scale / 2.0, h * scale / 2.0
    r = radius * scale
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    mask = mask_hi.resize((w, h), Image.Resampling.BILINEAR)
    yy, xx = np.mgrid[0:h, 0:w]
    m_arr = np.array(mask)
    m_arr[((xx - w / 2.0) ** 2 + (yy - h / 2.0) ** 2) > ((radius + 0.5) ** 2)] = 0
    mask = Image.fromarray(m_arr, mode="L")
    rgba = img.convert("RGBA")
    r_ch, g_ch, b_ch, a_ch = rgba.split()
    new_a = ImageChops.multiply(a_ch, mask)
    return Image.merge("RGBA", (r_ch, g_ch, b_ch, new_a))


def precompute_dial_geometry(size_hi, scale):
    """Precompute shared radial/angular NumPy grids once for fast multi-theme rendering."""
    cx = cy = size_hi / 2.0
    y, x = np.mgrid[0:size_hi, 0:size_hi].astype(np.float32)
    dx = (x - cx) / scale
    dy = (y - cy) / scale
    r = np.sqrt(dx * dx + dy * dy)
    theta = np.arctan2(dy, dx)

    sun_angle = theta - math.radians(-115.0)
    lobe1 = np.power(np.cos(2.0 * sun_angle) * 0.5 + 0.5, 1.8)
    lobe2 = np.power(np.cos(4.0 * sun_angle + 0.5) * 0.5 + 0.5, 2.2) * 0.25

    rng = np.random.default_rng(42)
    ang_bins = 2400
    streak_lut = rng.normal(0.0, 1.0, ang_bins).astype(np.float32)
    kernel = np.array([0.15, 0.25, 0.20, 0.25, 0.15], dtype=np.float32)
    streak_lut = np.convolve(np.tile(streak_lut, 3), kernel, mode="same")[ang_bins:2 * ang_bins]
    ang_idx = ((theta + math.pi) / (2.0 * math.pi) * ang_bins).astype(np.int32) % ang_bins
    brush = streak_lut[ang_idx] * 0.045

    dir_light = np.clip((-dx * 0.65 - dy * 0.76) / 240.0, -1.0, 1.0)
    main_vig = np.clip(1.0 - np.power(r / 195.0, 2.6) * 0.36, 0.58, 1.0)
    fume_vig = np.clip(1.0 - np.power(r / 186.0, 2.0) * 0.88, 0.08, 1.0)

    in_track = (r >= 186.0) & (r < 209.5)
    t_track = np.clip((r - 186.0) / 23.5, 0.0, 1.0)
    inner_step = np.exp(-np.power((r - 186.8) / 1.1, 2.0)) * 0.38
    curve_shade = np.clip(0.62 + 0.42 * np.sin(t_track * math.pi * 0.85) + 0.18 * dir_light + 0.22 * lobe1 - inner_step, 0.25, 1.25)

    in_tachy = r >= 209.5
    t_tachy = np.clip((r - 209.5) / 28.5, 0.0, 1.0)
    ridge = np.exp(-np.power((r - 210.0) / 1.3, 2.0)) * 0.32
    dome_drop = 1.0 - 0.34 * np.power(t_tachy, 1.8)
    tachy_shade = np.clip((0.56 + 0.22 * dir_light + 0.20 * lobe1) * dome_drop + ridge, 0.22, 1.25)

    glass_rim = np.exp(-np.power((r - 236.2) / 1.6, 2.0))
    glass_spec = np.clip(0.32 + 0.45 * np.power(np.clip(dir_light, 0, 1), 1.3) + 0.22 * np.power(np.clip(-dir_light, 0, 1), 2.0), 0, 1)

    sub_data = []
    for (scx, scy, sr) in [LEFT_SUB, RIGHT_SUB, BATT_SUB]:
        sdx = (x / scale) - scx
        sdy = (y / scale) - scy
        sdist = np.sqrt(sdx * sdx + sdy * sdy)
        stheta = np.arctan2(sdy, sdx)
        in_sub = sdist <= sr
        grooves = np.sin(sdist * (2.0 * math.pi / 2.1)) * 0.5 + 0.5
        s_lobe = np.power(np.cos(2.0 * (stheta - math.radians(-115.0))) * 0.5 + 0.5, 1.5)
        s_dir = np.clip((-sdx * 0.65 - sdy * 0.76) / sr, -1.0, 1.0)
        edge_t = np.clip((sdist - (sr - 5.5)) / 5.5, 0.0, 1.0)
        recess_shadow = np.where(s_dir > 0, edge_t * s_dir * 0.52, 0.0)
        recess_catch = np.where(s_dir < 0, edge_t * (-s_dir) * 0.35, 0.0)
        sub_val = np.clip(0.20 + 0.32 * s_lobe + 0.22 * grooves + 0.08 * s_dir - recess_shadow + recess_catch, 0.05, 1.0)
        ring_mask = np.exp(-np.power((sdist - (sr + 0.5)) / 0.85, 2.0))
        ring_bright = np.clip(0.55 + 0.45 * (-s_dir), 0.25, 1.0)
        sub_data.append((in_sub, sub_val, ring_mask, ring_bright, stheta))

    return {
        "r": r,
        "lobe1": lobe1,
        "lobe2": lobe2,
        "brush": brush,
        "dir_light": dir_light,
        "main_vig": main_vig,
        "fume_vig": fume_vig,
        "in_track": in_track,
        "curve_shade": curve_shade,
        "in_tachy": in_tachy,
        "tachy_shade": tachy_shade,
        "glass_rim": glass_rim,
        "glass_spec": glass_spec,
        "sub_data": sub_data,
    }


def make_sunburst_dial_base(size_hi, geom, theme):
    """Compose themed sunburst dial base from precomputed geometry."""
    vig = geom["fume_vig"] if theme["fume"] else geom["main_vig"]
    sun_intensity = np.clip(0.28 + 0.56 * geom["lobe1"] + 0.18 * geom["lobe2"] + 0.12 * geom["dir_light"] + geom["brush"], 0.0, 1.15) * vig
    spec_boost = np.power(np.clip(sun_intensity - 0.55, 0, 1), 1.5)

    mb, mg, ms = theme["main_base"], theme["main_gain"], theme["main_spec"]
    R = mb[0] + mg[0] * sun_intensity + ms[0] * spec_boost
    G = mb[1] + mg[1] * sun_intensity + ms[1] * spec_boost
    B = mb[2] + mg[2] * sun_intensity + ms[2] * spec_boost

    tb, tg = theme["track_base"], theme["track_gain"]
    R = np.where(geom["in_track"], tb[0] + tg[0] * geom["curve_shade"], R)
    G = np.where(geom["in_track"], tb[1] + tg[1] * geom["curve_shade"], G)
    B = np.where(geom["in_track"], tb[2] + tg[2] * geom["curve_shade"], B)

    # Optional motorsport red or orange accent ring along outer edge of chapter track (r ~ 208..210.5)
    if theme.get("red_track_accent"):
        red_ring = np.exp(-np.power((geom["r"] - 209.2) / 1.0, 2.0))
        R = R * (1.0 - red_ring * 0.85) + 225.0 * (red_ring * 0.85)
        G = G * (1.0 - red_ring * 0.85) + 36.0 * (red_ring * 0.85)
        B = B * (1.0 - red_ring * 0.85) + 36.0 * (red_ring * 0.85)
    elif theme.get("orange_track_ring"):
        org_ring = np.exp(-np.power((geom["r"] - 209.2) / 1.1, 2.0))
        R = R * (1.0 - org_ring * 0.88) + 245.0 * (org_ring * 0.88)
        G = G * (1.0 - org_ring * 0.88) + 112.0 * (org_ring * 0.88)
        B = B * (1.0 - org_ring * 0.88) + 24.0 * (org_ring * 0.88)

    tab, tag = theme["tachy_base"], theme["tachy_gain"]
    R = np.where(geom["in_tachy"], tab[0] + tag[0] * geom["tachy_shade"], R)
    G = np.where(geom["in_tachy"], tab[1] + tag[1] * geom["tachy_shade"], G)
    B = np.where(geom["in_tachy"], tab[2] + tag[2] * geom["tachy_shade"], B)

    # Sapphire Glassbox rim reflection
    gl = geom["glass_rim"] * geom["glass_spec"]
    if theme["gold_trim"]:
        R = R + gl * 120.0
        G = G + gl * 104.0
        B = B + gl * 66.0
    else:
        R = R + gl * 95.0
        G = G + gl * 112.0
        B = B + gl * 134.0

    # 3 Recessed Azurage Subdials
    sb, sg = theme["sub_base"], theme["sub_gain"]
    rb, rg = theme["ring_base"], theme["ring_gain"]
    for sub_idx, (in_sub, sub_val, ring_mask, ring_bright, stheta) in enumerate(geom["sub_data"]):
        if theme.get("skipper_regatta") and sub_idx == 0:
            # Left subdial: signature Skipper Intrepid Teal
            R = np.where(in_sub, 4.0 + 24.0 * sub_val, R)
            G = np.where(in_sub, 42.0 + 88.0 * sub_val, G)
            B = np.where(in_sub, 40.0 + 82.0 * sub_val, B)
        elif theme.get("skipper_regatta") and sub_idx == 1:
            # Right subdial: signature Skipper 3-sector Regatta (Teal 0-120 deg, Lagoon Green 120-240 deg, Regatta Orange 240-360 deg)
            sdeg = (np.degrees(stheta) + 90.0) % 360.0
            s_teal = in_sub & (sdeg < 120.0)
            s_green = in_sub & (sdeg >= 120.0) & (sdeg < 240.0)
            s_org = in_sub & (sdeg >= 240.0)
            R = np.where(s_teal, 6.0 + 24.0 * sub_val, R)
            G = np.where(s_teal, 48.0 + 88.0 * sub_val, G)
            B = np.where(s_teal, 50.0 + 84.0 * sub_val, B)
            R = np.where(s_green, 12.0 + 36.0 * sub_val, R)
            G = np.where(s_green, 56.0 + 92.0 * sub_val, G)
            B = np.where(s_green, 28.0 + 54.0 * sub_val, B)
            R = np.where(s_org, 138.0 + 82.0 * sub_val, R)
            G = np.where(s_org, 44.0 + 48.0 * sub_val, G)
            B = np.where(s_org, 12.0 + 18.0 * sub_val, B)
        else:
            R = np.where(in_sub, sb[0] + sg[0] * sub_val, R)
            G = np.where(in_sub, sb[1] + sg[1] * sub_val, G)
            B = np.where(in_sub, sb[2] + sg[2] * sub_val, B)

        R = R * (1.0 - ring_mask * 0.75) + (rb[0] + rg[0] * ring_bright) * (ring_mask * 0.75)
        G = G * (1.0 - ring_mask * 0.75) + (rb[1] + rg[1] * ring_bright) * (ring_mask * 0.75)
        B = B * (1.0 - ring_mask * 0.75) + (rb[2] + rg[2] * ring_bright) * (ring_mask * 0.75)

    rgb = np.stack([
        np.clip(R, 0, 255).astype(np.uint8),
        np.clip(G, 0, 255).astype(np.uint8),
        np.clip(B, 0, 255).astype(np.uint8),
        np.full((size_hi, size_hi), 255, dtype=np.uint8),
    ], axis=-1)
    return Image.fromarray(rgb, mode="RGBA")


def draw_rotated_text(base_img, text, font, cx, cy, radius, angle_deg, fill=(242, 246, 252, 255), flip_bottom=True):
    tmp_size = 240
    tmp = Image.new("RGBA", (tmp_size, tmp_size), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    bbox = td.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (tmp_size - tw) / 2.0 - bbox[0]
    ty = (tmp_size - th) / 2.0 - bbox[1]
    td.text((tx + 1, ty + 2), text, font=font, fill=(4, 8, 16, 150))
    td.text((tx, ty), text, font=font, fill=fill)

    rot_angle = -angle_deg
    if flip_bottom and (95.0 < (angle_deg % 360.0) < 265.0):
        rot_angle += 180.0
    rotated = tmp.rotate(rot_angle, resample=Image.Resampling.BICUBIC, expand=False)

    rad = math.radians(angle_deg - 90.0)
    px = cx + radius * math.cos(rad)
    py = cy + radius * math.sin(rad)
    base_img.alpha_composite(rotated, (int(round(px - tmp_size / 2.0)), int(round(py - tmp_size / 2.0))))


def draw_faceted_baton(base_img, cx, cy, angle_deg, r_inner, r_outer, width, scale, double=False, gold=False, dark_outline=False):
    offsets = [-width * 0.64, width * 0.64] if double else [0.0]
    rad = math.radians(angle_deg - 90.0)
    ux, uy = math.cos(rad), math.sin(rad)
    vx, vy = -uy, ux

    def pt(r_val, t_val):
        return (
            cx + (r_val * ux + t_val * vx) * scale,
            cy + (r_val * uy + t_val * vy) * scale,
        )

    for off in offsets:
        hw = width * 0.5
        sh_layer = Image.new("RGBA", base_img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh_layer)
        sh_dx, sh_dy = 2.4 * scale, 2.8 * scale
        poly_sh = [
            (pt(r_inner, off - hw)[0] + sh_dx, pt(r_inner, off - hw)[1] + sh_dy),
            (pt(r_outer, off - hw)[0] + sh_dx, pt(r_outer, off - hw)[1] + sh_dy),
            (pt(r_outer, off + hw)[0] + sh_dx, pt(r_outer, off + hw)[1] + sh_dy),
            (pt(r_inner, off + hw)[0] + sh_dx, pt(r_inner, off + hw)[1] + sh_dy),
        ]
        sd.polygon(poly_sh, fill=(2, 8, 18, 145))
        sh_layer = sh_layer.filter(ImageFilter.GaussianBlur(radius=1.8 * scale))
        base_img.alpha_composite(sh_layer)

        d = ImageDraw.Draw(base_img)
        p_in_l = pt(r_inner, off - hw)
        p_out_l = pt(r_outer, off - hw)
        p_out_r = pt(r_outer, off + hw)
        p_in_r = pt(r_inner, off + hw)
        p_in_c = pt(r_inner + 2.4, off)
        p_out_c = pt(r_outer - 2.4, off)

        dot_side = vx * (-0.65) + vy * (-0.76)
        if gold:
            hi_c = (252, 232, 174, 255)
            lo_c = (132, 102, 46, 255)
            out_c = (64, 48, 22, 255)
            ridge_c = (232, 204, 134, 255)
            tip_in, tip_out = (188, 156, 88, 255), (242, 218, 156, 255)
        elif dark_outline:
            hi_c = (238, 242, 248, 255)
            lo_c = (68, 76, 88, 255)
            out_c = (26, 30, 38, 255)
            ridge_c = (196, 204, 216, 255)
            tip_in, tip_out = (142, 150, 162, 255), (206, 214, 224, 255)
        else:
            hi_c = (242, 247, 254, 255)
            lo_c = (98, 114, 134, 255)
            out_c = (42, 54, 70, 255)
            ridge_c = (218, 228, 240, 255)
            tip_in, tip_out = (175, 190, 208, 255), (215, 226, 240, 255)

        left_col = hi_c if dot_side <= 0 else lo_c
        right_col = lo_c if dot_side <= 0 else hi_c

        d.polygon([p_in_l, p_out_l, p_out_r, p_in_r], fill=out_c)
        d.polygon([p_in_l, p_out_l, p_out_c, p_in_c], fill=left_col)
        d.polygon([p_in_r, p_out_r, p_out_c, p_in_c], fill=right_col)
        d.polygon([p_in_l, p_in_r, p_in_c], fill=tip_in)
        d.polygon([p_out_l, p_out_r, p_out_c], fill=tip_out)

        rw = hw * 0.44
        d.polygon([
            pt(r_inner + 2.2, off - rw),
            pt(r_outer - 2.2, off - rw),
            pt(r_outer - 2.2, off + rw),
            pt(r_inner + 2.2, off + rw),
        ], fill=ridge_c)

        lw = hw * 0.18
        d.polygon([
            pt(r_inner + 4.0, off - lw),
            pt(r_outer - 4.0, off - lw),
            pt(r_outer - 4.0, off + lw),
            pt(r_inner + 4.0, off + lw),
        ], fill=(248, 252, 255, 255))


def draw_dial_details(img_hi, scale, theme):
    cx = cy = img_hi.size[0] / 2.0
    d = ImageDraw.Draw(img_hi)

    # 1. Tachymeter scale on outer flange (bold & wrist-legible 14.8px!)
    tachy_font = load_font(FONT_DIN, int(14.8 * scale))
    tachy_marks = [
        (60, 0.0), (500, 43.2), (400, 54.0), (300, 72.0), (240, 90.0),
        (200, 108.0), (170, 127.06), (150, 144.0), (140, 154.29), (130, 166.15),
        (120, 180.0), (110, 196.36), (100, 216.0), (90, 240.0), (85, 254.12),
        (80, 270.0), (75, 288.0), (70, 308.57), (65, 332.31),
    ]
    for val, deg in tachy_marks:
        draw_rotated_text(img_hi, str(val), tachy_font, cx, cy, 223.5 * scale, deg, fill=theme["tachy_col"])
        rad = math.radians(deg - 90.0)
        dx_p = cx + 211.5 * scale * math.cos(rad)
        dy_p = cy + 211.5 * scale * math.sin(rad)
        dr = 1.25 * scale
        if theme.get("orange_accent") and val in (60, 240, 120, 80):
            dot_col = (248, 118, 28, 250)
        elif theme.get("red_track_accent") and val in (60, 240, 120, 80):
            dot_col = (235, 58, 58, 245)
        else:
            dot_col = theme["tachy_col"]
        d.ellipse([dx_p - dr, dy_p - dr, dx_p + dr, dy_p + dr], fill=dot_col)

    # 2. Sloped 1/5th-second chronograph track (300 ticks)
    for i in range(300):
        deg = i * 1.2
        rad = math.radians(deg - 90.0)
        ux, uy = math.cos(rad), math.sin(rad)
        is_5m = (i % 25 == 0)
        is_1s = (i % 5 == 0)

        if (163.5 < deg < 176.5) or (183.5 < deg < 196.5):
            if not is_1s:
                continue
            r0, r1 = 203.0, 208.0
        elif is_5m:
            r0, r1 = 191.0, 200.5
        elif is_1s:
            r0, r1 = 191.5, 207.5
        else:
            r0, r1 = 197.0, 207.5

        w_px = max(1, int(round((1.55 if is_5m else (1.15 if is_1s else 0.72)) * scale)))
        col = theme["tick_maj_col"] if (is_5m or is_1s) else theme["tick_min_col"]
        d.line([
            cx + r0 * scale * ux, cy + r0 * scale * uy,
            cx + r1 * scale * ux, cy + r1 * scale * uy,
        ], fill=col, width=w_px)

        if is_5m:
            pr = 2.1 * scale
            px = cx + 205.0 * scale * ux
            py = cy + 205.0 * scale * uy
            if theme.get("orange_accent"):
                pip_col = (248, 120, 28, 255)
            elif theme.get("red_track_accent") and i == 0:
                pip_col = (238, 62, 62, 255)
            else:
                pip_col = (252, 254, 255, 255)
            d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=pip_col)

    swiss_font = load_font(FONT_GEO_BOLD, int(9.4 * scale))
    draw_rotated_text(img_hi, "SWISS", swiss_font, cx, cy, 196.5 * scale, 189.6, fill=theme["tachy_col"], flip_bottom=True)
    draw_rotated_text(img_hi, "MADE", swiss_font, cx, cy, 196.5 * scale, 170.4, fill=theme["tachy_col"], flip_bottom=True)

    # 3. 12 Applied Faceted Hour Batons
    for h in range(12):
        deg = h * 30.0
        if h == 0:
            draw_faceted_baton(img_hi, cx, cy, deg, 161.0, 196.0, 6.2, scale, double=True, gold=theme["gold_trim"], dark_outline=theme["light_dial"])
        elif h == 6:
            draw_faceted_baton(img_hi, cx, cy, deg, 178.0, 196.0, 6.6, scale, double=False, gold=theme["gold_trim"], dark_outline=theme["light_dial"])
        elif h in (3, 9):
            draw_faceted_baton(img_hi, cx, cy, deg, 174.0, 196.0, 6.6, scale, double=False, gold=theme["gold_trim"], dark_outline=theme["light_dial"])
        else:
            draw_faceted_baton(img_hi, cx, cy, deg, 164.0, 196.0, 6.8, scale, double=False, gold=theme["gold_trim"], dark_outline=theme["light_dial"])

    # 4. 12 O'Clock Branding: "CARRERA" + Authentic Color TAG Heuer Shield Logo
    carrera_font = load_font(FONT_GEO_BOLD, int(14.5 * scale))
    text_str = "CARRERA"
    tracking = 2.6 * scale
    char_widths = [d.textlength(ch, font=carrera_font) for ch in text_str]
    total_w = sum(char_widths) + tracking * (len(text_str) - 1)
    cur_x = cx - total_w / 2.0
    text_y = 95.0 * scale
    sh_col = (255, 255, 255, 90) if theme["light_dial"] else (3, 10, 24, 180)
    for ch, cw in zip(text_str, char_widths):
        d.text((cur_x + 1.0 * scale, text_y + 1.4 * scale), ch, font=carrera_font, fill=sh_col)
        d.text((cur_x, text_y), ch, font=carrera_font, fill=theme["carrera_col"])
        cur_x += cw + tracking

    if os.path.exists(LOGO_PATH):
        logo = Image.open(LOGO_PATH).convert("RGBA")
        target_w = int(round(42 * scale))
        target_h = int(round(target_w * logo.height / logo.width))
        logo_resized = logo.resize((target_w, target_h), Image.Resampling.LANCZOS)

        sh_alpha = logo_resized.split()[3]
        sh_img = Image.new("RGBA", logo_resized.size, (2, 8, 20, 0))
        sh_img.putalpha(sh_alpha.point(lambda a: int(a * 0.50)))
        sh_pad = int(6 * scale)
        sh_canvas = Image.new("RGBA", (target_w + sh_pad * 2, target_h + sh_pad * 2), (0, 0, 0, 0))
        sh_canvas.alpha_composite(sh_img, (sh_pad + int(1.5 * scale), sh_pad + int(2.2 * scale)))
        sh_canvas = sh_canvas.filter(ImageFilter.GaussianBlur(radius=1.8 * scale))

        lx = int(round(cx - target_w / 2.0))
        ly = int(round(117.0 * scale))
        img_hi.alpha_composite(sh_canvas, (lx - sh_pad, ly - sh_pad))
        img_hi.alpha_composite(logo_resized, (lx, ly))

    # 5. Subdial Perimeter Ticks & Battery Subdial Numerals
    for (scx, scy, sr) in [LEFT_SUB, RIGHT_SUB]:
        for i in range(24):
            deg = i * 15.0
            rad = math.radians(deg - 90.0)
            ux, uy = math.cos(rad), math.sin(rad)
            is_maj = (i % 2 == 0)
            r0 = (sr - (6.8 if is_maj else 4.5)) * scale
            r1 = (sr - 1.5) * scale
            w_px = max(1, int(round((1.2 if is_maj else 0.75) * scale)))
            if theme["red_track_accent"] and i == 0:
                col = (238, 66, 66, 245)
            elif theme["gold_trim"] and is_maj:
                col = (240, 218, 162, 235)
            else:
                col = (232, 240, 250, 230) if is_maj else (172, 190, 212, 165)
            d.line([
                scx * scale + r0 * ux, scy * scale + r0 * uy,
                scx * scale + r1 * ux, scy * scale + r1 * uy,
            ], fill=col, width=w_px)

    bcx, bcy, br = BATT_SUB
    for i in range(20):
        deg = i * 18.0
        rad = math.radians(deg - 90.0)
        ux, uy = math.cos(rad), math.sin(rad)
        is_maj = (i % 5 == 0)
        is_low = (1 <= i <= 4)
        r0 = (br - (7.5 if is_maj else 4.8)) * scale
        r1 = (br - 1.5) * scale
        w_px = max(1, int(round((1.4 if is_maj else 0.9) * scale)))
        if is_low:
            col = (235, 72, 72, 245)
        elif theme["gold_trim"] and is_maj:
            col = (242, 220, 166, 245)
        elif is_maj:
            col = (244, 248, 254, 245)
        else:
            col = (188, 202, 220, 190)
        d.line([
            bcx * scale + r0 * ux, bcy * scale + r0 * uy,
            bcx * scale + r1 * ux, bcy * scale + r1 * uy,
        ], fill=col, width=w_px)

    sub_num_font = load_font(FONT_DIN, int(13.5 * scale))
    num_col = (238, 218, 168, 240) if theme["gold_trim"] else (232, 240, 250, 240)
    for lbl, deg, r_off in [("100", 0, br - 15.5), ("25", 90, br - 15.5), ("75", 270, br - 15.5)]:
        rad = math.radians(deg - 90.0)
        px = bcx * scale + r_off * scale * math.cos(rad)
        py = bcy * scale + r_off * scale * math.sin(rad)
        bb = d.textbbox((0, 0), lbl, font=sub_num_font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.text((px - tw / 2.0 - bb[0], py - th / 2.0 - bb[1]), lbl, font=sub_num_font, fill=num_col)


def generate_hands():
    """Generate odd-width faceted metallic hands + pinion cap + AOD hands."""
    hands_dir = os.path.join(ASSETS_DIR, "hands")
    ensure_dir(hands_dir)
    scale = 4

    def render_baton_hand(w, h, pivot_y, tip_y, tail_y, half_w_base, half_w_tip, lume_start, lume_end, aod=False):
        img_hi = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
        cx = (w / 2.0) * scale

        def pt(x_off, y_val):
            return (cx + x_off * scale, y_val * scale)

        tip_shoulder = tip_y + 7.0
        poly = [
            pt(-half_w_base * 0.72, tail_y),
            pt(-half_w_base, pivot_y),
            pt(-half_w_tip, tip_shoulder),
            pt(0.0, tip_y),
            pt(half_w_tip, tip_shoulder),
            pt(half_w_base, pivot_y),
            pt(half_w_base * 0.72, tail_y),
        ]

        if not aod:
            sh = Image.new("RGBA", img_hi.size, (0, 0, 0, 0))
            sd = ImageDraw.Draw(sh)
            sh_poly = [(p[0] + 1.4 * scale, p[1] + 2.0 * scale) for p in poly]
            sd.polygon(sh_poly, fill=(2, 8, 22, 130))
            sh = sh.filter(ImageFilter.GaussianBlur(radius=1.5 * scale))
            img_hi.alpha_composite(sh)

            d = ImageDraw.Draw(img_hi)
            d.polygon(poly, fill=(46, 58, 74, 255))

            left_facet = [
                pt(-half_w_base * 0.65, tail_y - 0.6),
                pt(-half_w_base * 0.90, pivot_y),
                pt(-half_w_tip * 0.88, tip_shoulder),
                pt(0.0, tip_y + 1.0),
                pt(0.0, tail_y - 0.6),
            ]
            d.polygon(left_facet, fill=(246, 250, 255, 255))

            right_facet = [
                pt(0.0, tail_y - 0.6),
                pt(0.0, tip_y + 1.0),
                pt(half_w_tip * 0.88, tip_shoulder),
                pt(half_w_base * 0.90, pivot_y),
                pt(half_w_base * 0.65, tail_y - 0.6),
            ]
            d.polygon(right_facet, fill=(142, 158, 178, 255))

            lume_hw = max(1.6, half_w_tip * 0.42)
            lume_poly = [
                pt(-lume_hw, lume_start),
                pt(-lume_hw * 0.85, lume_end),
                pt(lume_hw * 0.85, lume_end),
                pt(lume_hw, lume_start),
            ]
            d.polygon(lume_poly, fill=(252, 254, 255, 255))
        else:
            d = ImageDraw.Draw(img_hi)
            d.polygon(poly, fill=(224, 234, 246, 255))
            inset = 2.3
            inner_hw_b = max(0.6, half_w_base - inset)
            inner_hw_t = max(0.6, half_w_tip - inset)
            inner_poly = [
                pt(-inner_hw_b * 0.72, tail_y - 2.4),
                pt(-inner_hw_b, pivot_y),
                pt(-inner_hw_t, tip_shoulder + 1.5),
                pt(0.0, tip_y + 5.0),
                pt(inner_hw_t, tip_shoulder + 1.5),
                pt(inner_hw_b, pivot_y),
                pt(inner_hw_b * 0.72, tail_y - 2.4),
            ]
            d.polygon(inner_poly, fill=(0, 0, 0, 255))

        return img_hi.resize((w, h), Image.Resampling.LANCZOS)

    hour_img = render_baton_hand(25, 174, 138, 10, 168, 5.8, 4.4, 114, 24, aod=False)
    hour_img.save(os.path.join(hands_dir, "hour.png"))
    aod_hour_img = render_baton_hand(25, 174, 138, 10, 168, 5.8, 4.4, 114, 24, aod=True)
    aod_hour_img.save(os.path.join(hands_dir, "aod_hour.png"))

    min_img = render_baton_hand(21, 234, 196, 6, 228, 4.8, 3.3, 172, 20, aod=False)
    min_img.save(os.path.join(hands_dir, "minute.png"))
    aod_min_img = render_baton_hand(21, 234, 196, 6, 228, 4.8, 3.3, 172, 20, aod=True)
    aod_min_img.save(os.path.join(hands_dir, "aod_minute.png"))

    sw, sh = 15, 266
    sec_hi = Image.new("RGBA", (sw * scale, sh * scale), (0, 0, 0, 0))
    scx = (sw / 2.0) * scale

    def spt(x_off, y_val):
        return (scx + x_off * scale, y_val * scale)

    sec_poly = [
        spt(-2.2, 259), spt(-1.3, 212), spt(-0.85, 5), spt(0.0, 3),
        spt(0.85, 5), spt(1.3, 212), spt(2.2, 259),
    ]
    sh_s = Image.new("RGBA", sec_hi.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh_s).polygon([(p[0] + 1.2 * scale, p[1] + 1.6 * scale) for p in sec_poly], fill=(2, 8, 22, 120))
    sh_s = sh_s.filter(ImageFilter.GaussianBlur(radius=1.2 * scale))
    sec_hi.alpha_composite(sh_s)
    sd = ImageDraw.Draw(sec_hi)
    sd.polygon(sec_poly, fill=(238, 244, 252, 255))
    sd.polygon([spt(0.0, 3), spt(0.85, 5), spt(1.3, 212), spt(2.2, 259), spt(0.0, 259)], fill=(176, 190, 208, 255))
    sec_img = sec_hi.resize((sw, sh), Image.Resampling.LANCZOS)
    sec_img.save(os.path.join(hands_dir, "second.png"))

    cap_s = 26
    cap_hi = Image.new("RGBA", (cap_s * scale, cap_s * scale), (0, 0, 0, 0))
    cc = (cap_s / 2.0) * scale
    cd = ImageDraw.Draw(cap_hi)
    r_sh = 9.5 * scale
    cd.ellipse([cc - r_sh + 1.2 * scale, cc - r_sh + 1.6 * scale, cc + r_sh + 1.2 * scale, cc + r_sh + 1.6 * scale], fill=(2, 8, 22, 145))
    cap_hi = cap_hi.filter(ImageFilter.GaussianBlur(radius=1.4 * scale))
    cd = ImageDraw.Draw(cap_hi)
    for rad_c, col_c in [
        (8.6, (54, 66, 82, 255)), (7.6, (214, 224, 238, 255)),
        (5.4, (246, 250, 255, 255)), (3.0, (124, 138, 156, 255)), (1.6, (236, 242, 250, 255)),
    ]:
        rr = rad_c * scale
        cd.ellipse([cc - rr, cc - rr, cc + rr, cc + rr], fill=col_c)
    cap_img = cap_hi.resize((cap_s, cap_s), Image.Resampling.LANCZOS)
    cap_img.save(os.path.join(hands_dir, "cap.png"))

    acap_s = 20
    acap_hi = Image.new("RGBA", (acap_s * scale, acap_s * scale), (0, 0, 0, 0))
    acc = (acap_s / 2.0) * scale
    acd = ImageDraw.Draw(acap_hi)
    for rad_c, col_c in [(6.4, (224, 234, 246, 255)), (3.8, (0, 0, 0, 255))]:
        rr = rad_c * scale
        acd.ellipse([acc - rr, acc - rr, acc + rr, acc + rr], fill=col_c)
    acap_img = acap_hi.resize((acap_s, acap_s), Image.Resampling.LANCZOS)
    acap_img.save(os.path.join(hands_dir, "aod_cap.png"))

    return hour_img, min_img, sec_img, cap_img, aod_hour_img, aod_min_img, acap_img


def generate_battery_needles():
    bdir = os.path.join(ASSETS_DIR, "batt_needle")
    ensure_dir(bdir)
    box = 108
    scale = 4
    imgs = []

    for step in range(21):
        pct = step * 5
        deg = (pct / 100.0) * 360.0
        rad = math.radians(deg - 90.0)
        ux, uy = math.cos(rad), math.sin(rad)
        vx, vy = -uy, ux

        hi = Image.new("RGBA", (box * scale, box * scale), (0, 0, 0, 0))
        cc = (box / 2.0) * scale

        def bpt(r_val, t_val):
            return (cc + (r_val * ux + t_val * vx) * scale, cc + (r_val * uy + t_val * vy) * scale)

        needle_poly = [
            bpt(-11.0, -2.0), bpt(0.0, -2.2), bpt(35.0, -1.0), bpt(43.0, 0.0),
            bpt(35.0, 1.0), bpt(0.0, 2.2), bpt(-11.0, 2.0),
        ]

        sh = Image.new("RGBA", hi.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).polygon([(p[0] + 1.2 * scale, p[1] + 1.6 * scale) for p in needle_poly], fill=(2, 8, 22, 145))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=1.2 * scale))
        hi.alpha_composite(sh)

        d = ImageDraw.Draw(hi)
        is_low = (pct <= 20)
        left_col = (248, 250, 255, 255) if not is_low else (255, 110, 110, 255)
        right_col = (165, 180, 200, 255) if not is_low else (205, 52, 52, 255)

        d.polygon([bpt(-11.0, -2.0), bpt(0.0, -2.2), bpt(35.0, -1.0), bpt(43.0, 0.0), bpt(-11.0, 0.0)], fill=left_col)
        d.polygon([bpt(-11.0, 0.0), bpt(43.0, 0.0), bpt(35.0, 1.0), bpt(0.0, 2.2), bpt(-11.0, 2.0)], fill=right_col)

        for rc, col in [(4.6, (58, 72, 92, 255)), (3.8, (238, 244, 252, 255)), (1.7, (120, 136, 158, 255))]:
            rr = rc * scale
            d.ellipse([cc - rr, cc - rr, cc + rr, cc + rr], fill=col)

        im = hi.resize((box, box), Image.Resampling.LANCZOS)
        im.save(os.path.join(bdir, f"{step}.png"))
        imgs.append(im)

    return imgs


def generate_subdial_fonts_and_labels():
    slot_dir = os.path.join(ASSETS_DIR, "data", "slot")
    batt_dir = os.path.join(ASSETS_DIR, "data", "batt")
    lbl_dir = os.path.join(ASSETS_DIR, "slot_labels")
    ensure_dir(slot_dir)
    ensure_dir(batt_dir)
    ensure_dir(lbl_dir)

    def render_font_set(out_dir, font_size, target_h, color=(246, 250, 255, 255)):
        font = load_font(FONT_DIN, font_size)
        chars = {
            "0": "0", "1": "1", "2": "2", "3": "3", "4": "4",
            "5": "5", "6": "6", "7": "7", "8": "8", "9": "9",
            "dash": "-", "dot": ".", "pct": "%", "k": "k",
        }
        metrics = {}
        tmp = Image.new("RGBA", (80, 80), (0, 0, 0, 0))
        td = ImageDraw.Draw(tmp)
        ref_bb = td.textbbox((0, 0), "0", font=font)
        ref_h = ref_bb[3] - ref_bb[1]
        y_off = (target_h - ref_h) // 2 - ref_bb[1]

        for key, ch in chars.items():
            bb = td.textbbox((0, 0), ch, font=font)
            cw = max(4, (bb[2] - bb[0]) + 1)
            im = Image.new("RGBA", (cw, target_h), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            tx = -bb[0]
            d.text((tx, y_off + 1), ch, font=font, fill=(3, 10, 22, 175))
            d.text((tx, y_off), ch, font=font, fill=color)
            im.save(os.path.join(out_dir, f"{key}.png"))
            metrics[key] = {"w": cw, "h": target_h}

        inv_bb = td.textbbox((0, 0), "--", font=font)
        inv_w = max(14, (inv_bb[2] - inv_bb[0]) + 4)
        inv_im = Image.new("RGBA", (inv_w, target_h), (0, 0, 0, 0))
        inv_d = ImageDraw.Draw(inv_im)
        inv_d.text((2 - inv_bb[0], y_off + 1), "--", font=font, fill=(3, 10, 22, 175))
        inv_d.text((2 - inv_bb[0], y_off), "--", font=font, fill=(176, 190, 210, 220))
        inv_im.save(os.path.join(out_dir, "invalid.png"))
        return metrics

    slot_metrics = render_font_set(slot_dir, 34, 34, color=(248, 252, 255, 255))
    batt_metrics = render_font_set(batt_dir, 23, 24, color=(244, 248, 255, 255))

    lbl_font = load_font(FONT_GEO_BOLD, 15)
    unit_font = load_font(FONT_DIN, 14)
    for f in DATA_FIELDS:
        im = Image.new("RGBA", (78, 18), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        bb = d.textbbox((0, 0), f["label"], font=lbl_font)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        tx = (78 - tw) // 2 - bb[0]
        ty = (18 - th) // 2 - bb[1]
        d.text((tx, ty + 1), f["label"], font=lbl_font, fill=(2, 8, 18, 195))
        d.text((tx, ty), f["label"], font=lbl_font, fill=(206, 222, 240, 255))
        im.save(os.path.join(lbl_dir, f"{f['key']}.png"))

        uim = Image.new("RGBA", (52, 16), (0, 0, 0, 0))
        if f["unit"]:
            ud = ImageDraw.Draw(uim)
            ubb = ud.textbbox((0, 0), f["unit"], font=unit_font)
            utw, uth = ubb[2] - ubb[0], ubb[3] - ubb[1]
            utx = (52 - utw) // 2 - ubb[0]
            uty = (16 - uth) // 2 - ubb[1]
            ud.text((utx, uty + 1), f["unit"], font=unit_font, fill=(2, 8, 18, 175))
            ud.text((utx, uty), f["unit"], font=unit_font, fill=(188, 206, 226, 235))
        uim.save(os.path.join(lbl_dir, f"{f['key']}_unit.png"))

    return slot_metrics, batt_metrics


def generate_aod_background():
    scale = 4
    hi = Image.new("RGBA", (SIZE * scale, SIZE * scale), (0, 0, 0, 255))
    cx = cy = (SIZE * scale) / 2.0
    d = ImageDraw.Draw(hi)
    lume_col = (212, 226, 244, 255)

    for h in range(12):
        deg = h * 30.0
        rad = math.radians(deg - 90.0)
        ux, uy = math.cos(rad), math.sin(rad)
        vx, vy = -uy, ux

        if h == 0:
            r0, r1, offsets, hw = 161.0, 196.0, [-4.0, 4.0], 1.6
        elif h == 6:
            r0, r1, offsets, hw = 178.0, 196.0, [0.0], 1.7
        elif h in (3, 9):
            r0, r1, offsets, hw = 174.0, 196.0, [0.0], 1.7
        else:
            r0, r1, offsets, hw = 164.0, 196.0, [0.0], 1.7

        for off in offsets:
            poly = [
                (cx + (r0 * ux + (off - hw) * vx) * scale, cy + (r0 * uy + (off - hw) * vy) * scale),
                (cx + (r1 * ux + (off - hw) * vx) * scale, cy + (r1 * uy + (off - hw) * vy) * scale),
                (cx + (r1 * ux + (off + hw) * vx) * scale, cy + (r1 * uy + (off + hw) * vy) * scale),
                (cx + (r0 * ux + (off + hw) * vx) * scale, cy + (r0 * uy + (off + hw) * vy) * scale),
            ]
            d.polygon(poly, fill=lume_col)

    aod_bg = hi.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    aod_bg = apply_circle_mask(aod_bg, SAFE_R)
    aod_bg.save(os.path.join(ASSETS_DIR, "aod_bg.png"))
    return aod_bg


def generate_editor_assets(dial_imgs):
    """Generate edit mask, dial theme selector frames + previews, slot rings + previews, and light tooltip pill."""
    ed_dir = os.path.join(ASSETS_DIR, "editor")
    ensure_dir(ed_dir)
    scale = 4

    # 1. Edit mask (circular alpha mask)
    mask = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 140))
    mask = apply_circle_mask(mask, SAFE_R)
    mask.save(os.path.join(ed_dir, "mask.png"))

    # 2. Dial Theme selector frames (176x96 rounded rectangle around CARRERA + logo)
    dw, dh = 176, 96
    for fname, stroke_col, width_px in [
        ("select_dial.png", (110, 196, 255, 255), 3.4),
        ("unselect_dial.png", (210, 224, 240, 150), 2.0),
    ]:
        hi = Image.new("RGBA", (dw * scale, dh * scale), (0, 0, 0, 0))
        d = ImageDraw.Draw(hi)
        pad = 3 * scale
        d.rounded_rectangle([pad, pad, dw * scale - pad, dh * scale - pad], radius=18 * scale, outline=stroke_col, width=int(width_px * scale))
        hi.resize((dw, dh), Image.Resampling.LANCZOS).save(os.path.join(ed_dir, fname))

    # Dial Theme preview thumbnails (176x96 cropped from each themed dial's upper branding zone)
    for t in DIAL_THEMES:
        crop = dial_imgs[t["key"]].crop((240 - dw // 2, 76, 240 + dw // 2, 76 + dh)).convert("RGBA")
        # Round corners of preview to match selector frame
        rmask = Image.new("L", (dw * scale, dh * scale), 0)
        ImageDraw.Draw(rmask).rounded_rectangle([4 * scale, 4 * scale, (dw - 4) * scale, (dh - 4) * scale], radius=16 * scale, fill=255)
        rmask = rmask.resize((dw, dh), Image.Resampling.BILINEAR)
        r_c, g_c, b_c, a_c = crop.split()
        prev = Image.merge("RGBA", (r_c, g_c, b_c, ImageChops.multiply(a_c, rmask)))
        prev.save(os.path.join(ed_dir, f"dial_{t['key']}.png"))

    # 3. Circular slot selection rings (116x116)
    ring_sz = 116
    for fname, stroke_col, width_px in [
        ("select_slot.png", (110, 196, 255, 255), 3.4),
        ("unselect_slot.png", (210, 224, 240, 150), 2.0),
    ]:
        hi = Image.new("RGBA", (ring_sz * scale, ring_sz * scale), (0, 0, 0, 0))
        d = ImageDraw.Draw(hi)
        pad = 3 * scale
        d.ellipse([pad, pad, ring_sz * scale - pad, ring_sz * scale - pad], outline=stroke_col, width=int(width_px * scale))
        hi.resize((ring_sz, ring_sz), Image.Resampling.LANCZOS).save(os.path.join(ed_dir, fname))

    # 4. High-contrast light tooltip pill (236x36)
    tw, th = 236, 36
    tips_hi = Image.new("RGBA", (tw * scale, th * scale), (0, 0, 0, 0))
    td = ImageDraw.Draw(tips_hi)
    td.rounded_rectangle(
        [2 * scale, 2 * scale, (tw - 2) * scale, (th - 2) * scale],
        radius=16 * scale,
        fill=(238, 242, 248, 248),
        outline=(110, 148, 196, 255),
        width=2 * scale,
    )
    tips_hi.resize((tw, th), Image.Resampling.LANCZOS).save(os.path.join(ed_dir, "tips.png"))

    # 5. Circular metric preview thumbnails (116x116)
    lbl_font = load_font(FONT_GEO_BOLD, 14)
    val_font = load_font(FONT_DIN, 24)
    for f in DATA_FIELDS:
        im = Image.new("RGBA", (ring_sz, ring_sz), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([5, 5, ring_sz - 6, ring_sz - 6], fill=(12, 24, 44, 235), outline=(140, 186, 238, 220), width=2)
        lbb = d.textbbox((0, 0), f["label"], font=lbl_font)
        lw = lbb[2] - lbb[0]
        d.text(((ring_sz - lw) // 2 - lbb[0], 26 - lbb[1]), f["label"], font=lbl_font, fill=(198, 214, 232, 255))
        vbb = d.textbbox((0, 0), f["sample"], font=val_font)
        vw = vbb[2] - vbb[0]
        d.text(((ring_sz - vw) // 2 - vbb[0], 50 - vbb[1]), f["sample"], font=val_font, fill=(246, 250, 255, 255))
        im.save(os.path.join(ed_dir, f"field_{f['key']}.png"))


def composite_hand(canvas, hand_img, pivot_x, pivot_y, angle_deg):
    w, h = hand_img.size
    max_r = int(math.ceil(max(pivot_x, w - pivot_x, pivot_y, h - pivot_y))) + 4
    sq = max_r * 2 + 1
    padded = Image.new("RGBA", (sq, sq), (0, 0, 0, 0))
    padded.alpha_composite(hand_img, (max_r - pivot_x, max_r - pivot_y))
    rotated = padded.rotate(-angle_deg, resample=Image.Resampling.BICUBIC, expand=False)
    canvas.alpha_composite(rotated, (CX - max_r, CY - max_r))


def render_preview_text(canvas, text_str, font_dir, metrics, center_x, y, gap=0):
    items = []
    for ch in text_str:
        k = "dash" if ch == "-" else ("dot" if ch == "." else ("pct" if ch == "%" else ("k" if ch in ("k", "K") else ch)))
        if k in metrics:
            items.append((k, metrics[k]["w"], metrics[k]["h"]))
    total_w = sum(it[1] for it in items) + gap * max(0, len(items) - 1)
    cur_x = int(round(center_x - total_w / 2.0))
    for k, w, h in items:
        sp = Image.open(os.path.join(ASSETS_DIR, font_dir, f"{k}.png")).convert("RGBA")
        canvas.alpha_composite(sp, (cur_x, y))
        cur_x += w + gap


def measure_aod_opr(aod_img):
    arr = np.array(aod_img.convert("RGBA"))
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    in_circle = ((xx - CX) ** 2 + (yy - CY) ** 2) <= (SAFE_R ** 2)
    alpha_ok = arr[:, :, 3] > 20
    bright = (arr[:, :, 0] > 10) | (arr[:, :, 1] > 10) | (arr[:, :, 2] > 10)
    return (np.sum(in_circle & alpha_ok & bright) / np.sum(in_circle)) * 100.0


def write_glyphs_js(slot_metrics, batt_metrics):
    ensure_dir(WF_DIR)
    payload = {"slot": slot_metrics, "batt": batt_metrics, "slot_h": 34, "batt_h": 24}
    themes_js = [
        {"key": t["key"], "title_en": t["title_en"], "title_sc": t["title_sc"], "title_tc": t["title_tc"]}
        for t in DIAL_THEMES
    ]
    fields_js = [
        {
            "key": f["key"], "label": f["label"], "unit": f["unit"],
            "title_en": f["title_en"], "title_sc": f["title_sc"], "title_tc": f["title_tc"],
        }
        for f in DATA_FIELDS
    ]
    layout_js = {
        "leftSub": {"cx": LEFT_SUB[0], "cy": LEFT_SUB[1], "r": LEFT_SUB[2]},
        "rightSub": {"cx": RIGHT_SUB[0], "cy": RIGHT_SUB[1], "r": RIGHT_SUB[2]},
        "battSub": {"cx": BATT_SUB[0], "cy": BATT_SUB[1], "r": BATT_SUB[2]},
        "editDial": {"x": 152, "y": 76, "w": 176, "h": 96},
        "editSlotSize": 116,
        "editTips": {"w": 236, "h": 36},
    }
    content = (
        "// Auto-generated by scripts/generate_assets.py\n"
        f"export const GLYPH_METRICS = {json.dumps(payload, indent=2)}\n\n"
        f"export const DIAL_THEMES = {json.dumps(themes_js, indent=2, ensure_ascii=False)}\n\n"
        f"export const DATA_FIELDS = {json.dumps(fields_js, indent=2, ensure_ascii=False)}\n\n"
        f"export const LAYOUT = {json.dumps(layout_js, indent=2)}\n"
    )
    with open(os.path.join(WF_DIR, "glyphs.js"), "w", encoding="utf-8") as fp:
        fp.write(content)


def main():
    ensure_dir(ASSETS_DIR)
    scale = 4
    size_hi = SIZE * scale

    print("1. Precomputing 4x radial sunburst & azurage geometry...")
    geom = precompute_dial_geometry(size_hi, scale)

    dial_imgs = {}
    for t in DIAL_THEMES:
        print(f"   Rendering dial colorway: {t['key']} ({t['title_en']})...")
        dial_hi = make_sunburst_dial_base(size_hi, geom, t)
        draw_dial_details(dial_hi, scale, t)
        bg_img = dial_hi.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
        bg_img = apply_circle_mask(bg_img, SAFE_R)
        bg_img.save(os.path.join(ASSETS_DIR, f"bg_{t['key']}.png"))
        dial_imgs[t["key"]] = bg_img

    # Remove legacy single bg.png if present so package stays lean
    legacy_bg = os.path.join(ASSETS_DIR, "bg.png")
    if os.path.exists(legacy_bg):
        os.remove(legacy_bg)

    print("2. Rendering faceted metallic hands & AOD hands...")
    hour_img, min_img, sec_img, cap_img, aod_hour_img, aod_min_img, acap_img = generate_hands()

    print("3. Rendering 21-step battery subdial needles...")
    batt_needles = generate_battery_needles()

    print("4. Rendering subdial metric fonts, labels, and units...")
    slot_metrics, batt_metrics = generate_subdial_fonts_and_labels()

    print("5. Rendering AOD background...")
    aod_bg = generate_aod_background()

    print("6. Rendering on-watch editor assets (6 dial themes + 10 metrics)...")
    generate_editor_assets(dial_imgs)

    print("7. Writing watchface/glyphs.js...")
    write_glyphs_js(slot_metrics, batt_metrics)

    print("8. Compositing 6-theme showcase grid + icon.png + AOD preview...")
    lbl_hrv = Image.open(os.path.join(ASSETS_DIR, "slot_labels", "hrv.png")).convert("RGBA")
    unit_hrv = Image.open(os.path.join(ASSETS_DIR, "slot_labels", "hrv_unit.png")).convert("RGBA")
    lbl_rhr = Image.open(os.path.join(ASSETS_DIR, "slot_labels", "rhr.png")).convert("RGBA")
    unit_rhr = Image.open(os.path.join(ASSETS_DIR, "slot_labels", "rhr_unit.png")).convert("RGBA")

    h_deg = (10 + 9 / 60.0) * 30.0
    m_deg = (9 + 36 / 60.0) * 6.0
    s_deg = 36 * 6.0

    rendered_previews = {}
    for t in DIAL_THEMES:
        norm = dial_imgs[t["key"]].copy()
        norm.alpha_composite(lbl_hrv, (LEFT_SUB[0] - 39, LEFT_SUB[1] - 36))
        render_preview_text(norm, "68", "data/slot", slot_metrics, LEFT_SUB[0], LEFT_SUB[1] - 14, 0)
        norm.alpha_composite(unit_hrv, (LEFT_SUB[0] - 26, LEFT_SUB[1] + 24))

        norm.alpha_composite(lbl_rhr, (RIGHT_SUB[0] - 39, RIGHT_SUB[1] - 36))
        render_preview_text(norm, "54", "data/slot", slot_metrics, RIGHT_SUB[0], RIGHT_SUB[1] - 14, 0)
        norm.alpha_composite(unit_rhr, (RIGHT_SUB[0] - 26, RIGHT_SUB[1] + 24))

        norm.alpha_composite(batt_needles[17], (BATT_SUB[0] - 54, BATT_SUB[1] - 54))
        render_preview_text(norm, "85%", "data/batt", batt_metrics, BATT_SUB[0], BATT_SUB[1] + 12, 0)

        composite_hand(norm, hour_img, 12, 138, h_deg)
        composite_hand(norm, min_img, 10, 196, m_deg)
        composite_hand(norm, sec_img, 7, 212, s_deg)
        norm.alpha_composite(cap_img, (CX - 13, CY - 13))
        norm = apply_circle_mask(norm, SAFE_R)
        rendered_previews[t["key"]] = norm

    rendered_previews["blue"].save(os.path.join(BASE_DIR, "preview_normal.png"))
    rendered_previews["blue"].resize((324, 324), Image.Resampling.LANCZOS).save(os.path.join(ASSETS_DIR, "icon.png"))

    # 5x2 Contact sheet of all 10 colorways
    cols = 5
    rows_cnt = math.ceil(len(DIAL_THEMES) / cols)
    cell = 290
    pad = 20
    lbl_h = 30
    sheet_w = cols * cell + (cols + 1) * pad
    sheet_h = rows_cnt * (cell + lbl_h) + (rows_cnt + 1) * pad
    sheet = Image.new("RGBA", (sheet_w, sheet_h), (14, 16, 20, 255))
    sd = ImageDraw.Draw(sheet)
    title_font = load_font(FONT_GEO_BOLD, 16)
    for idx, t in enumerate(DIAL_THEMES):
        col = idx % cols
        row = idx // cols
        ox = pad + col * (cell + pad)
        oy = pad + row * (cell + lbl_h + pad)
        thumb = rendered_previews[t["key"]].resize((cell, cell), Image.Resampling.LANCZOS)
        sheet.alpha_composite(thumb, (ox, oy))
        name = t["title_en"].replace("Dial: ", "")
        bb = sd.textbbox((0, 0), name, font=title_font)
        tw = bb[2] - bb[0]
        sd.text((ox + (cell - tw) // 2 - bb[0], oy + cell + 6 - bb[1]), name, font=title_font, fill=(235, 240, 248, 255))
    sheet.save(os.path.join(BASE_DIR, "preview_all_themes.png"))

    aod = aod_bg.copy()
    composite_hand(aod, aod_hour_img, 12, 138, (10 + 9 / 60.0) * 30.0)
    composite_hand(aod, aod_min_img, 10, 196, 9 * 6.0)
    aod.alpha_composite(acap_img, (CX - 10, CY - 10))
    aod = apply_circle_mask(aod, SAFE_R)
    aod.save(os.path.join(BASE_DIR, "preview_aod.png"))

    opr_1009 = measure_aod_opr(aod)
    print(f"AOD OPR at 10:09 = {opr_1009:.2f}% (target <= 10.0%)")
    print("All 6 themes and assets generated successfully!")


if __name__ == "__main__":
    main()
