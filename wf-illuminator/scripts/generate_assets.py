import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets", "rocky")
WATCHFACE_DIR = os.path.join(BASE_DIR, "watchface")
PREVIEW_DIR = os.path.join(BASE_DIR, "preview")

os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(WATCHFACE_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)

FONT_BAHN = r"C:\Windows\Fonts\bahnschrift.ttf"
FONT_SEGOE_B = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_ARIAL_B = r"C:\Windows\Fonts\arialbd.ttf"
FONT_ARIAL_BLK = r"C:\Windows\Fonts\ariblk.ttf"

# Authentic Casio AE-1000W Illuminator Palette
LCD_TOP = (190, 198, 168)
LCD_BOT = (172, 181, 150)
LCD_INK = (16, 20, 15)
LCD_INK_SOFT = (34, 40, 32)
LCD_GHOST = (154, 163, 134)
LCD_GRID = (64, 72, 56)
LCD_BEVEL_LIGHT = (104, 110, 106)
CASE_DARK = (12, 14, 16)
CASE_RIB = (22, 25, 28)
ICE_BLUE = (132, 178, 222)
SILVER_TXT = (196, 204, 210)
AOD_WHITE = (242, 242, 242)

DAYS_EN = {
    1: "MON", 2: "TUE", 3: "WED", 4: "THU", 5: "FRI", 6: "SAT", 7: "SUN",
}
MONTHS_EN = {
    1: "JAN", 2: "FEB", 3: "MAR", 4: "APR", 5: "MAY", 6: "JUN",
    7: "JUL", 8: "AUG", 9: "SEP", 10: "OCT", 11: "NOV", 12: "DEC",
}

DATA_FIELDS = [
    ("hrv",   "HRV",    "HRV",  "HRV",  "66"),
    ("rhr",   "RHR",    "静息心率", "靜息心率", "44"),
    ("bio",   "ENERGY", "能量",  "能量",  "55"),
    ("pai",   "PAI",    "PAI",  "PAI",  "84"),
    ("steps", "STEPS",  "步数",  "步數",  "8420"),
    ("cal",   "KCAL",   "热量",  "熱量",  "420"),
    ("dist",  "KM",     "距离",  "距離",  "5.2"),
    ("spo2",  "SPO2",   "血氧",  "血氧",  "98%"),
    ("alti",  "ALT",    "海拔",  "海拔",  "120"),
    ("batt",  "BATT",   "电量",  "電量",  "84%"),
]

SEG_MAP = {
    "0": "abcdef",
    "1": "bc",
    "2": "abged",
    "3": "abgcd",
    "4": "fgbc",
    "5": "afgcd",
    "6": "afgecd",
    "7": "abc",
    "8": "abcdefg",
    "9": "abfgcd",
}


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def load_bold_font(size, prefer_bahn=False, prefer_black=False, weight=700, width=100):
    if prefer_black and os.path.exists(FONT_ARIAL_BLK):
        try:
            return ImageFont.truetype(FONT_ARIAL_BLK, size)
        except Exception:
            pass
    if prefer_bahn and os.path.exists(FONT_BAHN):
        try:
            f = ImageFont.truetype(FONT_BAHN, size)
            try:
                f.set_variation_by_axes([weight, width])
            except Exception:
                pass
            return f
        except Exception:
            pass
    for path in (FONT_SEGOE_B, FONT_ARIAL_B):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_sdf_lcd_panel(canvas_arr, mask_bool, y_min_px, y_max_px, fillet_px=3.0, s=4):
    """Render recessed Casio AE-1000W LCD panel with subtle inner top shadow and crisp metallic bevel."""
    if fillet_px > 0:
        r_s = fillet_px * s
        sdf0 = distance_transform_edt(~mask_bool) - distance_transform_edt(mask_bool)
        eroded = sdf0 <= -r_s
        sdf_c = distance_transform_edt(~eroded) - distance_transform_edt(eroded)
        mask_r = sdf_c <= r_s
        sdf1 = distance_transform_edt(~mask_r) - distance_transform_edt(mask_r)
        dilated = sdf1 <= r_s
        sdf_cc = distance_transform_edt(~dilated) - distance_transform_edt(dilated)
        mask_final = sdf_cc <= -r_s
    else:
        mask_final = mask_bool

    sdf = (distance_transform_edt(~mask_final) - distance_transform_edt(mask_final)) / float(s)

    H, W, _ = canvas_arr.shape
    ys = np.arange(H, dtype=np.float32)[:, None]
    t = np.clip((ys - y_min_px * s) / max(1.0, (y_max_px - y_min_px) * s), 0.0, 1.0)
    lcd_r = LCD_TOP[0] * (1.0 - t) + LCD_BOT[0] * t
    lcd_g = LCD_TOP[1] * (1.0 - t) + LCD_BOT[1] * t
    lcd_b = LCD_TOP[2] * (1.0 - t) + LCD_BOT[2] * t

    def smoothstep(e0, e1, x):
        u = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
        return u * u * (3.0 - 2.0 * u)

    aa = 0.35
    in_panel = sdf <= 3.6
    # Subtle inner recessed shadow (-3.2..-1.6), dark inner border (-1.6..0), dark channel (0..1.8), metallic outer lip (1.8..3.1)
    shadow = 1.0 - 0.14 * smoothstep(-3.8, -1.5, sdf)
    w_lcd = 1.0 - smoothstep(-1.6 - aa, -1.6 + aa, sdf)
    w_rim = smoothstep(-1.6 - aa, -1.6 + aa, sdf) * (1.0 - smoothstep(-aa, aa, sdf))
    w_gap = smoothstep(-aa, aa, sdf) * (1.0 - smoothstep(1.8 - aa, 1.8 + aa, sdf))
    w_lip = smoothstep(1.8 - aa, 1.8 + aa, sdf) * (1.0 - smoothstep(3.1 - aa, 3.1 + aa, sdf))
    alpha = 1.0 - smoothstep(3.1 - aa, 3.1 + aa, sdf)

    out_r = w_lcd * lcd_r * shadow + w_rim * 24.0 + w_gap * 8.0 + w_lip * LCD_BEVEL_LIGHT[0]
    out_g = w_lcd * lcd_g * shadow + w_rim * 28.0 + w_gap * 10.0 + w_lip * LCD_BEVEL_LIGHT[1]
    out_b = w_lcd * lcd_b * shadow + w_rim * 22.0 + w_gap * 12.0 + w_lip * LCD_BEVEL_LIGHT[2]

    idx = in_panel & (alpha > 0.005)
    a = alpha[idx]
    canvas_arr[idx, 0] = np.clip(out_r[idx] * a + canvas_arr[idx, 0] * (1.0 - a), 0, 255).astype(np.uint8)
    canvas_arr[idx, 1] = np.clip(out_g[idx] * a + canvas_arr[idx, 1] * (1.0 - a), 0, 255).astype(np.uint8)
    canvas_arr[idx, 2] = np.clip(out_b[idx] * a + canvas_arr[idx, 2] * (1.0 - a), 0, 255).astype(np.uint8)
    canvas_arr[idx, 3] = 255


