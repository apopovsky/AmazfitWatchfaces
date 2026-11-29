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

# Vintage Casio World Timer Olive LCD Palette
CASE_BLACK = (0, 0, 0)
LCD_TOP = (182, 193, 151)
LCD_BOT = (168, 180, 138)
LCD_INK = (14, 18, 12)
LCD_INK_SOFT = (26, 32, 20)
LCD_TRIM = (186, 196, 164)
LCD_EMPTY = (34, 38, 30)
ICE_BLUE = (134, 192, 230)
ICE_SILVER = (224, 236, 246)
AOD_WHITE = (242, 242, 242)  # Pure neutral RGB565-safe white (R=G=B)

DAYS_ES = {
    1: "LUN", 2: "MAR", 3: "MIE", 4: "JUE", 5: "VIE", 6: "SAB", 7: "DOM",
}
MONTHS_ES = {
    1: "ENE", 2: "FEB", 3: "MAR", 4: "ABR", 5: "MAY", 6: "JUN",
    7: "JUL", 8: "AGO", 9: "SEP", 10: "OCT", 11: "NOV", 12: "DIC",
}

DATA_FIELDS = [
    ("hrv",   "HRV",  "66"),
    ("rhr",   "RHR",  "44"),
    ("bio",   "BIO",  "55"),
    ("pai",   "PAI",  "84"),
    ("steps", "STP",  "8420"),
    ("cal",   "CAL",  "420"),
    ("dist",  "KM",   "5.2"),
    ("spo2",  "SPO2", "98%"),
    ("alti",  "ALT",  "120"),
    ("batt",  "BAT",  "84%"),
]

BAR_FIELDS = [
    ("steps", "STEPS"),
    ("cal",   "KCAL"),
    ("pai",   "PAI"),
    ("dist",  "DIST"),
    ("spo2",  "SPO2"),
    ("batt",  "BATT"),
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


def load_bold_font(size, prefer_bahn=False, weight=700, width=100):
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


def chamfer_poly(x0, y0, x1, y1, c_top, c_bot=None):
    if c_bot is None:
        c_bot = c_top
    return [
        (x0 + c_top, y0), (x1 - c_top, y0),
        (x1, y0 + c_top), (x1, y1 - c_bot),
        (x1 - c_bot, y1), (x0 + c_bot, y1),
        (x0, y1 - c_bot), (x0, y0 + c_top),
    ]


def draw_sdf_lcd_panel(canvas_arr, mask_bool, y_min_px, y_max_px, fillet_px=3.5, s=4):
    """
    Render a sculpted LCD panel onto canvas_arr (HxWx4 uint8) from a boolean shape mask at supersampling s.
    Uses Euclidean distance transform for uniform-thickness inner dark rim, black gap, and outer hairline
    with smooth corner fillets (e.g. concentric bezel arcs and circular battery ring cradle).
    """
    if fillet_px > 0:
        # Morphological SDF closing/opening approximation to round sharp boolean intersection corners smoothly:
        # 1) Round convex corners: erode by r then dilate by r
        # 2) Round concave corners: dilate by r then erode by r
        r_s = fillet_px * s
        sdf0 = distance_transform_edt(~mask_bool) - distance_transform_edt(mask_bool)
        # Round convex vertices first (shrink, then expand)
        eroded = sdf0 <= -r_s
        sdf_convex = distance_transform_edt(~eroded) - distance_transform_edt(eroded)
        mask_rounded = sdf_convex <= r_s
        # Round concave vertices (expand, then shrink)
        sdf1 = distance_transform_edt(~mask_rounded) - distance_transform_edt(mask_rounded)
        dilated = sdf1 <= r_s
        sdf_concave = distance_transform_edt(~dilated) - distance_transform_edt(dilated)
        mask_final = sdf_concave <= -r_s
    else:
        mask_final = mask_bool

    # Final signed distance in 1x logical pixels (negative inside LCD, positive outside)
    sdf = (distance_transform_edt(~mask_final) - distance_transform_edt(mask_final)) / float(s)

    H, W, _ = canvas_arr.shape
    ys = np.arange(H, dtype=np.float32)[:, None]
    t = np.clip((ys - y_min_px * s) / max(1.0, (y_max_px - y_min_px) * s), 0.0, 1.0)
    lcd_r = (LCD_TOP[0] * (1.0 - t) + LCD_BOT[0] * t)
    lcd_g = (LCD_TOP[1] * (1.0 - t) + LCD_BOT[1] * t)
    lcd_b = (LCD_TOP[2] * (1.0 - t) + LCD_BOT[2] * t)

    # Anti-aliased band masks (0.35px transition width in 1x units)
    aa = 0.35
    in_panel = sdf <= 3.9

    # Base olive fill inside (sdf <= 0)
    # Inner dark rim: -2.2 <= sdf <= 0
    # Black gap: 0 < sdf <= 2.2
    # Outer trim: 2.2 < sdf <= 3.6
    def smoothstep(edge0, edge1, x):
        u = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
        return u * u * (3.0 - 2.0 * u)

    w_lcd = 1.0 - smoothstep(-2.2 - aa, -2.2 + aa, sdf)
    w_rim = smoothstep(-2.2 - aa, -2.2 + aa, sdf) * (1.0 - smoothstep(-aa, aa, sdf))
    w_gap = smoothstep(-aa, aa, sdf) * (1.0 - smoothstep(2.2 - aa, 2.2 + aa, sdf))
    w_trim = smoothstep(2.2 - aa, 2.2 + aa, sdf) * (1.0 - smoothstep(3.6 - aa, 3.6 + aa, sdf))
    alpha = 1.0 - smoothstep(3.6 - aa, 3.6 + aa, sdf)

    out_r = w_lcd * lcd_r + w_rim * LCD_INK[0] + w_gap * 8.0 + w_trim * LCD_TRIM[0]
    out_g = w_lcd * lcd_g + w_rim * LCD_INK[1] + w_gap * 10.0 + w_trim * LCD_TRIM[1]
    out_b = w_lcd * lcd_b + w_rim * LCD_INK[2] + w_gap * 8.0 + w_trim * LCD_TRIM[2]

    # Alpha-blend onto canvas_arr inside active bounding region
    idx = in_panel & (alpha > 0.005)
    a = alpha[idx]
    canvas_arr[idx, 0] = np.clip(out_r[idx] * a + canvas_arr[idx, 0] * (1.0 - a), 0, 255).astype(np.uint8)
    canvas_arr[idx, 1] = np.clip(out_g[idx] * a + canvas_arr[idx, 1] * (1.0 - a), 0, 255).astype(np.uint8)
    canvas_arr[idx, 2] = np.clip(out_b[idx] * a + canvas_arr[idx, 2] * (1.0 - a), 0, 255).astype(np.uint8)
    canvas_arr[idx, 3] = 255


def draw_curved_text(img, text, cx, cy, radius, font, color, char_angle_deg=3.25):
    """Render curved text centered at the top (-90 deg) of a circle."""
    total_ang = char_angle_deg * (len(text) - 1)
    start_ang = -90.0 - total_ang / 2.0
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        ang_deg = start_ang + i * char_angle_deg
        ang_rad = math.radians(ang_deg)
        glyph_im = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glyph_im)
        gd.text((60, 60), ch, font=font, fill=color, anchor="mm")
        rot = glyph_im.rotate(-(ang_deg + 90.0), resample=Image.Resampling.BICUBIC, expand=False)
        px = int(round(cx + radius * math.cos(ang_rad) - 60))
        py = int(round(cy + radius * math.sin(ang_rad) - 60))
        img.alpha_composite(rot, (px, py))