def render_7seg_glyph(ch, color_rgba, target_h, digit_w, thick_ratio=0.25, slant=0.10):
    """Render chunky Casio AE-1000W 7-segment glyph with clean flat outer vertical edges."""
    s = 4
    H = target_h * s
    if ch == ":":
        W = int(round(target_h * 0.24)) * s
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        sq = max(4 * s, int(H * 0.145))
        for frac in (0.31, 0.67):
            cy = H * frac
            dy = (H - cy) / H
            cx = W / 2.0 + (dy - 0.5) * H * slant * 0.9
            pts = [
                (cx - sq * 0.48, cy - sq * 0.5),
                (cx + sq * 0.52, cy - sq * 0.5),
                (cx + sq * 0.48, cy + sq * 0.5),
                (cx - sq * 0.52, cy + sq * 0.5),
            ]
            d.polygon(pts, fill=color_rgba)
        out_w = max(12, round(W / s))
        return im.resize((out_w, target_h), Image.Resampling.LANCZOS)

    slant_pad = int(round(target_h * slant)) + 4
    W_full = (digit_w + slant_pad) * s
    dw = digit_w * s
    dh = H - 4 * s
    x0 = 2 * s
    y0 = 2 * s

    t = max(4 * s, int(dw * thick_ratio))
    gap = max(1.6 * s, t * 0.14)
    mid_y = y0 + dh / 2.0
    half_g = t * 0.50

    def skew(px, py):
        dy = (y0 + dh - py) / max(1.0, dh)
        return (px + dy * dh * slant, py)

    segs = {
        "a": [
            (x0 + gap, y0), (x0 + dw - gap, y0),
            (x0 + dw - t - gap * 0.4, y0 + t), (x0 + t + gap * 0.4, y0 + t),
        ],
        "d": [
            (x0 + t + gap * 0.4, y0 + dh - t), (x0 + dw - t - gap * 0.4, y0 + dh - t),
            (x0 + dw - gap, y0 + dh), (x0 + gap, y0 + dh),
        ],
        "g": [
            (x0 + t * 0.55, mid_y), (x0 + t * 1.10, mid_y - half_g),
            (x0 + dw - t * 1.10, mid_y - half_g), (x0 + dw - t * 0.55, mid_y),
            (x0 + dw - t * 1.10, mid_y + half_g), (x0 + t * 1.10, mid_y + half_g),
        ],
        "f": [
            (x0, y0 + gap * 0.6), (x0 + t, y0 + t + gap * 0.4),
            (x0 + t, mid_y - half_g - gap * 0.4), (x0 + t * 0.42, mid_y - gap * 0.55),
            (x0, mid_y - gap * 0.8),
        ],
        "b": [
            (x0 + dw - t, y0 + t + gap * 0.4) if ch != "1" else (x0 + dw - t, y0),
            (x0 + dw, y0 + gap * 0.6) if ch != "1" else (x0 + dw, y0),
            (x0 + dw, mid_y - gap * 0.8), (x0 + dw - t * 0.42, mid_y - gap * 0.55),
            (x0 + dw - t, mid_y - half_g - gap * 0.4),
        ],
        "e": [
            (x0, mid_y + gap * 0.8), (x0 + t * 0.42, mid_y + gap * 0.55),
            (x0 + t, mid_y + half_g + gap * 0.4), (x0 + t, y0 + dh - t - gap * 0.4),
            (x0, y0 + dh - gap * 0.6),
        ],
        "c": [
            (x0 + dw - t, mid_y + half_g + gap * 0.4), (x0 + dw - t * 0.42, mid_y + gap * 0.55),
            (x0 + dw, mid_y + gap * 0.8),
            (x0 + dw, y0 + dh - gap * 0.6) if ch != "1" else (x0 + dw, y0 + dh),
            (x0 + dw - t, y0 + dh - t - gap * 0.4) if ch != "1" else (x0 + dw - t, y0 + dh),
        ],
    }

    im = Image.new("RGBA", (W_full, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for name in SEG_MAP[ch]:
        d.polygon([skew(px, py) for px, py in segs[name]], fill=color_rgba)

    bb = im.getbbox()
    if bb:
        pad_x = 4
        im = im.crop((max(0, bb[0] - pad_x), 0, min(W_full, bb[2] + pad_x), H))

    out_w = max(14, round(im.width / s))
    return im.resize((out_w, target_h), Image.Resampling.LANCZOS)


def render_cropped_glyph(text, rgb, size_px, stroke_px=0.45, pad_x=4, ref_char="0", pad_y=4):
    s = 4
    font = load_bold_font(int(round(size_px * s)))
    cw, ch_box = int(size_px * s * 4.8), int(size_px * s * 2.5)
    ox, oy = 44 * s, 22 * s
    stroke_w = max(0, int(round(stroke_px * s)))
    rgba = (*rgb, 255)

    ref = Image.new("RGBA", (cw, ch_box), (0, 0, 0, 0))
    ImageDraw.Draw(ref).text((ox, oy), ref_char, font=font, fill=rgba, stroke_width=stroke_w, stroke_fill=rgba)
    rb = ref.getbbox()

    im = Image.new("RGBA", (cw, ch_box), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((ox, oy), text, font=font, fill=rgba, stroke_width=stroke_w, stroke_fill=rgba)
    bb = im.getbbox()
    if not bb:
        return Image.new("RGBA", (max(4, size_px // 2), size_px), (0, 0, 0, 0))

    top = max(0, min(rb[1], bb[1]) - pad_y)
    bottom = min(ch_box, max(rb[3], bb[3]) + pad_y)
    crop = im.crop((max(0, bb[0] - pad_x), top, min(cw, bb[2] + pad_x), bottom))
    return crop.resize((max(1, round(crop.width / s)), max(1, round(crop.height / s))), Image.Resampling.LANCZOS)


def apply_circle_mask(im):
    mask_c = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask_c).ellipse([0, 0, im.width - 1, im.height - 1], fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask_c)
    return out


def generate_clock_glyphs():
    metrics = {"normal": {}, "aod": {}}
    norm_dir = os.path.join(ASSETS_DIR, "clock")
    aod_dir = os.path.join(ASSETS_DIR, "clock_aod")
    ensure_dir(norm_dir)
    ensure_dir(aod_dir)

    for ch in list("0123456789") + [":"]:
        fname = "colon.png" if ch == ":" else f"{ch}.png"

        im_norm = render_7seg_glyph(ch, LCD_INK + (255,), target_h=82, digit_w=51, thick_ratio=0.255, slant=0.10)
        im_norm.save(os.path.join(norm_dir, fname))
        metrics["normal"][ch] = {"w": im_norm.width, "h": im_norm.height}

        im_aod = render_7seg_glyph(ch, AOD_WHITE + (255,), target_h=82, digit_w=51, thick_ratio=0.195, slant=0.095)
        im_aod.save(os.path.join(aod_dir, fname))
        metrics["aod"][ch] = {"w": im_aod.width, "h": im_aod.height}

    return metrics


def generate_data_and_text_sprites():
    metrics = {}

    # 1. 2x2 Biometric Grid digits (data/grid) - 24px bold (fits cleanly in 86x44 cell under label)
    gdir = os.path.join(ASSETS_DIR, "data", "grid")
    ensure_dir(gdir)
    metrics["grid"] = {}
    for ch in "0123456789":
        im = render_cropped_glyph(ch, LCD_INK, 24, stroke_px=0.4, pad_x=4)
        im.save(os.path.join(gdir, f"{ch}.png"))
        metrics["grid"][ch] = {"w": im.width, "h": im.height}
    for key, sym in [("dot", "."), ("pct", "%"), ("dash", "-"), ("invalid", "--")]:
        im = render_cropped_glyph(sym, LCD_INK, 24, stroke_px=0.4, pad_x=4)
        im.save(os.path.join(gdir, f"{key}.png"))
        metrics["grid"][key] = {"w": im.width, "h": im.height}

    # 2. Compact 2x2 Grid digits for 4-5 char values like 8420 (data/grid_sm) - 19px bold
    gsdir = os.path.join(ASSETS_DIR, "data", "grid_sm")
    ensure_dir(gsdir)
    metrics["grid_sm"] = {}
    for ch in "0123456789":
        im = render_cropped_glyph(ch, LCD_INK, 19, stroke_px=0.35, pad_x=3)
        im.save(os.path.join(gsdir, f"{ch}.png"))
        metrics["grid_sm"][ch] = {"w": im.width, "h": im.height}
    for key, sym in [("dot", "."), ("pct", "%"), ("dash", "-")]:
        im = render_cropped_glyph(sym, LCD_INK, 19, stroke_px=0.35, pad_x=3)
        im.save(os.path.join(gsdir, f"{key}.png"))
        metrics["grid_sm"][key] = {"w": im.width, "h": im.height}

    # 3. Live HR digits on right of main time (data/hr) - 34px bold
    hrdir = os.path.join(ASSETS_DIR, "data", "hr")
    ensure_dir(hrdir)
    for ch in "0123456789":
        render_cropped_glyph(ch, LCD_INK, 34, stroke_px=0.5, pad_x=4).save(os.path.join(hrdir, f"{ch}.png"))
    render_cropped_glyph("--", LCD_INK, 32, stroke_px=0.45, pad_x=4).save(os.path.join(hrdir, "invalid.png"))

    # 4. Weather temp digits (data/temp) - 22px bold (leaves clean room for weather condition text below)
    tdir = os.path.join(ASSETS_DIR, "data", "temp")
    ensure_dir(tdir)
    for ch in "0123456789":
        render_cropped_glyph(ch, LCD_INK, 22, stroke_px=0.40, pad_x=3).save(os.path.join(tdir, f"{ch}.png"))
    render_cropped_glyph("-", LCD_INK, 22, stroke_px=0.40, pad_x=3).save(os.path.join(tdir, "minus.png"))
    render_cropped_glyph("°C", LCD_INK, 20, stroke_px=0.35, pad_x=3).save(os.path.join(tdir, "degc.png"))
    render_cropped_glyph("--", LCD_INK, 20, stroke_px=0.35, pad_x=3).save(os.path.join(tdir, "invalid.png"))

    # 5. Battery hub % font (data/batt) - 22px bold olive-sage inside dark center hub
    bdir = os.path.join(ASSETS_DIR, "data", "batt")
    ensure_dir(bdir)
    metrics["batt"] = {}
    for ch in "0123456789":
        im = render_cropped_glyph(ch, LCD_TOP, 22, stroke_px=0.32, pad_x=4)
        im.save(os.path.join(bdir, f"{ch}.png"))
        metrics["batt"][ch] = {"w": im.width, "h": im.height}
    for key, sym in [("pct", "%"), ("dash", "-")]:
        im = render_cropped_glyph(sym, LCD_TOP, 22, stroke_px=0.32, pad_x=4)
        im.save(os.path.join(bdir, f"{key}.png"))
        metrics["batt"][key] = {"w": im.width, "h": im.height}

    # 6. Labels for 2x2 grid slots (labels/) - 74x16 bold dark
    ldir = os.path.join(ASSETS_DIR, "labels")
    ensure_dir(ldir)
    s = 4
    f_lbl = load_bold_font(13 * s)
    f_lbl_sm = load_bold_font(11 * s)
    for f_key, f_label, _fsc, _ftc, _ in DATA_FIELDS:
        lim = Image.new("RGBA", (74 * s, 16 * s), (0, 0, 0, 0))
        ImageDraw.Draw(lim).text((37 * s, 8 * s), f_label, font=f_lbl_sm if len(f_label) >= 5 else f_lbl, fill=LCD_INK_SOFT + (255,),
                                 anchor="mm", stroke_width=int(0.2 * s), stroke_fill=LCD_INK_SOFT + (255,))
        lim.resize((74, 16), Image.Resampling.LANCZOS).save(os.path.join(ldir, f"{f_key}.png"))

    # 7. Mode indicator sprites (24H / AM / PM)
    mdir = os.path.join(ASSETS_DIR, "mode")
    ensure_dir(mdir)
    for key, txt in [("24h", "24H"), ("am", "AM"), ("pm", "PM")]:
        im = render_cropped_glyph(txt, LCD_INK, 16, stroke_px=0.25, pad_x=3, ref_char="24H")
        im.save(os.path.join(mdir, f"{key}.png"))

    # 8. Normal & AOD Unified English Date Sprite Sets
    for folder, rgb, size_px, stroke_px in [
        ("date_norm", LCD_INK, 29, 0.48),
        ("date_aod", AOD_WHITE, 26, 0.42),
    ]:
        ddir = os.path.join(ASSETS_DIR, folder)
        ensure_dir(ddir)
        metrics[folder] = {"wd": {}, "d": {}, "m": {}}
        for wd_idx, wd_str in DAYS_EN.items():
            im = render_cropped_glyph(wd_str, rgb, size_px, stroke_px=stroke_px, pad_x=4, ref_char="SAT")
            im.save(os.path.join(ddir, f"wd_{wd_idx}.png"))
            metrics[folder]["wd"][str(wd_idx)] = {"w": im.width, "h": im.height}
        for dch in "0123456789":
            im = render_cropped_glyph(dch, rgb, size_px, stroke_px=stroke_px, pad_x=4, ref_char="SAT")
            im.save(os.path.join(ddir, f"d_{dch}.png"))
            metrics[folder]["d"][dch] = {"w": im.width, "h": im.height}
        for m_idx, m_str in MONTHS_EN.items():
            im = render_cropped_glyph(m_str, rgb, size_px, stroke_px=stroke_px, pad_x=4, ref_char="SAT")
            im.save(os.path.join(ddir, f"m_{m_idx}.png"))
            metrics[folder]["m"][str(m_idx)] = {"w": im.width, "h": im.height}

    return metrics


def generate_icons():
    """Generate 29-state dark LCD weather icons (28x24), separate night badge (14x14), and battery radar dial (146x146)."""
    icons_dir = os.path.join(ASSETS_DIR, "icons")
    ensure_dir(icons_dir)

    # 1. 29-State Retro Dark LCD Weather Silhouettes (28x24) - strictly weather condition
    wdir = os.path.join(icons_dir, "weather")
    ensure_dir(wdir)
    ink = LCD_INK + (255,)
    ink_soft = (42, 50, 36, 255)

    # Separate Night Status Badge (14x14 dark LCD crescent moon)
    ns = 4
    nim = Image.new("RGBA", (14 * ns, 14 * ns), (0, 0, 0, 0))
    nd = ImageDraw.Draw(nim)
    ncx, ncy = 7 * ns, 7 * ns
    nd.ellipse([ncx - 5.4 * ns, ncy - 5.4 * ns, ncx + 5.4 * ns, ncy + 5.4 * ns], fill=ink)
    nd.ellipse([ncx - 1.2 * ns, ncy - 6.6 * ns, ncx + 7.4 * ns, ncy + 2.2 * ns], fill=(0, 0, 0, 0))
    nim.resize((14, 14), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "night.png"))

    def draw_cloud(d, cx, cy, sc, color=ink):
        d.ellipse([cx - 9.0 * sc, cy - 3.5 * sc, cx + 1.5 * sc, cy + 6.8 * sc], fill=color)
        d.ellipse([cx - 4.0 * sc, cy - 8.2 * sc, cx + 7.0 * sc, cy + 4.0 * sc], fill=color)
        d.ellipse([cx + 1.5 * sc, cy - 3.5 * sc, cx + 10.2 * sc, cy + 6.8 * sc], fill=color)
        d.rounded_rectangle([cx - 8.2 * sc, cy + 0.8 * sc, cx + 9.5 * sc, cy + 6.8 * sc], radius=2.6 * sc, fill=color)

    def draw_sun(d, cx, cy, sc, color=ink):
        d.ellipse([cx - 4.8 * sc, cy - 4.8 * sc, cx + 4.8 * sc, cy + 4.8 * sc], fill=color)
        for a in range(0, 360, 45):
            r1, r2 = 6.6 * sc, 9.4 * sc
            rad = math.radians(a)
            d.line([cx + r1 * math.cos(rad), cy + r1 * math.sin(rad),
                    cx + r2 * math.cos(rad), cy + r2 * math.sin(rad)],
                   fill=color, width=max(2, int(1.9 * sc)))

    def draw_rain(d, cx, cy, sc, count=3):
        for i in range(count):
            ox = cx - (count - 1) * 3.2 * sc + i * 6.4 * sc
            d.line([ox, cy + 6.8 * sc, ox - 1.8 * sc, cy + 10.8 * sc], fill=ink, width=max(2, int(1.8 * sc)))

    def draw_snow(d, cx, cy, sc, count=3):
        for i in range(count):
            ox = cx - (count - 1) * 3.2 * sc + i * 6.4 * sc
            d.ellipse([ox - 1.7 * sc, cy + 6.8 * sc, ox + 1.7 * sc, cy + 10.2 * sc], fill=ink)

    def draw_bolt(d, cx, cy, sc):
        pts = [(cx + 0.8 * sc, cy + 4.5 * sc), (cx - 2.8 * sc, cy + 8.5 * sc), (cx + 0.4 * sc, cy + 8.5 * sc),
               (cx - 1.2 * sc, cy + 12.2 * sc), (cx + 3.5 * sc, cy + 7.5 * sc), (cx + 0.4 * sc, cy + 7.5 * sc)]
        d.polygon(pts, fill=ink)

    for idx in range(29):
        sc = 4
        wim = Image.new("RGBA", (28 * sc, 24 * sc), (0, 0, 0, 0))
        wd = ImageDraw.Draw(wim)
        cx, cy = 14 * sc, 11 * sc
        if idx in (3, 28):
            draw_sun(wd, cx, cy + 1 * sc, sc)
        elif idx in (0, 4, 26):
            draw_cloud(wd, cx, cy + 1 * sc, sc)
        elif idx in (1, 5, 7, 10, 18, 21, 24, 27):
            draw_cloud(wd, cx, cy - 1.2 * sc, sc * 0.92)
            draw_rain(wd, cx, cy - 1.2 * sc, sc * 0.92, 3 if idx in (7, 10, 18, 21, 24) else 2)
        elif idx in (2, 6, 8, 9, 16):
            draw_cloud(wd, cx, cy - 1.2 * sc, sc * 0.92)
            draw_snow(wd, cx, cy - 1.2 * sc, sc * 0.92, 3)
        elif idx in (12, 19):
            draw_cloud(wd, cx, cy - 1.2 * sc, sc * 0.92)
            draw_rain(wd, cx - 1.5 * sc, cy - 1.2 * sc, sc * 0.92, 2)
            draw_snow(wd, cx + 3.0 * sc, cy - 1.2 * sc, sc * 0.92, 1)
        elif idx in (15, 20):
            draw_cloud(wd, cx, cy - 1.8 * sc, sc * 0.92)
            draw_bolt(wd, cx, cy - 1.8 * sc, sc * 0.92)
        elif idx in (13, 14, 17, 11, 22, 23):
            for row in (-3.5, 0, 3.5):
                wd.rounded_rectangle([cx - 8.8 * sc, cy + row * sc - 1.1 * sc, cx + 8.8 * sc, cy + row * sc + 1.1 * sc],
                                     radius=1.1 * sc, fill=ink)
        else:
            draw_sun(wd, cx + 4 * sc, cy - 3 * sc, sc * 0.62, ink_soft)
            draw_cloud(wd, cx - 1 * sc, cy + 1 * sc, sc * 0.9)
        wim.resize((28, 24), Image.Resampling.LANCZOS).save(os.path.join(wdir, f"{idx}.png"))

    # 2. Iconic AE-1000W Circular Battery Radar Sub-Dial (0..12 filled segments, 146x146 at x=253, y=79 -> center 326, 152)
    s = 4
    bdir = os.path.join(ASSETS_DIR, "batt_dial")
    ensure_dir(bdir)
    S_dial = 146
    f_tick = load_bold_font(9 * s, prefer_bahn=True, weight=700)

    for filled in range(13):
        rim = Image.new("RGBA", (S_dial * s, S_dial * s), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rim)
        cx = cy = (S_dial * s) // 2

        # Outer dark molded gunmetal ring (like AE-1000W subdial bezel with 4 corner screw accents)
        r_bezel = 70 * s
        r_lcd = 55 * s
        rd.ellipse([cx - r_bezel, cy - r_bezel, cx + r_bezel, cy + r_bezel],
                   fill=(26, 29, 32, 255), outline=(76, 82, 86, 255), width=int(1.8 * s))
        rd.ellipse([cx - r_lcd - 2 * s, cy - r_lcd - 2 * s, cx + r_lcd + 2 * s, cy + r_lcd + 2 * s],
                   fill=(10, 12, 10, 255))

        # 60 bezel ticks + ice-blue cardinal accents (0, 25, 50, 75 -> 12, 3, 6, 9 o'clock)
        for i in range(60):
            ang = math.radians(i * 6 - 90)
            is_card = (i % 15 == 0)
            is_maj = (i % 5 == 0)
            r0 = 57.5 * s
            r1 = (67.5 if is_card else (65.0 if is_maj else 62.0)) * s
            col = ICE_BLUE + (255,) if is_card else ((195, 202, 206, 255) if is_maj else (112, 118, 122, 255))
            rd.line([cx + math.cos(ang) * r0, cy + math.sin(ang) * r0,
                     cx + math.cos(ang) * r1, cy + math.sin(ang) * r1],
                    fill=col, width=max(1, int((2.2 if is_card else (1.5 if is_maj else 1.0)) * s)))

        # Inner olive-sage circular LCD background
        rd.ellipse([cx - r_lcd, cy - r_lcd, cx + r_lcd, cy + r_lcd], fill=LCD_TOP + (255,),
                   outline=(22, 26, 20, 255), width=int(2.0 * s))

        # 12 radial battery wedges on olive LCD (dark ink when filled, soft ghost when empty)
        r_seg_out = 51 * s
        r_seg_in = 33 * s
        for seg in range(12):
            a0 = -90 + seg * 30 + 2.8
            a1 = -90 + (seg + 1) * 30 - 2.8
            seg_col = LCD_INK + (255,) if seg < filled else LCD_GHOST + (255,)
            rd.pieslice([cx - r_seg_out, cy - r_seg_out, cx + r_seg_out, cy + r_seg_out],
                        start=a0, end=a1, fill=seg_col)

        # Olive spacer ring & Casio radar crosshairs
        rd.ellipse([cx - r_seg_in, cy - r_seg_in, cx + r_seg_in, cy + r_seg_in], fill=LCD_TOP + (255,))
        rd.line([(cx - r_lcd + 3 * s, cy), (cx + r_lcd - 3 * s, cy)], fill=LCD_GRID + (255,), width=int(1.2 * s))
        rd.line([(cx, cy - r_lcd + 3 * s), (cx, cy + r_lcd - 3 * s)], fill=LCD_GRID + (255,), width=int(1.2 * s))

        # Dark center hub for crisp battery % text
        r_hub = 28.5 * s
        rd.ellipse([cx - r_hub, cy - r_hub, cx + r_hub, cy + r_hub],
                   fill=(18, 22, 16, 255), outline=LCD_TOP + (255,), width=int(1.8 * s))

        rim.resize((S_dial, S_dial), Image.Resampling.LANCZOS).save(os.path.join(bdir, f"{filled}.png"))


def draw_heart_shape(draw, cx, cy, w, h, color):
    pts = []
    for deg in range(0, 360, 2):
        t = math.radians(deg)
        x = 16 * (math.sin(t) ** 3)
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * (w / 36.0), cy + y * (h / 35.0)))
    draw.polygon(pts, fill=color)


def generate_background():
    """Generate the 480x480 Casio AE-1000W Illuminator faceplate with ribbed texture and SDF LCD windows."""
    s = 4
    S = 480 * s
    im = Image.new("RGBA", (S, S), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)

    # 1. Ribbed dark Casio faceplate inside outer bezel
    d.ellipse([6 * s, 6 * s, S - 7 * s, S - 7 * s], fill=CASE_DARK + (255,), outline=(58, 64, 68, 255), width=2 * s)
    rib_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rib_layer)
    for y in range(20, 460, 4):
        rd.line([(20 * s, y * s), (460 * s, y * s)], fill=CASE_RIB + (255,), width=int(1.6 * s))
    inner_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(inner_mask).ellipse([16 * s, 16 * s, S - 17 * s, S - 17 * s], fill=255)
    im.paste(rib_layer, (0, 0), inner_mask)
    d.ellipse([15 * s, 15 * s, S - 16 * s, S - 16 * s], outline=(42, 46, 50, 255), width=int(1.5 * s))

    # 4 iconic AE-1000W diagonal bezel accent notches (1:30, 4:30, 7:30, 10:30)
    for deg in (-48, 48, 132, 228):
        rad = math.radians(deg)
        for off in (-2.5, 2.5):
            a = rad + math.radians(off)
            d.line([240 * s + math.cos(a) * 218 * s, 240 * s + math.sin(a) * 218 * s,
                    240 * s + math.cos(a) * 232 * s, 240 * s + math.sin(a) * 232 * s],
                   fill=(136, 144, 150, 255), width=int(2.2 * s))

    # 2. Top & Bottom Casio-style branding on ribbed faceplate
    f_brand = load_bold_font(18 * s, prefer_black=True)
    f_sub = load_bold_font(14 * s, prefer_bahn=True, weight=700, width=106)
    d.text((240 * s, 40 * s), "TR3X", font=f_brand, fill=SILVER_TXT + (255,), anchor="mm")
    d.text((240 * s, 60 * s), "ILLUMINATOR", font=f_sub, fill=ICE_BLUE + (255,), anchor="mm")

    f_bot1 = load_bold_font(12 * s, prefer_bahn=True, weight=700, width=104)
    f_bot2 = load_bold_font(14 * s, prefer_bahn=True, weight=700, width=106)
    d.text((240 * s, 430 * s), "WORLD TIME", font=f_bot1, fill=ICE_BLUE + (255,), anchor="mm")
    d.text((240 * s, 448 * s), "WR100M", font=f_bot2, fill=SILVER_TXT + (255,), anchor="mm")

    # 3. SDF-Sculpted LCD Windows
    canvas_arr = np.array(im)
    yy, xx = np.ogrid[:S, :S]
    r_center_sq = (xx - 240.0 * s) ** 2 + (yy - 240.0 * s) ** 2
    dial_sq = (xx - 326.0 * s) ** 2 + (yy - 152.0 * s) ** 2

    def rect_mask(x0, y0, x1, y1):
        m = np.zeros((S, S), dtype=bool)
        m[int(y0 * s):int(y1 * s), int(x0 * s):int(x1 * s)] = True
        return m

    # (A) YELLOW Zone: Upper-Left Weather Trapezoid LCD (x=88..244, y=80..122), sculpted by bezel R=198 & dial R=77
    weather_mask = rect_mask(88, 80, 244, 122) & (r_center_sq <= (198.0 * s) ** 2) & (dial_sq >= (77.0 * s) ** 2)
    draw_sdf_lcd_panel(canvas_arr, weather_mask, 80, 122, fillet_px=3.0, s=s)

    # (B) RED Zone: Upper-Left 2x2 Biometric Grid LCD (x=54..242, y=132..224), sculpted by bezel R=198 & dial R=77
    grid_mask = rect_mask(54, 132, 242, 224) & (r_center_sq <= (198.0 * s) ** 2) & (dial_sq >= (77.0 * s) ** 2)
    draw_sdf_lcd_panel(canvas_arr, grid_mask, 132, 224, fillet_px=3.5, s=s)

    # (C) LOWER HERO: Unified AE-1000W Curved-Bottom Main LCD (x=36..444, y=236..412), sculpted by bezel R=202 & dial R=77
    main_mask = rect_mask(36, 236, 444, 412) & (r_center_sq <= (202.0 * s) ** 2) & (dial_sq >= (77.0 * s) ** 2)
    draw_sdf_lcd_panel(canvas_arr, main_mask, 236, 412, fillet_px=4.5, s=s)

    im = Image.fromarray(canvas_arr, mode="RGBA")
    d = ImageDraw.Draw(im)

    # Internal LCD dividers for RED Zone (2x2 Biometric Grid)
    d.line([(62 * s, 178 * s), (234 * s, 178 * s)], fill=LCD_GRID + (255,), width=int(1.6 * s))
    d.line([(148 * s, 138 * s), (148 * s, 218 * s)], fill=LCD_GRID + (255,), width=int(1.6 * s))

    # Internal LCD dividers for LOWER HERO (AE-1000W iconic horizontal + slanted corner date frame)
    d.line([(66 * s, 342 * s), (414 * s, 342 * s)], fill=LCD_INK + (255,), width=int(2.2 * s))
    # Slanted side borders of bottom date strip (exact AE-1000W signature!)
    d.line([(122 * s, 342 * s), (98 * s, 386 * s)], fill=LCD_INK + (255,), width=int(2.2 * s))
    d.line([(358 * s, 342 * s), (382 * s, 386 * s)], fill=LCD_INK + (255,), width=int(2.2 * s))
    # Center vertical divider separating Weekday (SAB) and Date (28 NOV)
    d.line([(218 * s, 350 * s), (218 * s, 398 * s)], fill=LCD_INK + (255,), width=int(2.2 * s))

    # Baked dark heart icon above Live HR digits on right side of main time (x=384, y=268)
    draw_heart_shape(d, 384 * s, 268 * s, 24 * s, 22 * s, LCD_INK + (255,))

    bg_final = apply_circle_mask(im.resize((480, 480), Image.Resampling.LANCZOS))
    bg_final.save(os.path.join(ASSETS_DIR, "bg.png"))
    return bg_final


def generate_editor_assets(bg_img):
    """Generate in-place editor assets for the 4 customizable slots inside the 2x2 RED grid."""
    edir = os.path.join(ASSETS_DIR, "editor")
    ensure_dir(edir)

    mask = bg_img.copy()
    mask.alpha_composite(Image.open(os.path.join(ASSETS_DIR, "batt_dial", "10.png")).convert("RGBA"), (253, 79))
    dim_overlay = Image.new("RGBA", (480, 480), (0, 0, 0, 140))
    mask = apply_circle_mask(Image.alpha_composite(mask, dim_overlay))
    mask.save(os.path.join(edir, "mask.png"))

    fw, fh = 86, 44
    for prefix, border_col, bw in [
        ("select", (132, 178, 222, 255), 3),
        ("unselect", (140, 146, 134, 180), 2),
    ]:
        im = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle([1, 1, fw - 2, fh - 2], radius=6, outline=border_col, width=bw)
        im.save(os.path.join(edir, f"{prefix}.png"))

    tips = Image.new("RGBA", (156, 30), (0, 0, 0, 0))
    ImageDraw.Draw(tips).rounded_rectangle([0, 0, 155, 29], radius=10, fill=(236, 240, 228, 248),
                                           outline=ICE_BLUE + (255,), width=2)
    tips.save(os.path.join(edir, "tips.png"))

    f_lbl = load_bold_font(12)
    f_lbl_sm = load_bold_font(10)
    f_val = load_bold_font(19)
    for f_key, f_label, _fsc, _ftc, f_sample in DATA_FIELDS:
        im = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([2, 2, fw - 3, fh - 3], radius=5, fill=LCD_TOP + (255,), outline=LCD_INK + (255,), width=2)
        d.text((fw // 2, 12), f_label, font=f_lbl_sm if len(f_label) >= 5 else f_lbl, fill=LCD_INK_SOFT + (255,), anchor="mm")
        d.text((fw // 2, 30), f_sample, font=f_val, fill=LCD_INK + (255,), anchor="mm")
        im.save(os.path.join(edir, f"field_{f_key}.png"))


def write_glyphs_js(clock_metrics, sprite_metrics):
    all_metrics = {
        "normal": clock_metrics["normal"],
        "aod": clock_metrics["aod"],
        "grid": sprite_metrics["grid"],
        "grid_sm": sprite_metrics["grid_sm"],
        "batt": sprite_metrics["batt"],
        "date_norm": sprite_metrics["date_norm"],
        "date_aod": sprite_metrics["date_aod"],
    }
    js_lines = [
        "// Auto-generated by scripts/generate_assets.py",
        f"export const GLYPH_METRICS = {json.dumps(all_metrics, indent=2)}",
        "export const DATA_FIELDS = " + json.dumps(
            [{"key": k, "label": l, "labelSc": sc, "labelTc": tc, "sample": s} for k, l, sc, tc, s in DATA_FIELDS],
            indent=2,
        ),
    ]
    with open(os.path.join(WATCHFACE_DIR, "glyphs.js"), "w", encoding="utf-8") as f:
        f.write("\n".join(js_lines) + "\n")


def compose_sprite_row(items, center_x, y, gap, img_loader):
    loaded = [(img_loader(path), w) for path, w in items]
    total_w = sum(w for _, w in loaded) + max(0, len(loaded) - 1) * gap
    cur_x = round(center_x - total_w / 2.0)
    placements = []
    for im, w in loaded:
        placements.append((im, cur_x, y))
        cur_x += w + gap
    return placements


def generate_previews_and_icon(bg_img, clock_metrics, sprite_metrics):
    norm = bg_img.copy()

    # YELLOW Zone: Weather icon (28x24) + 20°C + condition text CLEAR
    w_im = Image.open(os.path.join(ASSETS_DIR, "icons", "weather", "3.png")).convert("RGBA")
    norm.alpha_composite(w_im, (122, 81))
    t2 = Image.open(os.path.join(ASSETS_DIR, "data", "temp", "2.png")).convert("RGBA")
    t0 = Image.open(os.path.join(ASSETS_DIR, "data", "temp", "0.png")).convert("RGBA")
    td = Image.open(os.path.join(ASSETS_DIR, "data", "temp", "degc.png")).convert("RGBA")
    tx = 156
    for tim in (t2, t0, td):
        norm.alpha_composite(tim, (tx, 82))
        tx += tim.width + 1
    dn = ImageDraw.Draw(norm)
    f_cond = load_bold_font(11)
    dn.text((168, 113), "CLEAR", font=f_cond, fill=LCD_INK_SOFT + (255,), anchor="mm")

    # GREEN Zone: Circular Battery Radar Dial (10/12 + 84%)
    bdial = Image.open(os.path.join(ASSETS_DIR, "batt_dial", "10.png")).convert("RGBA")
    norm.alpha_composite(bdial, (253, 79))
    batt_items = [
        (os.path.join(ASSETS_DIR, "data", "batt", "8.png"), sprite_metrics["batt"]["8"]["w"]),
        (os.path.join(ASSETS_DIR, "data", "batt", "4.png"), sprite_metrics["batt"]["4"]["w"]),
        (os.path.join(ASSETS_DIR, "data", "batt", "pct.png"), sprite_metrics["batt"]["pct"]["w"]),
    ]
    for im, px, py in compose_sprite_row(batt_items, 326, 141, 1, lambda p: Image.open(p).convert("RGBA")):
        norm.alpha_composite(im, (px, py))

    # RED Zone: 2x2 Biometric Grid (HRV 34 | RHR 53 / BIO 61 | PAI 170)
    grid_slots = [
        (106, 136, "hrv", "34"),
        (192, 136, "rhr", "53"),
        (106, 182, "bio", "61"),
        (192, 182, "pai", "170"),
    ]
    for scx, sy, fkey, val in grid_slots:
        lbl_im = Image.open(os.path.join(ASSETS_DIR, "labels", f"{fkey}.png")).convert("RGBA")
        norm.alpha_composite(lbl_im, (scx - 37, sy))
        v_items = [
            (os.path.join(ASSETS_DIR, "data", "grid", f"{ch}.png"), sprite_metrics["grid"][ch]["w"])
            for ch in val
        ]
        for im, px, py in compose_sprite_row(v_items, scx, sy + 15, 1, lambda p: Image.open(p).convert("RGBA")):
            norm.alpha_composite(im, (px, py))

    # LOWER HERO: 24H + 10:09 + Live HR 72 (Zepp Store official preview time)
    m_im = Image.open(os.path.join(ASSETS_DIR, "mode", "24h.png")).convert("RGBA")
    norm.alpha_composite(m_im, (52, 260))

    chars = ["1", "0", ":", "0", "9"]
    gap_d, gap_c = 8, 8
    total_w = sum(clock_metrics["normal"][c]["w"] for c in chars) + gap_d * 2 + gap_c * 2
    cx = round(218 - total_w / 2.0)
    for i, c in enumerate(chars):
        fn = "colon.png" if c == ":" else f"{c}.png"
        gim = Image.open(os.path.join(ASSETS_DIR, "clock", fn)).convert("RGBA")
        norm.alpha_composite(gim, (cx, 250))
        cx += gim.width + (gap_c if i in (1, 2) else gap_d)

    # Live HR (72) under baked heart at cx=384, y=288
    h7 = Image.open(os.path.join(ASSETS_DIR, "data", "hr", "7.png")).convert("RGBA")
    h2 = Image.open(os.path.join(ASSETS_DIR, "data", "hr", "2.png")).convert("RGBA")
    hx = round(384 - (h7.width + h2.width + 1) / 2.0)
    norm.alpha_composite(h7, (hx, 288))
    norm.alpha_composite(h2, (hx + h7.width + 1, 288))

    # Bottom Date Strip: SAB (left of divider x=218) | 28 NOV (right of divider x=218)
    dm = sprite_metrics["date_norm"]
    wd_im = Image.open(os.path.join(ASSETS_DIR, "date_norm", "wd_6.png")).convert("RGBA")
    norm.alpha_composite(wd_im, (round(166 - wd_im.width / 2.0), 358))

    date_r = [
        (os.path.join(ASSETS_DIR, "date_norm", "d_2.png"), dm["d"]["2"]["w"], 1),
        (os.path.join(ASSETS_DIR, "date_norm", "d_8.png"), dm["d"]["8"]["w"], 7),
        (os.path.join(ASSETS_DIR, "date_norm", "m_11.png"), dm["m"]["11"]["w"], 0),
    ]
    total_dr = sum(w + g for _, w, g in date_r)
    dx = round(292 - total_dr / 2.0)
    for p, w, g in date_r:
        norm.alpha_composite(Image.open(p).convert("RGBA"), (dx, 358))
        dx += w + g

    cmask = Image.new("L", (480, 480), 0)
    ImageDraw.Draw(cmask).ellipse([0, 0, 479, 479], fill=255)
    norm_circ = Image.new("RGBA", (480, 480), (0, 0, 0, 0))
    norm_circ.paste(norm, (0, 0), cmask)
    norm_circ.save(os.path.join(PREVIEW_DIR, "preview_normal.png"))
    norm_circ.resize((324, 324), Image.Resampling.LANCZOS).save(os.path.join(ASSETS_DIR, "icon.png"))

    # AOD Preview (10:09)
    aod = Image.new("RGBA", (480, 480), (0, 0, 0, 255))
    aod_chars = ["1", "0", ":", "0", "9"]
    gap_d, gap_c = 8, 8
    total_w = sum(clock_metrics["aod"][c]["w"] for c in aod_chars) + gap_d * 2 + gap_c * 2
    cx = round((480 - total_w) / 2)
    for i, c in enumerate(aod_chars):
        fn = "colon.png" if c == ":" else f"{c}.png"
        gim = Image.open(os.path.join(ASSETS_DIR, "clock_aod", fn)).convert("RGBA")
        aod.alpha_composite(gim, (cx, 192))
        cx += gim.width + (gap_c if i in (1, 2) else gap_d)

    adm = sprite_metrics["date_aod"]
    aod_date_parts = [
        (os.path.join(ASSETS_DIR, "date_aod", "wd_6.png"), adm["wd"]["6"]["w"], 10),
        (os.path.join(ASSETS_DIR, "date_aod", "d_2.png"), adm["d"]["2"]["w"], 2),
        (os.path.join(ASSETS_DIR, "date_aod", "d_8.png"), adm["d"]["8"]["w"], 10),
        (os.path.join(ASSETS_DIR, "date_aod", "m_11.png"), adm["m"]["11"]["w"], 0),
    ]
    total_adw = sum(w + g for _, w, g in aod_date_parts)
    adx = round(240 - total_adw / 2.0)
    for p, w, g in aod_date_parts:
        aod.alpha_composite(Image.open(p).convert("RGBA"), (adx, 294))
        adx += w + g

    aod_circ = Image.new("RGBA", (480, 480), (0, 0, 0, 0))
    aod_circ.paste(aod, (0, 0), cmask)
    aod_circ.save(os.path.join(PREVIEW_DIR, "preview_aod.png"))

    sheet = Image.new("RGB", (1040, 560), (16, 18, 22))
    sd = ImageDraw.Draw(sheet)
    for bx in (260, 780):
        sd.ellipse([bx - 246, 34, bx + 246, 526], fill=(32, 34, 38), outline=(72, 76, 80), width=3)
    sheet.paste(norm_circ, (260 - 240, 280 - 240), norm_circ)
    sheet.paste(aod_circ, (780 - 240, 280 - 240), aod_circ)
    sheet.save(os.path.join(PREVIEW_DIR, "preview_illuminator.png"))


def main():
    print("Generating TR3X Illuminator (AE-1000W) clock glyphs...")
    clock_metrics = generate_clock_glyphs()
    print("Generating tightly cropped LCD data, labels, and date sprites...")
    sprite_metrics = generate_data_and_text_sprites()
    print("Generating weather and battery radar dial assets...")
    generate_icons()
    print("Generating ribbed AE-1000W 480x480 background...")
    bg_img = generate_background()
    print("Generating editor assets...")
    generate_editor_assets(bg_img)
    print("Writing watchface/glyphs.js...")
    write_glyphs_js(clock_metrics, sprite_metrics)
    print("Generating previews & icon...")
    generate_previews_and_icon(bg_img, clock_metrics, sprite_metrics)
    print("Done! All assets ready in:", ASSETS_DIR)


if __name__ == "__main__":
    main()