def render_7seg_glyph(ch, color_rgba, target_h, digit_w, thick_ratio=0.245, slant=0.095):
    """Render chunky Casio 7-segment glyph with flat outer vertical edges & 45-deg inner miters (no '1' spur)."""
    s = 4
    H = target_h * s
    if ch == ":":
        W = int(round(target_h * 0.25)) * s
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
            (x0 + gap, y0),
            (x0 + dw - gap, y0),
            (x0 + dw - t - gap * 0.4, y0 + t),
            (x0 + t + gap * 0.4, y0 + t),
        ],
        "d": [
            (x0 + t + gap * 0.4, y0 + dh - t),
            (x0 + dw - t - gap * 0.4, y0 + dh - t),
            (x0 + dw - gap, y0 + dh),
            (x0 + gap, y0 + dh),
        ],
        "g": [
            (x0 + t * 0.55, mid_y),
            (x0 + t * 1.10, mid_y - half_g),
            (x0 + dw - t * 1.10, mid_y - half_g),
            (x0 + dw - t * 0.55, mid_y),
            (x0 + dw - t * 1.10, mid_y + half_g),
            (x0 + t * 1.10, mid_y + half_g),
        ],
        "f": [
            (x0, y0 + gap * 0.6),
            (x0 + t, y0 + t + gap * 0.4),
            (x0 + t, mid_y - half_g - gap * 0.4),
            (x0 + t * 0.42, mid_y - gap * 0.55),
            (x0, mid_y - gap * 0.8),
        ],
        "b": [
            (x0 + dw - t, y0 + t + gap * 0.4) if ch != "1" else (x0 + dw - t, y0),
            (x0 + dw, y0 + gap * 0.6) if ch != "1" else (x0 + dw, y0),
            (x0 + dw, mid_y - gap * 0.8),
            (x0 + dw - t * 0.42, mid_y - gap * 0.55),
            (x0 + dw - t, mid_y - half_g - gap * 0.4),
        ],
        "e": [
            (x0, mid_y + gap * 0.8),
            (x0 + t * 0.42, mid_y + gap * 0.55),
            (x0 + t, mid_y + half_g + gap * 0.4),
            (x0 + t, y0 + dh - t - gap * 0.4),
            (x0, y0 + dh - gap * 0.6),
        ],
        "c": [
            (x0 + dw - t, mid_y + half_g + gap * 0.4),
            (x0 + dw - t * 0.42, mid_y + gap * 0.55),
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
        cx0 = max(0, bb[0] - pad_x)
        cx1 = min(W_full, bb[2] + pad_x)
        im = im.crop((cx0, 0, cx1, H))

    out_w = max(14, round(im.width / s))
    return im.resize((out_w, target_h), Image.Resampling.LANCZOS)


def render_cropped_glyph(text, rgb, size_px, stroke_px=0.5, pad_x=4, ref_char="0", pad_y=4):
    """Render tightly cropped proportional bold glyph sharing identical vertical baseline/height from ref_char."""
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
    nw = max(1, round(crop.width / s))
    nh = max(1, round(crop.height / s))
    return crop.resize((nw, nh), Image.Resampling.LANCZOS)


def generate_clock_glyphs():
    metrics = {"normal": {}, "aod": {}}
    norm_dir = os.path.join(ASSETS_DIR, "clock")
    aod_dir = os.path.join(ASSETS_DIR, "clock_aod")
    ensure_dir(norm_dir)
    ensure_dir(aod_dir)

    chars = list("0123456789") + [":"]
    for ch in chars:
        fname = "colon.png" if ch == ":" else f"{ch}.png"

        im_norm = render_7seg_glyph(ch, LCD_INK + (255,), target_h=80, digit_w=55, thick_ratio=0.245, slant=0.095)
        im_norm.save(os.path.join(norm_dir, fname))
        metrics["normal"][ch] = {"w": im_norm.width, "h": im_norm.height}

        im_aod = render_7seg_glyph(ch, AOD_WHITE + (255,), target_h=124, digit_w=78, thick_ratio=0.245, slant=0.095)
        im_aod.save(os.path.join(aod_dir, fname))
        metrics["aod"][ch] = {"w": im_aod.width, "h": im_aod.height}

    return metrics


def generate_data_and_text_sprites():
    """Generate tightly cropped bold sprites with {w, h} metrics for slots, temp, battery %, labels, and dates."""
    metrics = {}

    # 1. Main LCD slot & HR digits (data/lcd) - 31px bold (clean clearance from curved Slot 4 border)
    lcd_dir = os.path.join(ASSETS_DIR, "data", "lcd")
    ensure_dir(lcd_dir)
    metrics["lcd"] = {}
    for ch in "0123456789":
        im = render_cropped_glyph(ch, LCD_INK, 31, stroke_px=0.45, pad_x=4)
        im.save(os.path.join(lcd_dir, f"{ch}.png"))
        metrics["lcd"][ch] = {"w": im.width, "h": im.height}
    for key, sym in [("dot", "."), ("pct", "%"), ("dash", "-"), ("invalid", "--")]:
        im = render_cropped_glyph(sym, LCD_INK, 31, stroke_px=0.45, pad_x=4)
        im.save(os.path.join(lcd_dir, f"{key}.png"))
        metrics["lcd"][key] = {"w": im.width, "h": im.height}

    # 2. Compact LCD slot digits for 4-5 char values (data/lcd_sm) - 24px bold
    lcd_sm_dir = os.path.join(ASSETS_DIR, "data", "lcd_sm")
    ensure_dir(lcd_sm_dir)
    metrics["lcd_sm"] = {}
    for ch in "0123456789":
        im = render_cropped_glyph(ch, LCD_INK, 24, stroke_px=0.38, pad_x=4)
        im.save(os.path.join(lcd_sm_dir, f"{ch}.png"))
        metrics["lcd_sm"][ch] = {"w": im.width, "h": im.height}
    for key, sym in [("dot", "."), ("pct", "%"), ("dash", "-")]:
        im = render_cropped_glyph(sym, LCD_INK, 24, stroke_px=0.38, pad_x=4)
        im.save(os.path.join(lcd_sm_dir, f"{key}.png"))
        metrics["lcd_sm"][key] = {"w": im.width, "h": im.height}

    # 3. Temperature font (data/temp) - 34px bold with tight °C
    tdir = os.path.join(ASSETS_DIR, "data", "temp")
    ensure_dir(tdir)
    for ch in "0123456789":
        render_cropped_glyph(ch, LCD_INK, 34, stroke_px=0.5, pad_x=4).save(os.path.join(tdir, f"{ch}.png"))
    render_cropped_glyph("-", LCD_INK, 34, stroke_px=0.5, pad_x=4).save(os.path.join(tdir, "minus.png"))
    render_cropped_glyph("°C", LCD_INK, 32, stroke_px=0.45, pad_x=4).save(os.path.join(tdir, "degc.png"))
    render_cropped_glyph("--", LCD_INK, 32, stroke_px=0.45, pad_x=4).save(os.path.join(tdir, "invalid.png"))

    # 4. Battery ring % font (data/batt) - 23px bold olive-sage
    bdir = os.path.join(ASSETS_DIR, "data", "batt")
    ensure_dir(bdir)
    metrics["batt"] = {}
    for ch in "0123456789":
        im = render_cropped_glyph(ch, LCD_TOP, 23, stroke_px=0.32, pad_x=4)
        im.save(os.path.join(bdir, f"{ch}.png"))
        metrics["batt"][ch] = {"w": im.width, "h": im.height}
    for key, sym in [("pct", "%"), ("dash", "-")]:
        im = render_cropped_glyph(sym, LCD_TOP, 23, stroke_px=0.32, pad_x=4)
        im.save(os.path.join(bdir, f"{key}.png"))
        metrics["batt"][key] = {"w": im.width, "h": im.height}

    # 5. Fixed 76x20 bold labels for the 4 biometric slots (labels/)
    ldir = os.path.join(ASSETS_DIR, "labels")
    ensure_dir(ldir)
    s = 4
    f_lbl = load_bold_font(17 * s)
    for f_key, f_label, _ in DATA_FIELDS:
        lim = Image.new("RGBA", (76 * s, 20 * s), (0, 0, 0, 0))
        ImageDraw.Draw(lim).text((38 * s, 10 * s), f_label, font=f_lbl, fill=LCD_INK_SOFT + (255,),
                                 anchor="mm", stroke_width=int(0.25 * s), stroke_fill=LCD_INK_SOFT + (255,))
        lim.resize((76, 20), Image.Resampling.LANCZOS).save(os.path.join(ldir, f"{f_key}.png"))

    # 5b. Fixed 68x18 bold labels for configurable horizontal progress bar (bar_labels/)
    bldir = os.path.join(ASSETS_DIR, "bar_labels")
    ensure_dir(bldir)
    f_blbl = load_bold_font(15 * s)
    for b_key, b_label in BAR_FIELDS:
        blim = Image.new("RGBA", (68 * s, 18 * s), (0, 0, 0, 0))
        ImageDraw.Draw(blim).text((2 * s, 9 * s), b_label, font=f_blbl, fill=ICE_SILVER + (255,), anchor="lm")
        blim.resize((68, 18), Image.Resampling.LANCZOS).save(os.path.join(bldir, f"{b_key}.png"))

    # 6. Normal & AOD Spanish Date Sprite Sets (date_norm/ & date_aod/)
    for folder, rgb, size_px, stroke_px in [
        ("date_norm", LCD_INK, 24, 0.42),
        ("date_aod", AOD_WHITE, 39, 0.65),
    ]:
        ddir = os.path.join(ASSETS_DIR, folder)
        ensure_dir(ddir)
        metrics[folder] = {"wd": {}, "d": {}, "m": {}}
        for wd_idx, wd_str in DAYS_ES.items():
            im = render_cropped_glyph(wd_str, rgb, size_px, stroke_px=stroke_px, pad_x=4, ref_char="SAB")
            im.save(os.path.join(ddir, f"wd_{wd_idx}.png"))
            metrics[folder]["wd"][str(wd_idx)] = {"w": im.width, "h": im.height}
        for dch in "0123456789":
            im = render_cropped_glyph(dch, rgb, size_px, stroke_px=stroke_px, pad_x=4, ref_char="SAB")
            im.save(os.path.join(ddir, f"d_{dch}.png"))
            metrics[folder]["d"][dch] = {"w": im.width, "h": im.height}
        for m_idx, m_str in MONTHS_ES.items():
            im = render_cropped_glyph(m_str, rgb, size_px, stroke_px=stroke_px, pad_x=4, ref_char="SAB")
            im.save(os.path.join(ddir, f"m_{m_idx}.png"))
            metrics[folder]["m"][str(m_idx)] = {"w": im.width, "h": im.height}

    return metrics


def generate_icons():
    """Generate dark LCD silhouette weather icons (50x42), 7-bar battery (138x17), and 12-seg battery ring (118x118)."""
    icons_dir = os.path.join(ASSETS_DIR, "icons")
    ensure_dir(icons_dir)

    # 1. 29-State Retro Dark LCD Weather Silhouettes (50x42)
    wdir = os.path.join(icons_dir, "weather")
    ensure_dir(wdir)
    ink = LCD_INK + (255,)
    ink_soft = (42, 50, 36, 255)

    def draw_cloud(d, cx, cy, sc, color=ink):
        d.ellipse([cx - 14.5 * sc, cy - 5.5 * sc, cx + 2.5 * sc, cy + 11 * sc], fill=color)
        d.ellipse([cx - 6.5 * sc, cy - 13 * sc, cx + 11 * sc, cy + 6 * sc], fill=color)
        d.ellipse([cx + 2.5 * sc, cy - 5.5 * sc, cx + 16.5 * sc, cy + 11 * sc], fill=color)
        d.rounded_rectangle([cx - 13 * sc, cy + 1 * sc, cx + 15.5 * sc, cy + 11 * sc], radius=4 * sc, fill=color)

    def draw_sun(d, cx, cy, sc, color=ink):
        d.ellipse([cx - 7.8 * sc, cy - 7.8 * sc, cx + 7.8 * sc, cy + 7.8 * sc], fill=color)
        for a in range(0, 360, 45):
            r1, r2 = 10.5 * sc, 15.0 * sc
            rad = math.radians(a)
            d.line([cx + r1 * math.cos(rad), cy + r1 * math.sin(rad),
                    cx + r2 * math.cos(rad), cy + r2 * math.sin(rad)],
                   fill=color, width=max(2, int(2.7 * sc)))

    def draw_moon(d, cx, cy, sc, color=ink):
        d.ellipse([cx - 11 * sc, cy - 11 * sc, cx + 11 * sc, cy + 11 * sc], fill=color)
        d.ellipse([cx - 2 * sc, cy - 13 * sc, cx + 15 * sc, cy + 5 * sc], fill=(0, 0, 0, 0))

    def draw_rain(d, cx, cy, sc, count=3):
        for i in range(count):
            ox = cx - (count - 1) * 5.0 * sc + i * 10.0 * sc
            d.line([ox, cy + 11 * sc, ox - 2.8 * sc, cy + 17.5 * sc], fill=ink, width=max(2, int(2.6 * sc)))

    def draw_snow(d, cx, cy, sc, count=3):
        for i in range(count):
            ox = cx - (count - 1) * 5.0 * sc + i * 10.0 * sc
            d.ellipse([ox - 2.6 * sc, cy + 11 * sc, ox + 2.6 * sc, cy + 16.2 * sc], fill=ink)

    def draw_bolt(d, cx, cy, sc):
        pts = [(cx + 1 * sc, cy + 7 * sc), (cx - 4.5 * sc, cy + 13 * sc), (cx + 0.5 * sc, cy + 13 * sc),
               (cx - 2 * sc, cy + 19 * sc), (cx + 5.5 * sc, cy + 12 * sc), (cx + 0.5 * sc, cy + 12 * sc)]
        d.polygon(pts, fill=ink)

    for idx in range(29):
        sc = 4
        wim = Image.new("RGBA", (50 * sc, 42 * sc), (0, 0, 0, 0))
        wd = ImageDraw.Draw(wim)
        cx, cy = 25 * sc, 20 * sc
        if idx == 3:
            draw_sun(wd, cx, cy + 1 * sc, sc)
        elif idx == 28:
            draw_moon(wd, cx, cy + 1 * sc, sc)
        elif idx == 26:
            draw_moon(wd, cx + 6 * sc, cy - 4 * sc, sc * 0.72, ink_soft)
            draw_cloud(wd, cx - 1 * sc, cy + 2 * sc, sc * 0.92)
        elif idx == 27:
            draw_moon(wd, cx + 6 * sc, cy - 5 * sc, sc * 0.68, ink_soft)
            draw_cloud(wd, cx, cy - 1 * sc, sc * 0.88)
            draw_rain(wd, cx, cy - 1 * sc, sc * 0.88, 2)
        elif idx in (0, 4):
            draw_cloud(wd, cx, cy + 1 * sc, sc)
        elif idx in (1, 5, 7, 10, 18, 21, 24):
            draw_cloud(wd, cx, cy - 2 * sc, sc * 0.95)
            draw_rain(wd, cx, cy - 2 * sc, sc, 3 if idx in (7, 10, 18, 21, 24) else 2)
        elif idx in (2, 6, 8, 9, 16):
            draw_cloud(wd, cx, cy - 2 * sc, sc * 0.95)
            draw_snow(wd, cx, cy - 2 * sc, sc, 3)
        elif idx in (12, 19):
            draw_cloud(wd, cx, cy - 2 * sc, sc * 0.95)
            draw_rain(wd, cx - 2 * sc, cy - 2 * sc, sc, 2)
            draw_snow(wd, cx + 5 * sc, cy - 2 * sc, sc, 1)
        elif idx in (15, 20):
            draw_cloud(wd, cx, cy - 3 * sc, sc * 0.95)
            draw_bolt(wd, cx, cy - 3 * sc, sc)
        elif idx in (13, 14, 17, 11, 22, 23):
            for row in (-5.5, 0, 5.5):
                wd.rounded_rectangle([cx - 14 * sc, cy + row * sc - 1.6 * sc, cx + 14 * sc, cy + row * sc + 1.6 * sc],
                                     radius=1.6 * sc, fill=ink)
        else:
            draw_sun(wd, cx + 6.5 * sc, cy - 5 * sc, sc * 0.65, ink_soft)
            draw_cloud(wd, cx - 2 * sc, cy + 2 * sc, sc * 0.92)
        wim.resize((50, 42), Image.Resampling.LANCZOS).save(os.path.join(wdir, f"{idx}.png"))

    # 2. 7-Segment Horizontal Battery Bar (0..7 filled, 138x17 at x=132, y=140 -> right edge 270)
    s = 4
    bbar_dir = os.path.join(ASSETS_DIR, "batt_bar")
    ensure_dir(bbar_dir)
    for filled in range(8):
        bim = Image.new("RGBA", (138 * s, 17 * s), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bim)
        for i in range(7):
            bx = (1 + i * 19.5) * s
            bw = 16.5 * s
            if i < filled:
                bd.rectangle([bx, 1.5 * s, bx + bw, 15.5 * s], fill=LCD_TOP + (255,))
            else:
                bd.rectangle([bx, 1.5 * s, bx + bw, 15.5 * s], fill=(16, 18, 14, 255),
                             outline=LCD_TOP + (210,), width=int(1.6 * s))
        bim.resize((138, 17), Image.Resampling.LANCZOS).save(os.path.join(bbar_dir, f"{filled}.png"))

    # 3. 12-Segment Circular Battery Ring Gauge (0..12 filled, 118x118 at x=281, y=53 -> center 340, 112)
    bring_dir = os.path.join(ASSETS_DIR, "batt_ring")
    ensure_dir(bring_dir)
    S_ring = 118
    for filled in range(13):
        rim = Image.new("RGBA", (S_ring * s, S_ring * s), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rim)
        cx = cy = (S_ring * s) // 2
        r_outer = 53 * s
        r_seg_out = 47.5 * s
        r_seg_in = 32.5 * s

        rd.ellipse([cx - r_outer - 1.6 * s, cy - r_outer - 1.6 * s, cx + r_outer + 1.6 * s, cy + r_outer + 1.6 * s],
                   fill=(10, 12, 8, 255), outline=LCD_TRIM + (255,), width=int(1.6 * s))
        rd.arc([cx - r_outer + 1.5 * s, cy - r_outer + 1.5 * s, cx + r_outer - 1.5 * s, cy + r_outer - 1.5 * s],
               start=-70, end=22, fill=ICE_BLUE + (255,), width=int(2.4 * s))

        for seg in range(12):
            a0 = -90 + seg * 30 + 2.5
            a1 = -90 + (seg + 1) * 30 - 2.5
            seg_col = LCD_TOP + (255,) if seg < filled else LCD_EMPTY + (255,)
            rd.pieslice([cx - r_seg_out, cy - r_seg_out, cx + r_seg_out, cy + r_seg_out],
                        start=a0, end=a1, fill=seg_col)

        rd.ellipse([cx - r_seg_in, cy - r_seg_in, cx + r_seg_in, cy + r_seg_in],
                   fill=(10, 12, 10, 255), outline=LCD_TRIM + (210,), width=int(1.6 * s))
        rim.resize((S_ring, S_ring), Image.Resampling.LANCZOS).save(os.path.join(bring_dir, f"{filled}.png"))


def draw_heart_shape(draw, cx, cy, w, h, color):
    pts = []
    for deg in range(0, 360, 2):
        t = math.radians(deg)
        x = 16 * (math.sin(t) ** 3)
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * (w / 36.0), cy + y * (h / 35.0)))
    draw.polygon(pts, fill=color)


def generate_background():
    """Generate the 480x480 static World Timer retro LCD background with SDF-sculpted bezel-concentric panels."""
    s = 4
    S = 480 * s
    im = Image.new("RGBA", (S, S), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)

    # Outer concentric metallic bezel rings
    d.ellipse([5 * s, 5 * s, S - 6 * s, S - 6 * s], outline=(48, 52, 56, 255), width=2 * s)
    d.ellipse([15 * s, 15 * s, S - 16 * s, S - 16 * s], outline=(24, 28, 30, 255), width=1 * s)

    # Top curved ice-blue accent arcs + "WORLD TIMER" curved text
    arc_r = 207 * s
    arc_box = [240 * s - arc_r, 240 * s - arc_r, 240 * s + arc_r, 240 * s + arc_r]
    d.arc(arc_box, start=-138, end=-113, fill=ICE_BLUE + (255,), width=int(3.0 * s))
    d.arc(arc_box, start=-67, end=-42, fill=ICE_BLUE + (255,), width=int(3.0 * s))
    f_wt = load_bold_font(18 * s, prefer_bahn=True, weight=700, width=102)
    draw_curved_text(im, "WORLD TIMER", 240 * s, 240 * s, 207 * s, f_wt, ICE_BLUE + (255,), char_angle_deg=3.25)

    # Arc-aligned 6 ice-blue side ticks on left & right (following R=209..221 around 240,240)
    for yc in (219, 228, 237, 246, 255, 264):
        dy = yc - 240
        dx_in = math.sqrt(209.0 * 209.0 - dy * dy)
        dx_out = math.sqrt(221.0 * 221.0 - dy * dy)
        y0, y1 = (yc - 2.1) * s, (yc + 2.1) * s
        d.rounded_rectangle([(240 - dx_out) * s, y0, (240 - dx_in) * s, y1], radius=1.5 * s, fill=ICE_BLUE + (255,))
        d.rounded_rectangle([(240 + dx_in) * s, y0, (240 + dx_out) * s, y1], radius=1.5 * s, fill=ICE_BLUE + (255,))

    # Bottom ice-blue curved arcs flanking 4 slanted silver ticks (////)
    bot_r = 216 * s
    bot_box = [240 * s - bot_r, 240 * s - bot_r, 240 * s + bot_r, 240 * s + bot_r]
    d.arc(bot_box, start=66, end=80, fill=ICE_BLUE + (255,), width=int(3.0 * s))
    d.arc(bot_box, start=100, end=114, fill=ICE_BLUE + (255,), width=int(3.0 * s))
    for i in range(4):
        tx = (224 + i * 9) * s
        d.polygon([
            (tx + 3 * s, 451 * s), (tx + 6.5 * s, 451 * s),
            (tx + 3.5 * s, 463 * s), (tx, 463 * s),
        ], fill=ICE_SILVER + (255,))

    # Prepare pixel coordinate grids for SDF-sculpted panels
    canvas_arr = np.array(im)
    yy, xx = np.ogrid[:S, :S]
    r_center_sq = (xx - 240.0 * s) ** 2 + (yy - 240.0 * s) ** 2

    def poly_mask(pts_1x):
        m = Image.new("L", (S, S), 0)
        ImageDraw.Draw(m).polygon([(px * s, py * s) for px, py in pts_1x], fill=255)
        return np.array(m) > 127

    # 1. Upper-Left Weather Panel (84..270, 70..126) sculpted by concentric bezel arc R=204
    weather_base = poly_mask(chamfer_poly(84, 70, 270, 126, 8))
    weather_mask = weather_base & (r_center_sq <= (204.0 * s) ** 2)
    draw_sdf_lcd_panel(canvas_arr, weather_mask, 70, 126, fillet_px=3.0, s=s)

    # 2. Center Main Clock Panel (44..436, 172..306) with bezel-tangent shoulders,
    #    concentric bezel envelope R=205, AND smooth cradle notch around Battery Ring (340, 112, R=64)
    clock_poly = [
        (66, 172), (414, 172),
        (436, 204), (436, 286),
        (422, 306), (58, 306),
        (44, 286), (44, 204),
    ]
    clock_base = poly_mask(clock_poly) & (r_center_sq <= (205.0 * s) ** 2)
    cradle_sq = (xx - 340.0 * s) ** 2 + (yy - 112.0 * s) ** 2
    clock_mask = clock_base & (cradle_sq >= (64.0 * s) ** 2)
    draw_sdf_lcd_panel(canvas_arr, clock_mask, 172, 306, fillet_px=4.5, s=s)

    # 3. Lower 4-Slot Biometric Panel (48..432, 316..378) sculpted strictly concentric to bezel R=209
    slot_base = poly_mask(chamfer_poly(48, 316, 432, 378, 8, 8))
    slot_mask = slot_base & (r_center_sq <= (209.0 * s) ** 2)
    draw_sdf_lcd_panel(canvas_arr, slot_mask, 316, 378, fillet_px=4.5, s=s)

    # 4. Bottom Compact HR Pill (160..320, 389..433)
    hr_m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(hr_m).rounded_rectangle([160 * s, 389 * s, 320 * s, 433 * s], radius=22 * s, fill=255)
    draw_sdf_lcd_panel(canvas_arr, np.array(hr_m) > 127, 389, 433, fillet_px=0.0, s=s)

    # Convert back to PIL for crisp vector overlays (lines, sharp pointers, baked HR heart + BPM)
    im = Image.fromarray(canvas_arr, mode="RGBA")
    d = ImageDraw.Draw(im)

    # Sharp High-Contrast Side Pointers at y=192 (stopping 6px clear of shoulder trim!)
    d.polygon([(17 * s, 188.5 * s), (44 * s, 192 * s), (17 * s, 195.5 * s)], fill=ICE_SILVER + (255,))
    d.polygon([(463 * s, 188.5 * s), (436 * s, 192 * s), (463 * s, 195.5 * s)], fill=ICE_SILVER + (255,))

    # Date header lines & horizontal divider inside Main Clock
    d.line([(74 * s, 195 * s), (132 * s, 195 * s)], fill=LCD_INK + (255,), width=2 * s)
    d.line([(348 * s, 195 * s), (406 * s, 195 * s)], fill=LCD_INK + (255,), width=2 * s)
    d.line([(50 * s, 213 * s), (430 * s, 213 * s)], fill=LCD_INK + (255,), width=2 * s)

    # Vertical dividers inside 4-Slot Biometric Panel (centers [104, 194, 286, 376])
    for vx in (148, 240, 332):
        d.line([(vx * s, 324 * s), (vx * s, 370 * s)], fill=LCD_INK + (255,), width=2 * s)

    # Baked dark heart & bold BPM inside Bottom Compact HR Pill (160..320, 389..433)
    draw_heart_shape(d, 186 * s, 411 * s, 26 * s, 24 * s, LCD_INK + (255,))
    f_bpm = load_bold_font(17 * s)
    d.text((282 * s, 412 * s), "BPM", font=f_bpm, fill=LCD_INK + (255,), anchor="mm",
           stroke_width=int(0.32 * s), stroke_fill=LCD_INK + (255,))

    bg_final = im.resize((480, 480), Image.Resampling.LANCZOS)
    bg_final.save(os.path.join(ASSETS_DIR, "bg.png"))
    return bg_final


def generate_editor_assets(bg_img):
    """Generate clean in-place watchface editor assets for the 4 biometric slots and 1 horizontal bar."""
    edir = os.path.join(ASSETS_DIR, "editor")
    ensure_dir(edir)

    mask = bg_img.copy()
    mask.alpha_composite(Image.open(os.path.join(ASSETS_DIR, "bar_labels", "steps.png")).convert("RGBA"), (60, 140))
    mask.alpha_composite(Image.open(os.path.join(ASSETS_DIR, "batt_bar", "4.png")).convert("RGBA"), (132, 140))
    dim_overlay = Image.new("RGBA", (480, 480), (0, 0, 0, 140))
    mask = Image.alpha_composite(mask, dim_overlay)
    mask.save(os.path.join(edir, "mask.png"))

    fw, fh = 88, 62
    for prefix, border_col, bw in [
        ("select", (134, 192, 230, 255), 3),
        ("unselect", (140, 146, 134, 180), 2),
    ]:
        im = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle([1, 1, fw - 2, fh - 2], radius=10, outline=border_col, width=bw)
        im.save(os.path.join(edir, f"{prefix}.png"))

    bw_bar, bh_bar = 218, 29
    for prefix, border_col, bw in [
        ("select_bar", (134, 192, 230, 255), 3),
        ("unselect_bar", (140, 146, 134, 180), 2),
    ]:
        im = Image.new("RGBA", (bw_bar, bh_bar), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle([1, 1, bw_bar - 2, bh_bar - 2], radius=8, outline=border_col, width=bw)
        im.save(os.path.join(edir, f"{prefix}.png"))

    tips = Image.new("RGBA", (156, 30), (0, 0, 0, 0))
    ImageDraw.Draw(tips).rounded_rectangle([0, 0, 155, 29], radius=10, fill=(236, 240, 228, 248),
                                           outline=ICE_BLUE + (255,), width=2)
    tips.save(os.path.join(edir, "tips.png"))

    f_lbl = load_bold_font(15)
    f_val = load_bold_font(25)
    for f_key, f_label, f_sample in DATA_FIELDS:
        im = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([2, 2, fw - 3, fh - 3], radius=8, fill=LCD_TOP + (255,), outline=LCD_INK + (255,), width=2)
        d.text((fw // 2, 17), f_label, font=f_lbl, fill=LCD_INK_SOFT + (255,), anchor="mm")
        d.text((fw // 2, 42), f_sample, font=f_val, fill=LCD_INK + (255,), anchor="mm")
        im.save(os.path.join(edir, f"field_{f_key}.png"))

    f_blbl = load_bold_font(14)
    for b_key, b_label in BAR_FIELDS:
        im = Image.new("RGBA", (bw_bar, bh_bar), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([1, 1, bw_bar - 2, bh_bar - 2], radius=7, fill=(14, 16, 12, 255),
                            outline=LCD_TRIM + (210,), width=1)
        d.text((8, bh_bar // 2), b_label, font=f_blbl, fill=ICE_SILVER + (255,), anchor="lm")
        for seg in range(7):
            sx = 76 + seg * 19
            if seg < 5:
                d.rectangle([sx, 7, sx + 16, 22], fill=LCD_TOP + (255,))
            else:
                d.rectangle([sx, 7, sx + 16, 22], fill=(16, 18, 14, 255), outline=LCD_TOP + (210,), width=1)
        im.save(os.path.join(edir, f"bar_{b_key}.png"))


def write_glyphs_js(clock_metrics, sprite_metrics):
    all_metrics = {
        "normal": clock_metrics["normal"],
        "aod": clock_metrics["aod"],
        "lcd": sprite_metrics["lcd"],
        "lcd_sm": sprite_metrics["lcd_sm"],
        "batt": sprite_metrics["batt"],
        "date_norm": sprite_metrics["date_norm"],
        "date_aod": sprite_metrics["date_aod"],
    }
    js_lines = [
        "// Auto-generated by scripts/generate_assets.py",
        f"export const GLYPH_METRICS = {json.dumps(all_metrics, indent=2)}",
        "export const DATA_FIELDS = " + json.dumps(
            [{"key": k, "label": l, "sample": s} for k, l, s in DATA_FIELDS],
            indent=2,
        ),
        "export const BAR_FIELDS = " + json.dumps(
            [{"key": k, "label": l} for k, l in BAR_FIELDS],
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
    """Compose pixel-accurate 480x480 Normal + AOD previews testing real values (SAB 28 NOV, 31%, 14:11, 170)."""
    norm = bg_img.copy()

    # Weather icon + 32°C
    w_im = Image.open(os.path.join(ASSETS_DIR, "icons", "weather", "3.png")).convert("RGBA")
    norm.alpha_composite(w_im, (96, 77))
    t3 = Image.open(os.path.join(ASSETS_DIR, "data", "temp", "3.png")).convert("RGBA")
    t2 = Image.open(os.path.join(ASSETS_DIR, "data", "temp", "2.png")).convert("RGBA")
    td = Image.open(os.path.join(ASSETS_DIR, "data", "temp", "degc.png")).convert("RGBA")
    tx = 164
    for tim in (t3, t2, td):
        norm.alpha_composite(tim, (tx, 80))
        tx += tim.width + 1

    # Progress bar (STEPS 5/7) & Circular Battery ring (4/12 + 31%)
    blbl = Image.open(os.path.join(ASSETS_DIR, "bar_labels", "steps.png")).convert("RGBA")
    norm.alpha_composite(blbl, (60, 140))
    bbar = Image.open(os.path.join(ASSETS_DIR, "batt_bar", "5.png")).convert("RGBA")
    norm.alpha_composite(bbar, (132, 140))
    bring = Image.open(os.path.join(ASSETS_DIR, "batt_ring", "4.png")).convert("RGBA")
    norm.alpha_composite(bring, (281, 53))

    batt_items = [
        (os.path.join(ASSETS_DIR, "data", "batt", "3.png"), sprite_metrics["batt"]["3"]["w"]),
        (os.path.join(ASSETS_DIR, "data", "batt", "1.png"), sprite_metrics["batt"]["1"]["w"]),
        (os.path.join(ASSETS_DIR, "data", "batt", "pct.png"), sprite_metrics["batt"]["pct"]["w"]),
    ]
    for im, px, py in compose_sprite_row(batt_items, 340, 100, 1, lambda p: Image.open(p).convert("RGBA")):
        norm.alpha_composite(im, (px, py))

    # Spanish Date (SAB 28 NOV) centered at x=240, y=183
    dm = sprite_metrics["date_norm"]
    date_parts = [
        (os.path.join(ASSETS_DIR, "date_norm", "wd_6.png"), dm["wd"]["6"]["w"], 8),
        (os.path.join(ASSETS_DIR, "date_norm", "d_2.png"), dm["d"]["2"]["w"], 1),
        (os.path.join(ASSETS_DIR, "date_norm", "d_8.png"), dm["d"]["8"]["w"], 8),
        (os.path.join(ASSETS_DIR, "date_norm", "m_11.png"), dm["m"]["11"]["w"], 0),
    ]
    total_dw = sum(w + g for _, w, g in date_parts)
    dx = round(240 - total_dw / 2.0)
    for p, w, g in date_parts:
        norm.alpha_composite(Image.open(p).convert("RGBA"), (dx, 183))
        dx += w + g

    # Main 7-seg 14:11 optically centered at y=220
    chars = ["1", "4", ":", "1", "1"]
    gap_d, gap_c = 10, 10
    total_w = sum(clock_metrics["normal"][c]["w"] for c in chars) + gap_d * 2 + gap_c * 2
    cx = round((480 - total_w) / 2)
    for i, c in enumerate(chars):
        fn = "colon.png" if c == ":" else f"{c}.png"
        gim = Image.open(os.path.join(ASSETS_DIR, "clock", fn)).convert("RGBA")
        norm.alpha_composite(gim, (cx, 220))
        cx += gim.width + (gap_c if i in (1, 2) else gap_d)

    # 4 Biometric slots (testing real 170 in Slot 4 near curved border!)
    slot_centers = [104, 194, 286, 376]
    sample_vals = [("hrv", "34"), ("rhr", "53"), ("bio", "61"), ("pai", "170")]
    for scx, (fkey, val) in zip(slot_centers, sample_vals):
        lbl_im = Image.open(os.path.join(ASSETS_DIR, "labels", f"{fkey}.png")).convert("RGBA")
        norm.alpha_composite(lbl_im, (scx - 38, 322))
        v_items = [
            (os.path.join(ASSETS_DIR, "data", "lcd", f"{ch}.png"), sprite_metrics["lcd"][ch]["w"])
            for ch in val
        ]
        for im, px, py in compose_sprite_row(v_items, scx, 342, 1, lambda p: Image.open(p).convert("RGBA")):
            norm.alpha_composite(im, (px, py))

    # Compact Bottom HR Pill (84 tightly centered at x=229)
    hr_items = [
        (os.path.join(ASSETS_DIR, "data", "lcd", f"{ch}.png"), sprite_metrics["lcd"][ch]["w"])
        for ch in "84"
    ]
    for im, px, py in compose_sprite_row(hr_items, 229, 395, 1, lambda p: Image.open(p).convert("RGBA")):
        norm.alpha_composite(im, (px, py))

    cmask = Image.new("L", (480, 480), 0)
    ImageDraw.Draw(cmask).ellipse([0, 0, 479, 479], fill=255)
    norm_circ = Image.new("RGBA", (480, 480), (0, 0, 0, 0))
    norm_circ.paste(norm, (0, 0), cmask)
    norm_circ.save(os.path.join(PREVIEW_DIR, "preview_normal.png"))
    norm_circ.resize((100, 100), Image.Resampling.LANCZOS).save(os.path.join(ASSETS_DIR, "icon.png"))

    # AOD Preview (10:25 + SAB 28 NOV)
    aod = Image.new("RGBA", (480, 480), (0, 0, 0, 255))
    aod_chars = ["1", "0", ":", "2", "5"]
    gap_d, gap_c = 12, 12
    total_w = sum(clock_metrics["aod"][c]["w"] for c in aod_chars) + gap_d * 2 + gap_c * 2
    cx = round((480 - total_w) / 2)
    for i, c in enumerate(aod_chars):
        fn = "colon.png" if c == ":" else f"{c}.png"
        gim = Image.open(os.path.join(ASSETS_DIR, "clock_aod", fn)).convert("RGBA")
        aod.alpha_composite(gim, (cx, 146))
        cx += gim.width + (gap_c if i in (1, 2) else gap_d)

    adm = sprite_metrics["date_aod"]
    aod_date_parts = [
        (os.path.join(ASSETS_DIR, "date_aod", "wd_6.png"), adm["wd"]["6"]["w"], 14),
        (os.path.join(ASSETS_DIR, "date_aod", "d_2.png"), adm["d"]["2"]["w"], 2),
        (os.path.join(ASSETS_DIR, "date_aod", "d_8.png"), adm["d"]["8"]["w"], 14),
        (os.path.join(ASSETS_DIR, "date_aod", "m_11.png"), adm["m"]["11"]["w"], 0),
    ]
    total_adw = sum(w + g for _, w, g in aod_date_parts)
    adx = round(240 - total_adw / 2.0)
    for p, w, g in aod_date_parts:
        aod.alpha_composite(Image.open(p).convert("RGBA"), (adx, 300))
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
    sheet.save(os.path.join(PREVIEW_DIR, "preview_world_timer.png"))


def main():
    print("Generating World Timer v1.2.0 clock glyphs...")
    clock_metrics = generate_clock_glyphs()
    print("Generating tightly cropped LCD data, labels, and date sprites...")
    sprite_metrics = generate_data_and_text_sprites()
    print("Generating weather and battery assets...")
    generate_icons()
    print("Generating SDF-sculpted 480x480 background...")
    bg_img = generate_background()
    print("Generating editor assets...")
    generate_editor_assets(bg_img)
    print("Writing watchface/glyphs.js...")
    write_glyphs_js(clock_metrics, sprite_metrics)
    print("Generating previews & icon...")
    generate_previews_and_icon(bg_img, clock_metrics, sprite_metrics)
    print("Done! All v1.2.0 assets ready in:", ASSETS_DIR)


if __name__ == "__main__":
    main()
