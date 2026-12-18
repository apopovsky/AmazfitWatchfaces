import json
import math
import os
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets", "rocky")
WATCHFACE_DIR = os.path.join(BASE_DIR, "watchface")
PREVIEW_DIR = os.environ.get("PREVIEW_DIR", os.path.join(BASE_DIR, "preview"))
FONTS_DIR = os.path.join(BASE_DIR, "scripts", "fonts")

os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(WATCHFACE_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)

FONT_SEMI = os.path.join(FONTS_DIR, "BaiJamjuree-SemiBold.ttf")
FONT_MED = os.path.join(FONTS_DIR, "BaiJamjuree-Medium.ttf")
FONT_FALLBACK = r"C:\Windows\Fonts\bahnschrift.ttf"

# Dual-Light 3D Setup (Primary Top-Left Key Light + Subtle Bottom-Right Rim Bounce)
_L_RAW = np.array([-0.55, -0.70, 0.46], dtype=np.float32)
LIGHT_DIR = _L_RAW / np.linalg.norm(_L_RAW)
_H_RAW = LIGHT_DIR + np.array([0.0, 0.0, 1.0], dtype=np.float32)
HALF_DIR = _H_RAW / np.linalg.norm(_H_RAW)

_B_RAW = np.array([0.52, 0.66, 0.54], dtype=np.float32)
BACK_DIR = _B_RAW / np.linalg.norm(_B_RAW)
_BH_RAW = BACK_DIR + np.array([0.0, 0.0, 1.0], dtype=np.float32)
BACK_HALF = _BH_RAW / np.linalg.norm(_BH_RAW)

# Warm Bone-Silver Reflective LCD & Ink Palette
LCD_TOP = (238.0, 239.0, 235.0)
LCD_BOT = (206.0, 208.0, 203.0)
LCD_INK = (0, 0, 0)
LCD_GHOST = (34, 36, 33, 32)
AOD_WHITE = (248, 248, 248)
AOD_GHOST = (118, 118, 118, 255)

# 5 Multi-Tone Tactical Themes:
# Each theme defines (key, label_en, short_tip, card_label, label_sc, label_tc, trim_rgb, led_rgb, led_hex, day_rgb, day_hex)
ACCENT_THEMES = [
    ("orange", "Tactical Orange", "Theme: Orange",  "TACTICAL",    "经典战术", "經典戰術", (244, 132, 20),  (245, 58, 22),   0xF53A16, (255, 162, 36),  0xFFA224),
    ("amber",  "Desert Gold",     "Theme: Gold",    "DESERT GOLD", "沙漠金",   "沙漠金",   (238, 178, 36),  (255, 112, 20),  0xFF7014, (255, 212, 68),  0xFFD444),
    ("red",    "Crimson Stealth", "Theme: Crimson", "CRIMSON",     "暗影绯红", "暗影緋紅", (216, 46, 34),   (255, 72, 48),   0xFF4830, (255, 184, 76),  0xFFB84C),
    ("green",  "Emerald Ops",     "Theme: Emerald", "EMERALD OPS", "特种翠绿", "特種翠綠", (118, 198, 52),  (58, 236, 112),  0x3AEC70, (186, 255, 92),  0xBAFF5C),
    ("cyan",   "Cobalt Ice",      "Theme: Cobalt",  "COBALT ICE",  "钴蓝冰川", "鈷藍冰川", (46, 148, 238),  (0, 222, 255),   0x00DEFF, (148, 238, 255), 0x94EEFF),
]

DATA_FIELDS = [
    ("hrv",   "HRV",    "HRV",     "HRV",     "38"),
    ("rhr",   "RHR",    "静息心率", "靜息心率", "52"),
    ("bio",   "ENERGY", "能量",    "能量",    "60"),
    ("pai",   "PAI",    "PAI",     "PAI",     "84"),
    ("steps", "STEPS",  "步数",    "步數",    "8.4k"),
    ("cal",   "KCAL",   "热量",    "熱量",    "420"),
    ("dist",  "KM",     "距离",    "距離",    "5.2"),
    ("spo2",  "SPO2",   "血氧",    "血氧",    "98%"),
    ("alti",  "ALT",    "海拔",    "海拔",    "120"),
    ("batt",  "BATT",   "电量",    "電量",    "82%"),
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

# Full-Screen Layout Constants (480x480, no outer tick bezel!)
CX, CY = 240, 240
PWR_CX, PWR_CY = 346, 198
PWR_DIAL_SIZE = 114  # placed at (PWR_CX - 57, PWR_CY - 57) = (289, 141)
BTN_CX, BTN_CY = 71, 272
BTN_R = 21.5

SLOT_CENTERS = [128, 186, 244]
SLOT_VAL_Y = 88
SLOT_LBL_Y = 115

# Larger On-Watch Edit Mode Geometry (easier to tap & read, clears OS bottom '...' button)
EDIT_SLOT_CENTERS = [146, 240, 334]
EDIT_SLOT_W = 84
EDIT_SLOT_H = 74
EDIT_SLOT_Y = 82
EDIT_ACCENT_X = 102
EDIT_ACCENT_Y = 336
EDIT_ACCENT_W = 276
EDIT_ACCENT_H = 66
EDIT_TIPS_W = 228
EDIT_TIPS_H = 38

HR_CENTER_X = 134
HR_VAL_Y = 148
STEPS_BAR_X, STEPS_BAR_Y, STEPS_BAR_W, STEPS_BAR_H = 177, 165, 94, 18

DATE_PILL_X, DATE_PILL_Y, DATE_PILL_W, DATE_PILL_H = 58, 203, 198, 34

CLOCK_X = 106
CLOCK_Y = 298
CLOCK_DIGIT_W = 50
CLOCK_DIGIT_H = 78
CLOCK_COLON_W = 16
CLOCK_GAP = 5
CLOCK_COLON_GAP = 4

# Large Centered Casio-Style Outlined AOD Clock
AOD_DIGIT_W = 78
AOD_DIGIT_H = 120
AOD_COLON_W = 22
AOD_GAP = 8
AOD_CLOCK_Y = 182
AOD_DATE_Y = 126

SEC_X = 349
SEC_Y = 300
SEC_DIGIT_W = 21
SEC_DIGIT_H = 36
SEC_GAP = 3

LMH_X, LMH_Y, LMH_W, LMH_H = 290, 58, 116, 64
# Relative bar coordinates inside (LMH_X, LMH_Y): TOP=H, MID=M, BOT=L
# Left edge slopes parallel to upper LCD chamfer; right edge curves concentrically at r=201.0 parallel to truss window!
LMH_R_OUT = 201.0
LMH_BARS = [
    (5,  20, 4,  17),   # idx 0: H (top, y=63..78)
    (24, 39, 21, 34),   # idx 1: M (mid, y=82..97)
    (43, 58, 38, 51),   # idx 2: L (bot, y=101..116)
]


def _lmh_bar_polygon_1x(yt, yb, xlt, xlb, steps=10):
    """Return 1x watchface coordinates for an L/M/H bar with concentric curved outer-right edge."""
    pts = [(LMH_X + xlt, LMH_Y + yt)]
    for y_abs in np.linspace(LMH_Y + yt, LMH_Y + yb, steps):
        dy = y_abs - CY
        xr = CX + math.sqrt(max(1.0, LMH_R_OUT * LMH_R_OUT - dy * dy))
        pts.append((xr, float(y_abs)))
    pts.append((LMH_X + xlb, LMH_Y + yb))
    return pts

DAYS_EN = {1: "MON", 2: "TUE", 3: "WED", 4: "THU", 5: "FRI", 6: "SAT", 7: "SUN"}
MONTHS_EN = {
    1: "JAN", 2: "FEB", 3: "MAR", 4: "APR", 5: "MAY", 6: "JUN",
    7: "JUL", 8: "AUG", 9: "SEP", 10: "OCT", 11: "NOV", 12: "DEC",
}


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def _smoothstep(edge0, edge1, x):
    u = np.clip((x - edge0) / max(1e-6, (edge1 - edge0)), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def morph_fillet(mask_bool, r_px, s):
    """Smooth convex and concave corners via SDF morphological opening + closing."""
    r_s = r_px * s
    sdf0 = distance_transform_edt(~mask_bool) - distance_transform_edt(mask_bool)
    eroded = sdf0 <= -r_s
    sdf_c = distance_transform_edt(~eroded) - distance_transform_edt(eroded)
    opened = sdf_c <= r_s
    sdf1 = distance_transform_edt(~opened) - distance_transform_edt(opened)
    dilated = sdf1 <= r_s
    sdf_f = distance_transform_edt(~dilated) - distance_transform_edt(dilated)
    return sdf_f <= -r_s


def load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.truetype(FONT_FALLBACK, size)


def render_wide_text_img(text, font_path, size, color, stretch_x=1.16, tracking=0,
                         metallic=False, shadow=False, glow_rgb=None, bold_stroke=0):
    """Render stretched Eurostyle text to a tight cropped RGBA image with optional Heavy stroke, metallic sheen or LED glow."""
    f = load_font(font_path, size)
    widths = []
    for ch in text:
        bb = f.getbbox(ch)
        widths.append((bb[2] - bb[0]) if bb else size // 2)
    pad = int(size * 0.65) + bold_stroke * 2
    raw_w = sum(widths) + tracking * max(0, len(text) - 1) + pad * 2
    raw_h = int(size * 1.9) + pad * 2
    tmp = Image.new("RGBA", (raw_w, raw_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    x = pad
    by = raw_h // 2
    fill_col = color if len(color) == 4 else color + (255,)
    for idx, ch in enumerate(text):
        if bold_stroke > 0:
            d.text((x, by), ch, font=f, fill=fill_col, anchor="lm",
                   stroke_width=bold_stroke, stroke_fill=fill_col)
        else:
            d.text((x, by), ch, font=f, fill=fill_col, anchor="lm")
        x += widths[idx] + tracking
    bbox = tmp.getbbox()
    if not bbox:
        return Image.new("RGBA", (4, 4), (0, 0, 0, 0))
    crop = tmp.crop(bbox)
    new_w = max(1, int(round(crop.width * stretch_x)))
    stretched = crop.resize((new_w, crop.height), Image.Resampling.LANCZOS)

    if metallic:
        # Apply vertical brushed metallic gradient + top specular edge
        arr = np.array(stretched, dtype=np.float32)
        h_c, w_c, _ = arr.shape
        vy = np.linspace(0.0, 1.0, h_c, dtype=np.float32)[:, None]
        grad = 1.06 - 0.24 * vy + 0.08 * np.sin(vy * 9.0)
        for c in range(3):
            arr[:, :, c] = np.clip(arr[:, :, c] * grad, 0, 255)
        # Subtle bright top bevel from alpha gradient
        gy_a, _ = np.gradient(arr[:, :, 3] / 255.0)
        top_rim = np.clip(gy_a * 55.0, 0.0, 45.0)
        for c in range(3):
            arr[:, :, c] = np.clip(arr[:, :, c] + top_rim, 0, 255)
        stretched = Image.fromarray(arr.astype(np.uint8), mode="RGBA")

    pad_out = max(8, int(size * 0.35))
    out = Image.new("RGBA", (stretched.width + pad_out * 2, stretched.height + pad_out * 2), (0, 0, 0, 0))

    if glow_rgb is not None:
        gl = Image.new("RGBA", out.size, (0, 0, 0, 0))
        g_fill = Image.new("RGBA", stretched.size, glow_rgb + (135,))
        gl.paste(g_fill, (pad_out, pad_out), stretched.getchannel("A"))
        gl = gl.filter(ImageFilter.GaussianBlur(radius=max(2.0, size * 0.14)))
        out.alpha_composite(gl)

    if shadow:
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
        s_fill = Image.new("RGBA", stretched.size, (0, 0, 0, 165))
        off_x = max(1, int(round(size * 0.06)))
        off_y = max(2, int(round(size * 0.09)))
        sh.paste(s_fill, (pad_out + off_x, pad_out + off_y), stretched.getchannel("A"))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=max(1.2, size * 0.07)))
        out.alpha_composite(sh)

    out.alpha_composite(stretched, (pad_out, pad_out))
    return out


def draw_wide_text(canvas, text, cx, cy, font_path, size, color, stretch_x=1.16,
                   tracking=0, anchor="mm", metallic=False, shadow=False, glow_rgb=None, bold_stroke=0):
    im = render_wide_text_img(text, font_path, size, color, stretch_x=stretch_x,
                              tracking=tracking, metallic=metallic, shadow=shadow,
                              glow_rgb=glow_rgb, bold_stroke=bold_stroke)
    bbox = im.getbbox()
    if not bbox:
        return
    # Align using tight visual center while keeping shadow/glow margin intact
    vis_cx = (bbox[0] + bbox[2]) / 2.0
    vis_cy = (bbox[1] + bbox[3]) / 2.0
    if anchor == "mm":
        px = int(round(cx - vis_cx))
        py = int(round(cy - vis_cy))
    elif anchor == "lm":
        px = int(round(cx - bbox[0]))
        py = int(round(cy - vis_cy))
    elif anchor == "rm":
        px = int(round(cx - bbox[2]))
        py = int(round(cy - vis_cy))
    else:
        px, py = int(round(cx)), int(round(cy))
    canvas.alpha_composite(im, (px, py))


def add_lcd_ink_shadow(im_4x, dx_px=1.45, dy_px=1.95, shadow_alpha=0.23, blur_px=0.60, s=4):
    """Authentic reflective LCD backing drop-shadow behind dark liquid crystal segments."""
    arr = np.array(im_4x, dtype=np.float32)
    alpha = arr[:, :, 3] / 255.0
    if alpha.max() < 0.01:
        return im_4x
    H, W = alpha.shape
    sx = int(round(dx_px * s))
    sy = int(round(dy_px * s))
    shifted = np.zeros_like(alpha)
    if H > sy and W > sx:
        shifted[sy:, sx:] = alpha[:H - sy, :W - sx]
    if blur_px > 0:
        shifted = gaussian_filter(shifted, sigma=blur_px * s)
    sh_a = np.clip(shifted * shadow_alpha, 0.0, 1.0)
    fg_a = alpha
    out_a = fg_a + sh_a * (1.0 - fg_a)
    safe_a = np.maximum(out_a, 1e-6)
    out = np.zeros_like(arr, dtype=np.uint8)
    for c, sh_c in enumerate((22.0, 24.0, 20.0)):
        out[:, :, c] = np.clip((arr[:, :, c] * fg_a + sh_c * sh_a * (1.0 - fg_a)) / safe_a, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(out_a * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def _draw_outlined_poly_sdf(target_arr, pts, color_rgba, stroke_px, s=4):
    """Draw a razor-sharp hollow polygon with uniform inner stroke via 4x SDF (zero corner artifacts)."""
    H, W = target_arr.shape[:2]
    m_im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m_im).polygon(pts, fill=255)
    mask = np.array(m_im) > 127
    if not mask.any():
        return
    dist_in = distance_transform_edt(mask) / float(s)
    aa = 0.28
    inner_a = 1.0 - _smoothstep(stroke_px - aa, stroke_px + aa, dist_in)
    alpha = np.where(mask, inner_a, 0.0) * (color_rgba[3] / 255.0)
    a_u8 = np.clip(alpha * 255.0, 0, 255).astype(np.uint8)
    upd = a_u8 > target_arr[:, :, 3]
    target_arr[upd, 0] = color_rgba[0]
    target_arr[upd, 1] = color_rgba[1]
    target_arr[upd, 2] = color_rgba[2]
    target_arr[upd, 3] = a_u8[upd]


def render_7seg_digit(ch, w, h, ink_color, ghost_color=None, thick_ratio=0.174,
                      slant=0.055, is_aod=False, super_s=4):
    """Render high-detail chamfered G-Shock 7-segment digit with LCD backing drop-shadow or 4x SDF AOD outlines."""
    W = w * super_s
    H = h * super_s
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    t = H * thick_ratio
    gap = max(1.3 * super_s, t * 0.125)
    pad_x = max(1.8 * super_s, t * 0.16)
    pad_y = max(1.8 * super_s, t * 0.14)

    x0 = pad_x + H * slant * 0.48
    x1 = W - pad_x - H * slant * 0.48
    y0 = pad_y
    y1 = H - pad_y
    ym = (y0 + y1) / 2.0

    def skew(pt):
        px, py = pt
        return (px + (ym - py) * slant, py)

    ht = t / 2.0
    segs = {
        "a": [
            (x0 + gap + ht * 0.25, y0),
            (x1 - gap - ht * 0.25, y0),
            (x1 - gap - t * 0.86, y0 + t),
            (x0 + gap + t * 0.86, y0 + t),
        ],
        "d": [
            (x0 + gap + t * 0.86, y1 - t),
            (x1 - gap - t * 0.86, y1 - t),
            (x1 - gap - ht * 0.25, y1),
            (x0 + gap + ht * 0.25, y1),
        ],
        "g": [
            (x0 + gap + ht * 0.88, ym - ht),
            (x1 - gap - ht * 0.88, ym - ht),
            (x1 - gap - ht * 0.12, ym),
            (x1 - gap - ht * 0.88, ym + ht),
            (x0 + gap + ht * 0.88, ym + ht),
            (x0 + gap + ht * 0.12, ym),
        ],
        "f": [
            (x0, y0 + gap + ht * 0.25),
            (x0 + t, y0 + gap + t * 0.86),
            (x0 + t, ym - gap - ht * 0.68),
            (x0 + ht * 0.22, ym - gap * 0.30),
            (x0, ym - gap - ht * 0.18),
        ],
        "b": [
            (x1, y0 + gap + ht * 0.25),
            (x1, ym - gap - ht * 0.18),
            (x1 - ht * 0.22, ym - gap * 0.30),
            (x1 - t, ym - gap - ht * 0.68),
            (x1 - t, y0 + gap + t * 0.86),
        ],
        "e": [
            (x0, ym + gap + ht * 0.18),
            (x0 + ht * 0.22, ym + gap * 0.30),
            (x0 + t, ym + gap + ht * 0.68),
            (x0 + t, y1 - gap - t * 0.86),
            (x0, y1 - gap - ht * 0.25),
        ],
        "c": [
            (x1, ym + gap + ht * 0.18),
            (x1, y1 - gap - ht * 0.25),
            (x1 - t, y1 - gap - t * 0.86),
            (x1 - t, ym + gap + ht * 0.68),
            (x1 - ht * 0.22, ym + gap * 0.30),
        ],
    }

    active = SEG_MAP.get(ch, "")
    if ghost_color is not None and not is_aod:
        for s_name, pts in segs.items():
            if s_name not in active:
                d.polygon([skew(p) for p in pts], fill=ghost_color)

    if is_aod:
        # 4x SDF inner outlines: visible RGB565-safe ghost segments + bright crisp white active segments
        aod_arr = np.zeros((H, W, 4), dtype=np.uint8)
        for s_name, pts_raw in segs.items():
            if s_name not in active:
                _draw_outlined_poly_sdf(aod_arr, [skew(p) for p in pts_raw], AOD_GHOST, 2.35, s=super_s)
        for s_name in active:
            _draw_outlined_poly_sdf(aod_arr, [skew(p) for p in segs[s_name]], ink_color + (255,), 3.9, s=super_s)
        fg = Image.fromarray(aod_arr, mode="RGBA")
    else:
        fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        df = ImageDraw.Draw(fg)
        for s_name in active:
            df.polygon([skew(p) for p in segs[s_name]], fill=ink_color + (255,))
        fg = add_lcd_ink_shadow(fg, dx_px=1.35, dy_px=1.80, shadow_alpha=0.20, blur_px=0.50, s=super_s)

    img.alpha_composite(fg)
    return img.resize((w, h), Image.Resampling.LANCZOS)


def render_7seg_colon(w, h, ink_color, is_aod=False, super_s=4):
    W, H = w * super_s, h * super_s
    r = max(3 * super_s, int(W * 0.28))
    cx = W // 2
    if is_aod:
        arr = np.zeros((H, W, 4), dtype=np.uint8)
        for cy in (int(H * 0.34), int(H * 0.66)):
            pts = [
                (cx - r, cy - r),
                (cx + r, cy - r),
                (cx + r, cy + r),
                (cx - r, cy + r),
            ]
            _draw_outlined_poly_sdf(arr, pts, ink_color + (255,), 3.8, s=super_s)
        img = Image.fromarray(arr, mode="RGBA")
    else:
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        for cy in (int(H * 0.34), int(H * 0.66)):
            d.rounded_rectangle([cx - r, cy - r, cx + r, cy + r], radius=r // 3, fill=ink_color + (255,))
        img = add_lcd_ink_shadow(img, dx_px=1.25, dy_px=1.70, shadow_alpha=0.20, blur_px=0.45, s=super_s)
    return img.resize((w, h), Image.Resampling.LANCZOS)


def draw_3d_cup_bolt(arr, cx_1x, cy_1x, r_head_1x, s=3):
    """High-contrast 3D machined cup-head bolt seated inside a dual-lit counterbore collar."""
    H, W, _ = arr.shape
    cx = cx_1x * s
    cy = cy_1x * s
    rh = r_head_1x
    r_moat = rh + 1.8
    r_col = rh + 3.6
    pad = int(math.ceil((r_col + 1.5) * s))

    x0 = max(0, int(cx) - pad)
    x1 = min(W, int(cx) + pad + 1)
    y0 = max(0, int(cy) - pad)
    y1 = min(H, int(cy) + pad + 1)

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = (xx - cx) / float(s)
    dy = (yy - cy) / float(s)
    dist = np.sqrt(dx * dx + dy * dy)
    inv_d = 1.0 / np.maximum(dist, 1e-4)
    ux, uy = dx * inv_d, dy * inv_d
    rlit = ux * LIGHT_DIR[0] + uy * LIGHT_DIR[1]
    blit = ux * BACK_DIR[0] + uy * BACK_DIR[1]
    theta = np.arctan2(dy, dx)

    sub = arr[y0:y1, x0:x1].copy()
    base_lum = sub[:, :, 0]

    # 1. Raised counterbore collar
    u_col = np.clip((dist - (r_moat + r_col) * 0.5) / ((r_col - r_moat) * 0.5), -1.0, 1.0)
    col_prof = np.sqrt(np.clip(1.0 - u_col * u_col, 0.0, 1.0))
    col_lum = base_lum * 1.12 + col_prof * (
        28.0 + 62.0 * (np.clip(rlit * 0.7 + 0.3, 0.0, 1.0) ** 1.2)
        + 36.0 * (np.clip(-rlit * 0.6 + 0.4, 0.0, 1.0) ** 1.1)
    )
    col_w = _smoothstep(r_moat - 0.35, r_moat + 0.35, dist) * (1.0 - _smoothstep(r_col - 0.4, r_col + 0.4, dist))

    # 2. Pure-black counterbore moat
    moat_lum = 3.0 + 3.0 * np.clip(-rlit * 0.5 + 0.5, 0.0, 1.0)

    # 3. Toroidal brushed gunmetal bolt ring (r in 0.46*rh .. rh)
    r_cup = rh * 0.50
    u_ring = np.clip((dist - (r_cup + rh) * 0.5) / ((rh - r_cup) * 0.5), -1.0, 1.0)
    hnx = ux * u_ring * 0.82
    hny = uy * u_ring * 0.82
    hnz = np.sqrt(np.clip(1.0 - hnx * hnx - hny * hny, 0.1, 1.0))
    ndotl = np.clip(hnx * LIGHT_DIR[0] + hny * LIGHT_DIR[1] + hnz * LIGHT_DIR[2], 0.0, 1.0)
    ndoth = np.clip(hnx * HALF_DIR[0] + hny * HALF_DIR[1] + hnz * HALF_DIR[2], 0.0, 1.0)
    b_ndotl = np.clip(hnx * BACK_DIR[0] + hny * BACK_DIR[1] + hnz * BACK_DIR[2], 0.0, 1.0)
    aniso = 0.5 + 0.5 * np.cos(2.0 * (theta + 0.75))
    ring_lum = 24.0 + 68.0 * ndotl + 92.0 * (ndoth ** 12) + 34.0 * b_ndotl + 16.0 * aniso

    # 4. Sunken dark inner socket cup (dist < r_cup) with bottom-right inner wall catch-light
    cup_wall = np.exp(-(((dist - r_cup * 0.86) / (r_cup * 0.18)) ** 2))
    cup_lum = 7.0 + 10.0 * (dist / max(1e-4, r_cup)) + cup_wall * 46.0 * np.clip(-rlit, 0.0, 1.0)

    cup_w = 1.0 - _smoothstep(r_cup - 0.3, r_cup + 0.3, dist)
    head_lum = ring_lum * (1.0 - cup_w) + cup_lum * cup_w
    head_w = 1.0 - _smoothstep(rh - 0.3, rh + 0.3, dist)
    sock_w = 1.0 - _smoothstep(r_moat - 0.3, r_moat + 0.3, dist)

    inner = moat_lum * (1.0 - head_w) + head_lum * head_w
    out_lum = base_lum * (1.0 - col_w) + col_lum * col_w
    out_lum = out_lum * (1.0 - sock_w) + inner * sock_w

    for c in range(3):
        sub[:, :, c] = np.clip(out_lum, 0, 255)
    arr[y0:y1, x0:x1] = sub


def draw_warm_bronze_sensor_button(arr, cx_1x, cy_1x, r_1x, s=3):
    """Render the signature 3D warm champagne-bronze / brushed titanium circular sensor button."""
    H, W, _ = arr.shape
    cx, cy = cx_1x * s, cy_1x * s
    ro = r_1x
    r_bezel = ro + 4.5
    pad = int(math.ceil((r_bezel + 6.0) * s))

    x0 = max(0, int(cx) - pad)
    x1 = min(W, int(cx) + pad + 1)
    y0 = max(0, int(cy) - pad)
    y1 = min(H, int(cy) + pad + 1)

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = (xx - cx) / float(s)
    dy = (yy - cy) / float(s)
    dist = np.sqrt(dx * dx + dy * dy)
    inv_d = 1.0 / np.maximum(dist, 1e-4)
    ux, uy = dx * inv_d, dy * inv_d
    rlit = ux * LIGHT_DIR[0] + uy * LIGHT_DIR[1]
    blit = ux * BACK_DIR[0] + uy * BACK_DIR[1]
    theta = np.arctan2(dy, dx)

    sub = arr[y0:y1, x0:x1].copy()

    # 1. Directional outer drop shadow onto chassis & LCD
    sh_fall = _smoothstep(r_bezel - 0.5, r_bezel + 0.5, dist) * (1.0 - _smoothstep(r_bezel + 0.5, r_bezel + 5.5, dist))
    sh_dir = np.clip(0.55 - 0.55 * rlit, 0.15, 1.0)
    sh_mul = 1.0 - np.clip(sh_fall * sh_dir * 0.58, 0.0, 0.62)
    sub[:, :, :3] *= sh_mul[:, :, None]

    # 2. Dual-lit gunmetal outer bezel collar (ro .. r_bezel)
    r_trench = ro - 1.6
    u_bz = np.clip((dist - (ro + r_bezel) * 0.5) / ((r_bezel - ro) * 0.5), -1.0, 1.0)
    bnx, bny = ux * u_bz * 0.85, uy * u_bz * 0.85
    bnz = np.sqrt(np.clip(1.0 - bnx * bnx - bny * bny, 0.1, 1.0))
    b_ndotl = np.clip(bnx * LIGHT_DIR[0] + bny * LIGHT_DIR[1] + bnz * LIGHT_DIR[2], 0.0, 1.0)
    b_ndoth = np.clip(bnx * HALF_DIR[0] + bny * HALF_DIR[1] + bnz * HALF_DIR[2], 0.0, 1.0)
    b_back = np.clip(bnx * BACK_DIR[0] + bny * BACK_DIR[1] + bnz * BACK_DIR[2], 0.0, 1.0)
    bz_lum = 26.0 + 68.0 * b_ndotl + 96.0 * (b_ndoth ** 12) + 38.0 * b_back

    # 3. Pure-black inner seating moat (r_trench .. ro)
    trench_lum = 5.0 + 4.0 * np.clip(-rlit * 0.5 + 0.5, 0.0, 1.0)

    # 4. Concentric brushed warm champagne-bronze / titanium dome (dist <= r_trench)
    rn = np.clip(dist / max(1e-4, r_trench), 0.0, 1.0)
    slope = np.where(rn < 0.72, rn * 0.35, 0.252 + (rn - 0.72) * 1.95)
    cnx, cny = ux * slope, uy * slope
    cnz = np.sqrt(np.clip(1.0 - cnx * cnx - cny * cny, 0.12, 1.0))
    c_ndotl = np.clip(cnx * LIGHT_DIR[0] + cny * LIGHT_DIR[1] + cnz * LIGHT_DIR[2], 0.0, 1.0)
    c_ndoth = np.clip(cnx * HALF_DIR[0] + cny * HALF_DIR[1] + cnz * HALF_DIR[2], 0.0, 1.0)
    c_back = np.clip(cnx * BACK_DIR[0] + cny * BACK_DIR[1] + cnz * BACK_DIR[2], 0.0, 1.0)

    # Anisotropic radial brushing + fine concentric lathe micro-rings
    aniso = 0.5 + 0.5 * np.cos(2.0 * (theta + 0.72))
    lathe = 8.5 * np.sin(dist * 3.6) + 4.0 * np.cos(dist * 7.8)
    # Central dimple sheen
    core_boost = np.exp(-((rn / 0.38) ** 2)) * 22.0
    base_metal = (
        68.0 + 82.0 * aniso + 62.0 * c_ndotl + 95.0 * (c_ndoth ** 11)
        + 34.0 * c_back + lathe + core_boost
    )
    # Warm titanium / champagne steel metallic tint (subtle warm sheen, high-contrast brushed metal)
    micro_ang = 9.0 * np.sin(theta * 17.0) + 5.0 * np.cos(theta * 31.0)
    fine_lathe = 11.0 * np.sin(dist * 7.2) + 5.5 * np.cos(dist * 14.5)
    metal_hi = (
        46.0 + 96.0 * aniso + 68.0 * c_ndotl + 115.0 * (c_ndoth ** 13)
        + 36.0 * c_back + fine_lathe + micro_ang * 0.45 + core_boost
    )
    cap_r = np.clip(metal_hi * 1.03 + 4.0, 26.0, 248.0)
    cap_g = np.clip(metal_hi * 0.98, 24.0, 238.0)
    cap_b = np.clip(metal_hi * 0.95 - 2.0, 22.0, 232.0)

    w_cap = 1.0 - _smoothstep(r_trench - 0.3, r_trench + 0.3, dist)
    w_trench = _smoothstep(r_trench - 0.3, r_trench + 0.3, dist) * (1.0 - _smoothstep(ro - 0.3, ro + 0.3, dist))
    w_bz = _smoothstep(ro - 0.3, ro + 0.3, dist) * (1.0 - _smoothstep(r_bezel - 0.35, r_bezel + 0.35, dist))
    w_total = 1.0 - _smoothstep(r_bezel - 0.35, r_bezel + 0.35, dist)

    for idx_c, cap_ch in enumerate((cap_r, cap_g, cap_b)):
        btn_ch = cap_ch * w_cap + trench_lum * w_trench + bz_lum * w_bz
        sub[:, :, idx_c] = sub[:, :, idx_c] * (1.0 - w_total) + btn_ch * w_total

    arr[y0:y1, x0:x1] = np.clip(sub, 0, 255)


def draw_sdf_cavity(arr, mask_bool, y_min_px, y_max_px, fillet_px=4.0, s=3,
                    is_dark_pill=False, glass_sheen=True):
    """Carve a dual-lit 3D metallic-rimmed recessed LCD cavity or dark LED matrix pill."""
    mask_final = morph_fillet(mask_bool, fillet_px, s) if fillet_px > 0 else mask_bool
    sdf = (distance_transform_edt(~mask_final) - distance_transform_edt(mask_final)) / float(s)

    H, W, _ = arr.shape
    active = sdf <= 11.5
    ys_idx, xs_idx = np.where(active)
    if ys_idx.size == 0:
        return mask_final
    by0 = max(0, int(ys_idx.min()) - 2)
    by1 = min(H, int(ys_idx.max()) + 3)
    bx0 = max(0, int(xs_idx.min()) - 2)
    bx1 = min(W, int(xs_idx.max()) + 3)

    sdf_b = sdf[by0:by1, bx0:bx1]
    bh, bw = sdf_b.shape
    gy, gx = np.gradient(sdf_b)
    glen = np.sqrt(gx * gx + gy * gy) + 1e-6
    nx, ny = gx / glen, gy / glen
    ndotl_2d = nx * LIGHT_DIR[0] + ny * LIGHT_DIR[1]

    sub = arr[by0:by1, bx0:bx1].copy()

    # 1. Outer seating trench (3.6..4.8), lip catch-light (4.8..6.0) & drop shadow (4.6..10.5)
    trench = _smoothstep(3.4, 3.8, sdf_b) * (1.0 - _smoothstep(4.6, 5.0, sdf_b))
    lip_catch = _smoothstep(4.8, 5.2, sdf_b) * (1.0 - _smoothstep(5.9, 6.4, sdf_b))
    sh_fall = _smoothstep(4.4, 5.1, sdf_b) * (1.0 - _smoothstep(5.1, 10.5, sdf_b))
    dir_sh = np.clip(0.55 - 0.55 * ndotl_2d, 0.15, 1.0)
    out_sh = np.clip(sh_fall * dir_sh * 0.62, 0.0, 0.65)
    sub[:, :, :3] *= (1.0 - np.maximum(out_sh, trench * 0.80))[:, :, None]
    sub[:, :, :3] += ((8.0 + 18.0 * np.clip(-ndotl_2d * 0.6 + 0.4, 0.0, 1.0)) * lip_catch)[:, :, None]

    # 2. Interior surface (sdf <= -1.0)
    ys = np.arange(by0, by1, dtype=np.float32)[:, None]
    xs = np.arange(bx0, bx1, dtype=np.float32)[None, :]
    t_y = np.clip((ys - y_min_px * s) / max(1.0, (y_max_px - y_min_px) * s), 0.0, 1.0)
    t_x = np.clip((xs - bx0) / max(1.0, float(bw)), 0.0, 1.0)

    if is_dark_pill:
        # Deep glossy black LED window with subtle horizontal dot-matrix micro-scanlines
        scan = 1.6 * np.sin(ys * (math.pi / (1.5 * s)))
        in_r = np.broadcast_to(6.5 + scan, (bh, bw)).copy()
        in_g = np.broadcast_to(6.0 + scan, (bh, bw)).copy()
        in_b = np.broadcast_to(6.5 + scan, (bh, bw)).copy()
        # Subtle top glass reflection bar inside pill
        pill_glint = np.exp(-(((t_y - 0.16) / 0.10) ** 2)) * 12.0 * (1.0 - 0.4 * t_x)
        in_r += pill_glint
        in_g += pill_glint
        in_b += pill_glint
    else:
        t = np.clip(0.72 * t_y + 0.28 * t_x, 0.0, 1.0)
        in_r = LCD_TOP[0] * (1.0 - t) + LCD_BOT[0] * t
        in_g = LCD_TOP[1] * (1.0 - t) + LCD_BOT[1] * t
        in_b = LCD_TOP[2] * (1.0 - t) + LCD_BOT[2] * t

        # Polarizer micro-grain
        rng = np.random.default_rng(int(y_min_px * 100 + y_max_px))
        g_lo = rng.standard_normal((max(2, bh // 3), max(2, bw // 3))).astype(np.float32)
        grain = np.array(Image.fromarray(g_lo, mode="F").resize((bw, bh), Image.Resampling.BILINEAR), dtype=np.float32)
        in_r += grain * 2.0
        in_g += grain * 2.0
        in_b += grain * 1.9

        # Deep 3D directional inner wall cast shadow from top-left wall
        sh_dx = int(round(4.2 * s))
        sh_dy = int(round(5.4 * s))
        interior = (sdf_b <= -1.0).astype(np.float32)
        shifted = np.zeros_like(interior)
        if bh > sh_dy and bw > sh_dx:
            shifted[sh_dy:, sh_dx:] = interior[:bh - sh_dy, :bw - sh_dx]
        lit_int = gaussian_filter(shifted, sigma=2.6 * s)
        cast_sh = (1.0 - lit_int) * 0.38
        ao_dist = np.clip(-sdf_b - 1.0, 0.0, 9.0)
        wall_ao = (1.0 - _smoothstep(0.0, 5.0, ao_dist)) * 0.08
        shade = np.clip(1.0 - cast_sh - wall_ao, 0.50, 1.0)
        in_r *= shade
        in_g *= shade
        in_b *= shade

        if glass_sheen:
            sheen_band = np.exp(-(((t_y - 0.15 + 0.22 * t_x) / 0.13) ** 2)) * (1.0 - _smoothstep(0.10, 0.62, t_x))
            glint = np.exp(-(((t_x - 0.08) / 0.09) ** 2 + ((t_y - 0.09) / 0.09) ** 2))
            sheen = np.clip(sheen_band * 0.26 + glint * 0.34, 0.0, 0.48) * _smoothstep(0.0, 2.8, ao_dist)
            in_r += (250.0 - in_r) * sheen
            in_g += (251.0 - in_g) * sheen
            in_b += (248.0 - in_b) * sheen

    # 3. Pure-black inner gasket step [-1.0 .. +1.2] + Dual-lit metallic ridge [+1.2 .. +3.6]
    aa = 0.35
    w_in = 1.0 - _smoothstep(-1.0 - aa, -1.0 + aa, sdf_b)
    w_gask = _smoothstep(-1.0 - aa, -1.0 + aa, sdf_b) * (1.0 - _smoothstep(1.2 - aa, 1.2 + aa, sdf_b))
    w_bev = _smoothstep(1.2 - aa, 1.2 + aa, sdf_b) * (1.0 - _smoothstep(3.6 - aa, 3.6 + aa, sdf_b))
    alpha = 1.0 - _smoothstep(3.6 - aa, 3.6 + aa, sdf_b)

    gask_v = 3.0 + 7.0 * np.clip(-ndotl_2d * 0.5 + 0.5, 0.0, 1.0)

    u_ridge = np.clip((sdf_b - 2.4) / 1.2, -1.0, 1.0)
    r_nx, r_ny = nx * u_ridge * 0.85, ny * u_ridge * 0.85
    r_nz = np.sqrt(np.clip(1.0 - r_nx * r_nx - r_ny * r_ny, 0.08, 1.0))
    r_ndotl = np.clip(r_nx * LIGHT_DIR[0] + r_ny * LIGHT_DIR[1] + r_nz * LIGHT_DIR[2], 0.0, 1.0)
    r_ndoth = np.clip(r_nx * HALF_DIR[0] + r_ny * HALF_DIR[1] + r_nz * HALF_DIR[2], 0.0, 1.0)
    r_back = np.clip(r_nx * BACK_DIR[0] + r_ny * BACK_DIR[1] + r_nz * BACK_DIR[2], 0.0, 1.0)
    r_bh = np.clip(r_nx * BACK_HALF[0] + r_ny * BACK_HALF[1] + r_nz * BACK_HALF[2], 0.0, 1.0)
    bev_v = 24.0 + 62.0 * r_ndotl + 88.0 * (r_ndoth ** 12) + 34.0 * r_back + 42.0 * (r_bh ** 10)

    for idx_c, in_ch in enumerate((in_r, in_g, in_b)):
        panel_ch = in_ch * w_in + gask_v * w_gask + bev_v * w_bev
        sub[:, :, idx_c] = sub[:, :, idx_c] * (1.0 - alpha) + panel_ch * alpha

    arr[by0:by1, bx0:bx1] = np.clip(sub, 0, 255)
    return mask_final


def build_background_and_accents():
    """Generate 3x supersampled hyper-detailed 3D chassis (no outer bezel!) + 5 multi-tone overlays."""
    s = 3
    S = 480 * s
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    x1 = xx / float(s)
    y1 = yy / float(s)
    dx = x1 - CX
    dy = y1 - CY
    r = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)

    # 1. Multi-octave pebbled polymer textures (Tier 3 sunken floor & Tier 1/2 elevated armor)
    rng = np.random.default_rng(20261217)
    n1 = gaussian_filter(rng.standard_normal((S // 6, S // 6)).astype(np.float32), sigma=0.85)
    n2 = gaussian_filter(rng.standard_normal((S // 3, S // 3)).astype(np.float32), sigma=0.80)
    n3 = gaussian_filter(rng.standard_normal((S // 2, S // 2)).astype(np.float32), sigma=0.75)
    t1 = np.array(Image.fromarray(n1, mode="F").resize((S, S), Image.Resampling.BILINEAR))
    t2 = np.array(Image.fromarray(n2, mode="F").resize((S, S), Image.Resampling.BILINEAR))
    t3 = np.array(Image.fromarray(n3, mode="F").resize((S, S), Image.Resampling.BILINEAR))
    bump = 0.45 * t1 + 0.35 * t2 + 0.20 * t3

    gy_b, gx_b = np.gradient(bump)
    k_b = 2.8
    inv_b = 1.0 / np.sqrt(gx_b * gx_b * k_b * k_b + gy_b * gy_b * k_b * k_b + 1.0)
    bnx, bny, bnz = -gx_b * k_b * inv_b, -gy_b * k_b * inv_b, inv_b
    p_ndotl = np.clip(bnx * LIGHT_DIR[0] + bny * LIGHT_DIR[1] + bnz * LIGHT_DIR[2], 0.0, 1.0)
    p_ndoth = np.clip(bnx * HALF_DIR[0] + bny * HALF_DIR[1] + bnz * HALF_DIR[2], 0.0, 1.0)
    macro = np.clip(0.5 - 0.30 * (dx / 240.0) - 0.34 * (dy / 240.0), 0.0, 1.0)

    floor_lum = np.clip(8.0 + 8.0 * macro + 9.0 * p_ndotl + 8.0 * (p_ndoth ** 18) + bump * 2.0, 6.0, 28.0)
    armor_lum = np.clip(18.0 + 15.0 * macro + 16.0 * p_ndotl + 15.0 * (p_ndoth ** 16) + bump * 2.8, 15.0, 56.0)

    arr = np.stack([floor_lum, floor_lum, floor_lum], axis=-1).astype(np.float32)

    # 2. Sculpted Multi-Tier Tactical Perimeter Shroud & Middle-Left Armor Plate
    shroud_im = Image.new("L", (S, S), 0)
    sd = ImageDraw.Draw(shroud_im)
    # Top bridge for AMAZFIT + bolts
    sd.polygon([
        (110 * s, 0), (370 * s, 0),
        (336 * s, 54 * s), (288 * s, 58 * s),
        (192 * s, 58 * s), (144 * s, 54 * s),
    ], fill=255)
    # Bottom bridge for G-SHOCK
    sd.polygon([
        (124 * s, 414 * s), (356 * s, 414 * s),
        (376 * s, 479 * s), (104 * s, 479 * s),
    ], fill=255)
    # Middle-left raised armor plate framing Date Pill & Left Sensor Button
    sd.rounded_rectangle([26 * s, 194 * s, 272 * s, 247 * s], radius=12 * s, fill=255)
    # Left & Right lateral bumper bolsters (9 and 3 o'clock)
    sd.rounded_rectangle([0, 178 * s, 40 * s, 302 * s], radius=10 * s, fill=255)
    sd.rounded_rectangle([440 * s, 178 * s, 479 * s, 302 * s], radius=10 * s, fill=255)

    shroud_mask = (np.array(shroud_im) > 127) | (r >= 214.0)
    # Carve clearance around PWR turret
    dist_pwr = np.sqrt((x1 - PWR_CX) ** 2 + (y1 - PWR_CY) ** 2)
    shroud_mask = shroud_mask & (dist_pwr >= 79.0) & (r <= 239.8)
    shroud_mask = morph_fillet(shroud_mask, 5.5, s)

    sdf_sh = (distance_transform_edt(~shroud_mask) - distance_transform_edt(shroud_mask)) / float(s)
    gy_s, gx_s = np.gradient(sdf_sh)
    gl_s = np.sqrt(gx_s * gx_s + gy_s * gy_s) + 1e-6
    nx_s, ny_s = gx_s / gl_s, gy_s / gl_s
    ndotl_s2d = nx_s * LIGHT_DIR[0] + ny_s * LIGHT_DIR[1]

    # Cast shadow from raised armor onto sunken floor (sdf_sh in 0..8)
    sh_in = (1.0 - _smoothstep(0.0, 8.0, np.clip(sdf_sh, 0.0, 10.0))) * (sdf_sh > -0.2) * np.clip(0.55 - 0.50 * ndotl_s2d, 0.2, 1.0) * 0.58
    crease = (1.0 - _smoothstep(0.0, 1.8, np.clip(sdf_sh, 0.0, 3.0))) * (sdf_sh > -0.2) * 0.70
    floor_shaded = floor_lum * np.clip(1.0 - np.maximum(sh_in, crease), 0.18, 1.0)

    # 3D beveled inner edge on raised armor (sdf_sh in -4.2..0)
    in_bev = _smoothstep(-4.2, -3.6, sdf_sh) * (1.0 - _smoothstep(-0.3, 0.3, sdf_sh))
    u_ch = np.clip(-sdf_sh / 4.2, 0.0, 1.0)
    sl_s = np.sin(u_ch * math.pi) * 0.82
    cnx_s, cny_s = nx_s * sl_s, ny_s * sl_s
    cnz_s = np.sqrt(np.clip(1.0 - cnx_s * cnx_s - cny_s * cny_s, 0.12, 1.0))
    c_ndotl = np.clip(cnx_s * LIGHT_DIR[0] + cny_s * LIGHT_DIR[1] + cnz_s * LIGHT_DIR[2], 0.0, 1.0)
    c_ndoth = np.clip(cnx_s * HALF_DIR[0] + cny_s * HALF_DIR[1] + cnz_s * HALF_DIR[2], 0.0, 1.0)
    c_back = np.clip(cnx_s * BACK_DIR[0] + cny_s * BACK_DIR[1] + cnz_s * BACK_DIR[2], 0.0, 1.0)
    bev_boost = (-6.0 + 50.0 * c_ndotl + 48.0 * (c_ndoth ** 11) + 26.0 * c_back) * in_bev

    on_armor = 1.0 - _smoothstep(-0.35, 0.35, sdf_sh)
    comp_lum = floor_shaded * (1.0 - on_armor) + (armor_lum + bev_boost) * on_armor

    # Outer 360° molded separation trench (r = 228.5..231.2) + brushed outer rim blending into watch bezel (r = 231.2..239.5)
    inv_r = 1.0 / np.maximum(r, 1e-4)
    out_lit = (dx * inv_r) * LIGHT_DIR[0] + (dy * inv_r) * LIGHT_DIR[1]
    trench_w = _smoothstep(228.3, 228.8, r) * (1.0 - _smoothstep(230.9, 231.4, r))
    rim_lip = _smoothstep(231.2, 232.0, r) * (1.0 - _smoothstep(233.2, 234.5, r))
    rim_hi = (16.0 + 34.0 * np.clip(-out_lit * 0.6 + 0.4, 0.0, 1.0)) * rim_lip
    vignette = 1.0 - 0.35 * _smoothstep(234.0, 239.2, r)
    comp_lum = (comp_lum + rim_hi) * vignette
    comp_lum = comp_lum * (1.0 - trench_w) + 4.0 * trench_w

    for c in range(3):
        arr[:, :, c] = comp_lum

    # 3. 3D Louvered / Ribbed Side Cheeks (left & right lower flanks) + Diagonal Bottom Micro-Ribs
    rib_mask = ((x1 >= 22) & (x1 <= 54) | (x1 >= 426) & (x1 <= 458)) & (y1 >= 288) & (y1 <= 356) & (r <= 226)
    rib_wave = np.sin(y1 * (2.0 * math.pi / 6.5))
    for c in range(3):
        arr[:, :, c] = np.where(rib_mask, np.clip(arr[:, :, c] + 12.0 * rib_wave, 5.0, 72.0), arr[:, :, c])

    bot_rib = (y1 >= 432) & (y1 <= 466) & (r <= 226) & (np.abs(dx) <= 105)
    diag_wave = np.sin((x1 * 0.6 + y1) * (2.0 * math.pi / 5.0))
    for c in range(3):
        arr[:, :, c] = np.where(bot_rib, np.clip(arr[:, :, c] + 6.5 * diag_wave, 5.0, 56.0), arr[:, :, c])

    # 4. Four Corner Sunken Windows with 3D Metallic Diamond/Truss Lattice (42°, 138°, 222°, 318°)
    win_im = Image.new("L", (S, S), 0)
    truss_im = Image.new("L", (S, S), 0)
    wd = ImageDraw.Draw(win_im)
    td = ImageDraw.Draw(truss_im)
    for deg_c in (43, 137, 223, 317):
        pts_win = []
        for d_off in np.linspace(-13.5, 13.5, 16):
            a = math.radians(deg_c + d_off - 90)
            pts_win.append((CX * s + 225 * s * math.cos(a), CY * s + 225 * s * math.sin(a)))
        for d_off in np.linspace(13.5, -13.5, 16):
            a = math.radians(deg_c + d_off - 90)
            pts_win.append((CX * s + 210 * s * math.cos(a), CY * s + 210 * s * math.sin(a)))
        wd.polygon(pts_win, fill=255)

        # Criss-cross metallic triangular truss bars inside window
        steps_d = np.linspace(-13.0, 13.0, 7)
        for k in range(len(steps_d) - 1):
            a0 = math.radians(deg_c + steps_d[k] - 90)
            a1 = math.radians(deg_c + steps_d[k + 1] - 90)
            am = (a0 + a1) * 0.5
            p_in0 = (CX * s + 211 * s * math.cos(a0), CY * s + 211 * s * math.sin(a0))
            p_in1 = (CX * s + 211 * s * math.cos(a1), CY * s + 211 * s * math.sin(a1))
            p_out = (CX * s + 224 * s * math.cos(am), CY * s + 224 * s * math.sin(am))
            td.line([p_in0, p_out], fill=255, width=int(2.4 * s))
            td.line([p_out, p_in1], fill=255, width=int(2.4 * s))
            p_out0 = (CX * s + 224 * s * math.cos(a0), CY * s + 224 * s * math.sin(a0))
            td.line([p_out0, p_out], fill=255, width=int(1.8 * s))

    win_m = morph_fillet(np.array(win_im) > 127, 2.5, s)
    sdf_w = (distance_transform_edt(~win_m) - distance_transform_edt(win_m)) / float(s)
    # Deep dark recessed pocket + metallic rim
    in_win = sdf_w <= 0.0
    win_rim = (sdf_w > 0.0) & (sdf_w <= 2.2)
    truss_f = gaussian_filter((np.array(truss_im, dtype=np.float32) / 255.0), sigma=0.45 * s)
    gy_t, gx_t = np.gradient(truss_f)
    truss_lit = np.clip(48.0 - 95.0 * (gx_t * LIGHT_DIR[0] + gy_t * LIGHT_DIR[1]) * s, 18.0, 145.0)
    for c in range(3):
        arr[:, :, c] = np.where(win_rim, np.clip(arr[:, :, c] + 24.0, 20.0, 96.0), arr[:, :, c])
        pocket_val = 5.0 * (1.0 - truss_f) + truss_lit * truss_f
        arr[:, :, c] = np.where(in_win, pocket_val, arr[:, :, c])

    # 5. Unified 3D Recessed Dark Metallic Housing for the 3 H/M/L Bars (flush between LCD chamfer, truss & PWR)
    lmh_f_im = Image.new("L", (S, S), 0)
    ld = ImageDraw.Draw(lmh_f_im)
    # Build single continuous outer housing polygon spanning top of H to bottom of L with curved outer edge
    y_h0 = LMH_Y + LMH_BARS[0][0] - 2.2
    y_h1 = LMH_Y + LMH_BARS[-1][1] + 2.2
    xl_h0 = LMH_X + LMH_BARS[0][2] - 2.6
    xl_h1 = LMH_X + LMH_BARS[-1][3] - 2.6
    r_house = LMH_R_OUT + 2.4
    house_pts = [(xl_h0 * s, y_h0 * s)]
    for y_abs in np.linspace(y_h0, y_h1, 24):
        dy_h = y_abs - CY
        xr_h = CX + math.sqrt(max(1.0, r_house * r_house - dy_h * dy_h))
        house_pts.append((xr_h * s, float(y_abs) * s))
    house_pts.append((xl_h1 * s, y_h1 * s))
    ld.polygon(house_pts, fill=255)
    lmh_m = morph_fillet(np.array(lmh_f_im) > 127, 2.2, s)
    sdf_l = (distance_transform_edt(~lmh_m) - distance_transform_edt(lmh_m)) / float(s)
    gy_l, gx_l = np.gradient(sdf_l)
    gl_l = np.sqrt(gx_l * gx_l + gy_l * gy_l) + 1e-6
    nl_dot = (gx_l / gl_l) * LIGHT_DIR[0] + (gy_l / gl_l) * LIGHT_DIR[1]
    lmh_sh = _smoothstep(2.2, 2.8, sdf_l) * (1.0 - _smoothstep(2.8, 6.2, sdf_l)) * np.clip(0.5 - 0.5 * nl_dot, 0.15, 1.0)
    lmh_rim = _smoothstep(-0.3, 0.3, sdf_l) * (1.0 - _smoothstep(2.1, 2.6, sdf_l))
    lmh_in = 1.0 - _smoothstep(-0.3, 0.3, sdf_l)
    rim_val = np.clip(32.0 + 48.0 * np.clip(nl_dot * 0.65 + 0.35, 0.0, 1.0) + 18.0 * np.clip(-nl_dot, 0.0, 1.0), 14.0, 108.0)
    for c in range(3):
        arr[:, :, c] *= (1.0 - lmh_sh * 0.45)
        arr[:, :, c] = arr[:, :, c] * (1.0 - lmh_rim) + rim_val * lmh_rim
        arr[:, :, c] = arr[:, :, c] * (1.0 - lmh_in) + 7.0 * lmh_in

    # 6. Build Scalloped 4-Ear PWR Turret Mask with FLAT Horizontal Top Shoulder above PWR (like original!)
    turret_im = Image.new("L", (S, S), 0)
    tur_d = ImageDraw.Draw(turret_im)
    r_tur_main = 74.0
    tur_d.ellipse([
        (PWR_CX - r_tur_main) * s, (PWR_CY - r_tur_main) * s,
        (PWR_CX + r_tur_main) * s, (PWR_CY + r_tur_main) * s,
    ], fill=255)
    r_ear_pos = 67.5
    r_ear_rad = 15.5
    for deg in (45, 135, 225, 315):
        a = math.radians(deg)
        ecx = PWR_CX + r_ear_pos * math.cos(a)
        ecy = PWR_CY + r_ear_pos * math.sin(a)
        tur_d.ellipse([
            (ecx - r_ear_rad) * s, (ecy - r_ear_rad) * s,
            (ecx + r_ear_rad) * s, (ecy + r_ear_rad) * s,
        ], fill=255)
    # Subtle gently arched flat top bridge right above PWR with generous header margin above the letters
    y_flat_top = PWR_CY - 74.8  # 123.2 at center, arching down ~1.8px at +/-34px -> subtle organic crown like original
    top_arch_pts = []
    for ox in np.linspace(-35.0, 35.0, 19):
        u = ox / 35.0
        top_arch_pts.append(((PWR_CX + ox) * s, (y_flat_top + 1.8 * u * u) * s))
    tur_d.polygon(
        top_arch_pts + [((PWR_CX + 56) * s, (PWR_CY - 48) * s), ((PWR_CX - 56) * s, (PWR_CY - 48) * s)],
        fill=255,
    )
    y_arch_clip = y_flat_top + 1.8 * np.clip((x1 - PWR_CX) / 35.0, -1.0, 1.0) ** 2
    turret_raw = (np.array(turret_im) > 127) & (y1 >= y_arch_clip)
    turret_outer = morph_fillet(turret_raw, 4.0, s)
    sdf_tur_out = (distance_transform_edt(~turret_outer) - distance_transform_edt(turret_outer)) / float(s)

    # 7. Carve the 3 Recessed Cavities (Upper LCD, Dark Matrix Date Pill, Unified Weather+Clock LCD)
    # 7a. Upper-Left LCD Cavity (with angled top-right chamfer parallel to L/M/H & wider shoulders for 3-digit slots!)
    up_im = Image.new("L", (S, S), 0)
    ImageDraw.Draw(up_im).polygon([
        (108 * s, 75 * s),
        (263 * s, 75 * s),
        (290 * s, 115 * s),
        (290 * s, 191 * s),
        (78 * s, 191 * s),
        (52 * s, 159 * s),
        (74 * s, 108 * s),
    ], fill=255)
    up_mask = (np.array(up_im) > 127) & (r <= 199.5) & (sdf_tur_out >= 5.5)
    draw_sdf_cavity(arr, up_mask, 75, 191, fillet_px=5.0, s=s, is_dark_pill=False, glass_sheen=True)

    # 7b. Middle-Left Deep Recessed Matrix Date Pill
    dp_im = Image.new("L", (S, S), 0)
    ImageDraw.Draw(dp_im).rounded_rectangle([
        DATE_PILL_X * s, DATE_PILL_Y * s,
        (DATE_PILL_X + DATE_PILL_W) * s, (DATE_PILL_Y + DATE_PILL_H) * s,
    ], radius=7 * s, fill=255)
    dp_mask = (np.array(dp_im) > 127) & (sdf_tur_out >= 5.5)
    draw_sdf_cavity(arr, dp_mask, DATE_PILL_Y, DATE_PILL_Y + DATE_PILL_H,
                    fillet_px=3.0, s=s, is_dark_pill=True, glass_sheen=False)

    # 7c. Unified Weather + Main Hero Clock LCD Cavity (strictly r <= 200.0 so outer accent rails sit in dark channel)
    mn_im = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mn_im).rectangle([48 * s, 250 * s, 432 * s, 400 * s], fill=255)
    dist_btn = np.sqrt((x1 - BTN_CX) ** 2 + (y1 - BTN_CY) ** 2)
    mn_mask = (
        (np.array(mn_im) > 127)
        & (r <= 200.0)
        & (sdf_tur_out >= 5.0)
        & (dist_btn >= (BTN_R + 5.5))
        & ~((x1 < 76.0) & (y1 < 286.0))
    )
    draw_sdf_cavity(arr, mn_mask, 250, 400, fillet_px=5.5, s=s, is_dark_pill=False, glass_sheen=True)

    # 8. Render the 3D Scalloped 4-Bolt Brushed Gunmetal PWR Turret OVER Chassis & Adjacent LCD Edges
    # Wide directional cast shadow from raised turret onto adjacent chassis & main LCD
    sh_tur_dx = int(round(3.5 * s))
    sh_tur_dy = int(round(4.8 * s))
    tur_fl = turret_outer.astype(np.float32)
    tur_sh = np.zeros_like(tur_fl)
    tur_sh[sh_tur_dy:, sh_tur_dx:] = tur_fl[:-sh_tur_dy, :-sh_tur_dx]
    tur_sh_blur = gaussian_filter(tur_sh, sigma=3.8 * s) * (sdf_tur_out > 0.0)
    for c in range(3):
        arr[:, :, c] *= np.clip(1.0 - tur_sh_blur * 0.56, 0.28, 1.0)

    # Inner circular aperture of turret (r_in = 56.0)
    r_tur_in = 56.0
    tur_ring_mask = turret_outer & (dist_pwr >= r_tur_in)
    gy_to, gx_to = np.gradient(sdf_tur_out)
    gl_to = np.sqrt(gx_to * gx_to + gy_to * gy_to) + 1e-6
    nx_to, ny_to = gx_to / gl_to, gy_to / gl_to

    inv_pr = 1.0 / np.maximum(dist_pwr, 1e-4)
    pnx, pny = (x1 - PWR_CX) * inv_pr, (y1 - PWR_CY) * inv_pr
    pang = np.arctan2(y1 - PWR_CY, x1 - PWR_CX)

    # Brushed radial gunmetal surface + outer 3D bevel + inner 3D bevel
    aniso_p = 0.5 + 0.5 * np.cos(2.0 * (pang + 0.78))
    grooves_p = 3.2 * np.sin(dist_pwr * 3.1)
    # Outer slope (sdf_tur_out in -5.0..0) & inner slope (dist_pwr in 56..60.5)
    out_sl = (1.0 - _smoothstep(-5.2, 0.0, sdf_tur_out)) * 0.0  # flat interior
    u_out_b = np.clip((sdf_tur_out + 2.4) / 2.4, -1.0, 1.0)
    w_out_b = _smoothstep(-4.8, -4.2, sdf_tur_out) * (1.0 - _smoothstep(-0.2, 0.3, sdf_tur_out))
    u_in_b = np.clip((58.2 - dist_pwr) / 2.2, -1.0, 1.0)
    w_in_b = _smoothstep(55.7, 56.2, dist_pwr) * (1.0 - _smoothstep(60.0, 60.6, dist_pwr))

    tnx = nx_to * np.maximum(0.0, u_out_b + 0.5) * w_out_b * 0.85 - pnx * np.maximum(0.0, u_in_b + 0.5) * w_in_b * 0.85
    tny = ny_to * np.maximum(0.0, u_out_b + 0.5) * w_out_b * 0.85 - pny * np.maximum(0.0, u_in_b + 0.5) * w_in_b * 0.85
    # Gentle overall dome tilt across turret top face
    tnx += pnx * 0.22 * (1.0 - w_out_b - w_in_b)
    tny += pny * 0.22 * (1.0 - w_out_b - w_in_b)
    tnz = np.sqrt(np.clip(1.0 - tnx * tnx - tny * tny, 0.08, 1.0))

    t_ndotl = np.clip(tnx * LIGHT_DIR[0] + tny * LIGHT_DIR[1] + tnz * LIGHT_DIR[2], 0.0, 1.0)
    t_ndoth = np.clip(tnx * HALF_DIR[0] + tny * HALF_DIR[1] + tnz * HALF_DIR[2], 0.0, 1.0)
    t_back = np.clip(tnx * BACK_DIR[0] + tny * BACK_DIR[1] + tnz * BACK_DIR[2], 0.0, 1.0)
    tur_lum = np.clip(
        20.0 + 48.0 * t_ndotl + 68.0 * (t_ndoth ** 11) + 26.0 * t_back + 16.0 * aniso_p + grooves_p,
        12.0, 152.0,
    )

    w_tur = (1.0 - _smoothstep(-0.35, 0.35, sdf_tur_out)) * _smoothstep(r_tur_in - 0.35, r_tur_in + 0.35, dist_pwr)
    for c in range(3):
        arr[:, :, c] = arr[:, :, c] * (1.0 - w_tur) + tur_lum * w_tur

    # Inner brushed metallic chapter ring & dark gasket inside PWR aperture (r = 53.5..56.2)
    chap_w = _smoothstep(53.4, 53.9, dist_pwr) * (1.0 - _smoothstep(55.7, 56.2, dist_pwr))
    chap_lum = 52.0 + 75.0 * np.clip(-(pnx * LIGHT_DIR[0] + pny * LIGHT_DIR[1]) * 0.6 + 0.4, 0.0, 1.0)
    core_w = 1.0 - _smoothstep(53.3, 53.8, dist_pwr)
    for c in range(3):
        arr[:, :, c] = arr[:, :, c] * (1.0 - chap_w) + chap_lum * chap_w
        arr[:, :, c] = arr[:, :, c] * (1.0 - core_w) + 216.0 * core_w

    # 9. 3D Cup-Head Hex Bolts: 2 flanking AMAZFIT + 4 inside PWR Turret Ears
    draw_3d_cup_bolt(arr, 154, 38, 6.2, s=s)
    draw_3d_cup_bolt(arr, 326, 38, 6.2, s=s)
    for deg in (45, 135, 225, 315):
        a = math.radians(deg)
        draw_3d_cup_bolt(arr, PWR_CX + r_ear_pos * math.cos(a), PWR_CY + r_ear_pos * math.sin(a), 8.2, s=s)

    # 10. Signature Warm Champagne-Bronze Brushed Sensor Button
    draw_warm_bronze_sensor_button(arr, BTN_CX, BTN_CY, BTN_R, s=s)

    # Convert to PIL RGBA at 3x for etched LCD hairlines & 3D metallic typography
    bg_hi = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
    dh = ImageDraw.Draw(bg_hi)

    def etched_lcd_line(p0, p1, w_px=1.6):
        """Draw dark etched LCD line with subtle 1px bottom-right specular bevel highlight."""
        x0_l, y0_l = p0[0] * s, p0[1] * s
        x1_l, y1_l = p1[0] * s, p1[1] * s
        dh.line([(x0_l + 1.0 * s, y0_l + 1.2 * s), (x1_l + 1.0 * s, y1_l + 1.2 * s)],
                fill=(246, 247, 244, 155), width=max(1, int(w_px * s)))
        dh.line([(x0_l, y0_l), (x1_l, y1_l)],
                fill=(32, 34, 32, 235), width=max(1, int(w_px * s)))

    # Upper LCD horizontal & vertical splits
    etched_lcd_line((62, 137), (275, 137), 1.5)
    etched_lcd_line((168, 137), (168, 188), 1.5)

    # Angled divider between Weather shoulder and Main Clock LCD
    etched_lcd_line((98, 288), (260, 288), 1.6)
    etched_lcd_line((260, 288), (282, 253), 1.6)

    # Horizontal rule between AM/PM & alarm icon + active & ghost rules under seconds (strictly inside curved LCD walls!)
    etched_lcd_line((75, 320), (99, 320), 1.4)
    etched_lcd_line((349, 345), (393, 345), 1.5)
    dh.line([(349 * s, 357 * s), (387 * s, 357 * s)], fill=(34, 36, 33, 52), width=int(1.4 * s))
    dh.line([(349 * s, 368 * s), (379 * s, 368 * s)], fill=(34, 36, 33, 40), width=int(1.4 * s))

    # 3D Extruded Metallic Badges: AMAZFIT (top) & G-SHOCK (bottom)
    draw_wide_text(bg_hi, "AMAZFIT", CX * s, 38 * s, FONT_SEMI, 23 * s, (244, 246, 248),
                   stretch_x=1.20, tracking=1 * s, metallic=True, shadow=True)
    draw_wide_text(bg_hi, "G-SHOCK", CX * s, 430 * s, FONT_SEMI, 23 * s, (238, 240, 242),
                   stretch_x=1.24, tracking=2 * s, metallic=True, shadow=True)

    # Metallic silver H / M / L labels tightly aligned along the LCD chamfer & unified 3-bar housing
    draw_wide_text(bg_hi, "H", 278 * s, 70.5 * s, FONT_SEMI, 15.5 * s, (236, 238, 240), stretch_x=1.12, shadow=True)
    draw_wide_text(bg_hi, "M", 294 * s, 89.5 * s, FONT_SEMI, 15.5 * s, (236, 238, 240), stretch_x=1.12, shadow=True)
    draw_wide_text(bg_hi, "L", 310 * s, 108.5 * s, FONT_SEMI, 15.5 * s, (236, 238, 240), stretch_x=1.12, shadow=True)

    # PWR Turret Markings: subtly curved P-W-R along top arc with generous top margin inside flat shoulder
    for ch_p, ang_deg in (("P", -13.0), ("W", 0.0), ("R", 13.0)):
        a_rad = math.radians(-90.0 + ang_deg)
        px_p = PWR_CX + 63.0 * math.cos(a_rad)
        py_p = PWR_CY + 63.0 * math.sin(a_rad)
        tmp_ch = Image.new("RGBA", (32 * s, 32 * s), (0, 0, 0, 0))
        draw_wide_text(tmp_ch, ch_p, 16 * s, 16 * s, FONT_SEMI, 13 * s,
                       (238, 240, 242), stretch_x=1.18, shadow=True)
        rot_ch = tmp_ch.rotate(-ang_deg, expand=True, resample=Image.Resampling.BICUBIC)
        bg_hi.alpha_composite(rot_ch, (int(round(px_p * s - rot_ch.width / 2)), int(round(py_p * s - rot_ch.height / 2))))

    for txt, rot, ox in (("25", -90, 64), ("75", 90, -64)):
        tmp_t = Image.new("RGBA", (54 * s, 28 * s), (0, 0, 0, 0))
        draw_wide_text(tmp_t, txt, 27 * s, 14 * s, FONT_SEMI, 13 * s, (238, 240, 242),
                       stretch_x=1.14, shadow=True)
        rot_t = tmp_t.rotate(rot, expand=True, resample=Image.Resampling.BICUBIC)
        bg_hi.alpha_composite(rot_t, (int((PWR_CX + ox) * s - rot_t.width / 2), int(PWR_CY * s - rot_t.height / 2)))

    # Crisp white index pips on PWR turret bezel
    for deg in (-61, -119, -18, 18, 162, 198):
        a = math.radians(deg)
        x0_p = (PWR_CX + 61 * math.cos(a)) * s
        y0_p = (PWR_CY + 61 * math.sin(a)) * s
        x1_p = (PWR_CX + 66.5 * math.cos(a)) * s
        y1_p = (PWR_CY + 66.5 * math.sin(a)) * s
        dh.line([(x0_p, y0_p), (x1_p, y1_p)], fill=(224, 226, 228, 245), width=int(2.4 * s))

    # Static LCD Elements (with authentic LCD ink backing shadow!): Cohesive Left Heart+BPM Badge, STEPS, SEC
    lcd_ink_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    dl = ImageDraw.Draw(lcd_ink_layer)
    hx, hy = 84 * s, 155 * s
    hs = 8.2 * s
    heart_pts = []
    for i in range(44):
        t = 2 * math.pi * i / 44.0
        px = 16 * (math.sin(t) ** 3)
        py = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        heart_pts.append((hx + px * hs / 16.0, hy + py * hs / 16.0))
    dl.polygon(heart_pts, fill=LCD_INK + (255,))
    draw_wide_text(lcd_ink_layer, "BPM", 84 * s, 174 * s, FONT_SEMI, 11 * s, LCD_INK,
                   stretch_x=1.08, bold_stroke=int(0.40 * s))
    draw_wide_text(lcd_ink_layer, "STEPS", STEPS_BAR_X * s, 151 * s, FONT_SEMI, 13.5 * s, LCD_INK,
                   stretch_x=1.12, anchor="lm", bold_stroke=int(0.42 * s))
    draw_wide_text(lcd_ink_layer, "SEC", 371.5 * s, 287 * s, FONT_SEMI, 13.5 * s, LCD_INK,
                   stretch_x=1.14, bold_stroke=int(0.42 * s))

    lcd_ink_layer = add_lcd_ink_shadow(lcd_ink_layer, dx_px=0.95, dy_px=1.25, shadow_alpha=0.18, blur_px=0.40, s=s)
    bg_hi.alpha_composite(lcd_ink_layer)

    # Downsample to 480x480 and apply strict circular alpha mask (0 pixels outside r=239.0)
    bg_final = bg_hi.resize((480, 480), Image.Resampling.LANCZOS)
    yy1, xx1 = np.mgrid[0:480, 0:480].astype(np.float32)
    r1 = np.sqrt((xx1 - CX) ** 2 + (yy1 - CY) ** 2)
    mask1 = (np.clip((239.0 - r1) * 2.0, 0.0, 1.0) * 255).astype(np.uint8)
    bg_final.putalpha(Image.fromarray(np.minimum(np.array(bg_final.getchannel("A")), mask1), mode="L"))
    bg_final.save(os.path.join(ASSETS_DIR, "bg_base.png"), optimize=True)

    # 11. Generate 5 Multi-Tone 3D Relief-Painted Accent Overlays (Trim Color + Glowing LED Color!)
    accents_dir = os.path.join(ASSETS_DIR, "accents")
    ensure_dir(accents_dir)

    def _build_relief_paint_mask():
        """Build a 3x supersampled boolean mask of all sculpted bezel accent stripes with exact joins."""
        pm = Image.new("L", (S, S), 0)
        pd = ImageDraw.Draw(pm)

        def draw_arc_strip(r_mid, width_px, deg0, deg1, steps=64):
            r_out = r_mid + width_px * 0.5
            r_in = r_mid - width_px * 0.5
            pts = []
            for deg in np.linspace(deg0, deg1, steps):
                a = math.radians(deg)
                pts.append((CX * s + r_out * s * math.cos(a), CY * s + r_out * s * math.sin(a)))
            for deg in np.linspace(deg1, deg0, steps):
                a = math.radians(deg)
                pts.append((CX * s + r_in * s * math.cos(a), CY * s + r_in * s * math.sin(a)))
            pd.polygon(pts, fill=255)

        def draw_thick_polyline(pts_1x, width_px):
            """Draw a seamlessly mitered/rounded thick polyline in 3x coords."""
            r_cap = width_px * 0.5 * s
            pts_s = [(px * s, py * s) for (px, py) in pts_1x]
            w_s = int(round(width_px * s))
            for i in range(len(pts_s) - 1):
                pd.line([pts_s[i], pts_s[i + 1]], fill=255, width=w_s)
            for (px, py) in pts_s:
                pd.ellipse([px - r_cap, py - r_cap, px + r_cap, py + r_cap], fill=255)

        # 11a. Top-Left Sculpted Chamfer + Seamless Horizontal Bar into WATER 20BAR
        # Sample centerline along r=207.0 from 228° to 238.5° (where y=63.5 aligns with WATER 20BAR) then right to x=144
        r_tl = 207.0
        tl_pts = []
        for deg in np.linspace(228.5, 238.5, 24):
            a = math.radians(deg)
            tl_pts.append((CX + r_tl * math.cos(a), CY + r_tl * math.sin(a)))
        end_x, end_y = tl_pts[-1]
        tl_pts.append((end_x + 11.0, end_y))
        draw_thick_polyline(tl_pts, 4.4)

        # 11b. Upper-Left LCD Flank Rail (below top-left truss window, hugging upper LCD)
        draw_arc_strip(207.0, 4.2, 197.0, 214.0, steps=36)

        # 11c. Outward-Curved Stepped 3D Side Bumper Bars at 9 o'clock & 3 o'clock (bowed OUTWARD along bezel!)
        for center_deg in (180.0, 0.0):
            ang_offsets = np.linspace(-14.2, 14.2, 57)
            pts_out = []
            pts_in = []
            for doff in ang_offsets:
                ad = abs(doff)
                # Outer edge curves outward along bezel with raised central tab (r=225.2 mid, r=222.0 wings, chamfered tips)
                if ad <= 5.2:
                    ro = 225.2
                elif ad <= 7.4:
                    u = (ad - 5.2) / 2.2
                    ro = 225.2 * (1.0 - u) + 222.0 * u
                elif ad <= 12.2:
                    ro = 222.0
                else:
                    u = (ad - 12.2) / 2.0
                    ro = 222.0 * (1.0 - u) + 216.2 * u

                # Inner edge ALSO curves outward concentrically with a subtle central waist for authentic G-Shock profile
                ri = 215.6 - 0.6 * max(0.0, 1.0 - (ad / 12.0) ** 2)
                a = math.radians(center_deg + doff)
                pts_out.append((CX * s + ro * s * math.cos(a), CY * s + ro * s * math.sin(a)))
                pts_in.append((CX * s + ri * s * math.cos(a), CY * s + ri * s * math.sin(a)))
            pd.polygon(pts_out + list(reversed(pts_in)), fill=255)

        # 11d. Lower-Left & Lower-Right LCD Flank Rails (100% mirror-symmetric vertical + curved rails!)
        # Main LCD is bounded by x in [48..432] and r <= 200.0; +7.5px offset => x=40.5 / x=439.5 & r=207.5 (meet at y=297.1, 16.0°)
        r_flank = 207.5
        lr_pts = [(439.5, 257.0), (439.5, 297.1)]
        for deg in np.linspace(16.0, 39.0, 36):
            a = math.radians(deg)
            lr_pts.append((CX + r_flank * math.cos(a), CY + r_flank * math.sin(a)))
        draw_thick_polyline(lr_pts, 4.2)

        ll_pts = [(480.0 - px, py) for (px, py) in lr_pts]
        draw_thick_polyline(ll_pts, 4.2)

        # 11e. Bottom Accent Cheeks Flanking G-SHOCK (cleanly clearing G and K with crisp dark gap)
        draw_arc_strip(213.0, 4.2, 112.5, 124.5, steps=28)
        draw_arc_strip(213.0, 4.2, 55.5, 67.5, steps=28)

        # 11f. Sculpted Curved Bottom Center Bar at 6 o'clock (bowed outward along bottom rim with chamfered ends)
        bot_offsets = np.linspace(-12.5, 12.5, 45)
        b_out, b_in = [], []
        for doff in bot_offsets:
            ad = abs(doff)
            ro = 224.8 if ad <= 9.5 else 224.8 * (1.0 - (ad - 9.5) / 3.0) + 217.5 * ((ad - 9.5) / 3.0)
            ri = 216.8 + (1.2 if ad <= 3.0 else 1.2 * max(0.0, 1.0 - (ad - 3.0) / 2.2))
            a = math.radians(90.0 + doff)
            b_out.append((CX * s + ro * s * math.cos(a), CY * s + ro * s * math.sin(a)))
            b_in.append((CX * s + ri * s * math.cos(a), CY * s + ri * s * math.sin(a)))
        pd.polygon(b_out + list(reversed(b_in)), fill=255)

        return morph_fillet(np.array(pm) > 127, 0.9, s)

    paint_mask = _build_relief_paint_mask()
    paint_sdf = (distance_transform_edt(~paint_mask) - distance_transform_edt(paint_mask)) / float(s)
    gy_p, gx_p = np.gradient(paint_sdf)
    gl_p = np.sqrt(gx_p * gx_p + gy_p * gy_p) + 1e-6
    pnx_2d, pny_2d = gx_p / gl_p, gy_p / gl_p

    # Raised 3D domed enamel relief normal field
    dist_in = np.maximum(0.0, -paint_sdf)
    bevel_w = 2.35
    u_dom = np.clip(dist_in / bevel_w, 0.0, 1.0)
    slope_p = np.sqrt(np.clip(1.0 - u_dom * u_dom, 0.0, 1.0)) * 0.84
    pnx = pnx_2d * slope_p
    pny = pny_2d * slope_p
    pnz = np.sqrt(np.clip(1.0 - pnx * pnx - pny * pny, 0.12, 1.0))

    paint_ndotl = np.clip(pnx * LIGHT_DIR[0] + pny * LIGHT_DIR[1] + pnz * LIGHT_DIR[2], 0.0, 1.0)
    paint_ndoth = np.clip(pnx * HALF_DIR[0] + pny * HALF_DIR[1] + pnz * HALF_DIR[2], 0.0, 1.0)
    paint_back = np.clip(pnx * BACK_DIR[0] + pny * BACK_DIR[1] + pnz * BACK_DIR[2], 0.0, 1.0)
    paint_alpha = 1.0 - _smoothstep(-0.35, 0.35, paint_sdf)
    edge_ao = 0.78 + 0.22 * _smoothstep(0.0, 0.85, dist_in)

    # Offset drop shadow cast by raised relief paint onto dark polymer chassis
    sh_px_x, sh_px_y = int(round(1.6 * s)), int(round(2.1 * s))
    pm_fl = paint_mask.astype(np.float32)
    pm_sh = np.zeros_like(pm_fl)
    pm_sh[sh_px_y:, sh_px_x:] = pm_fl[:-sh_px_y, :-sh_px_x]
    sh_alpha = np.clip(gaussian_filter(pm_sh, sigma=1.35 * s) * 0.68, 0.0, 0.72) * (1.0 - paint_alpha)

    diffuse_fac = (0.54 + 0.56 * paint_ndotl + 0.16 * paint_back) * edge_ao
    spec_hi = 0.58 * (paint_ndoth ** 10)

    for key, _name, _short, _card, _sc, _tc, trim_rgb, led_rgb, _hex, _day_rgb, _day_hex in ACCENT_THEMES:
        ov_arr = np.zeros((S, S, 4), dtype=np.float32)
        out_a = paint_alpha + sh_alpha * (1.0 - paint_alpha)
        safe_a = np.maximum(out_a, 1e-6)
        for ch_i in range(3):
            base_c = float(trim_rgb[ch_i])
            lit_c = np.clip(base_c * diffuse_fac + (255.0 - base_c * 0.35) * spec_hi, 0.0, 255.0)
            ov_arr[:, :, ch_i] = (lit_c * paint_alpha) / safe_a
        ov_arr[:, :, 3] = np.clip(out_a * 255.0, 0.0, 255.0)

        ov = Image.fromarray(ov_arr.astype(np.uint8), mode="RGBA")
        od = ImageDraw.Draw(ov)
        led_c = led_rgb + (255,)

        # WATER 20BAR (3D embossed warm trim color, shifted slightly left for clean gap before H)
        draw_wide_text(ov, "WATER 20BAR", 207 * s, 63 * s, FONT_SEMI, 13 * s, trim_rgb,
                       stretch_x=1.18, tracking=1 * s, shadow=True)

        # PWR Turret Bottom "E" + Flanking Warning Pips in Secondary Glowing LED Color!
        draw_wide_text(ov, "E", PWR_CX * s, (PWR_CY + 64) * s, FONT_SEMI, 14 * s, led_rgb,
                       stretch_x=1.18, shadow=True, glow_rgb=led_rgb)
        for deg in (65, 115):
            a = math.radians(deg)
            x0_p = (PWR_CX + 61 * math.cos(a)) * s
            y0_p = (PWR_CY + 61 * math.sin(a)) * s
            x1_p = (PWR_CX + 66.5 * math.cos(a)) * s
            y1_p = (PWR_CY + 66.5 * math.sin(a)) * s
            od.line([(x0_p, y0_p), (x1_p, y1_p)], fill=led_c, width=int(2.6 * s))

        ov_final = ov.resize((480, 480), Image.Resampling.LANCZOS)
        ov_final.putalpha(Image.fromarray(np.minimum(np.array(ov_final.getchannel("A")), mask1), mode="L"))
        ov_final.save(os.path.join(accents_dir, f"{key}.png"), optimize=True)

    return bg_final


def generate_lmh_gauges():
    """Generate 4-state 3D SDF-beveled glowing LED acrylic lens sprites for H/M/L per theme."""
    s = 4
    W, H = LMH_W * s, LMH_H * s

    # Precompute 3 individual bar boolean masks & SDF bevel fields at 4x
    bar_data = []
    for (yt, yb, xlt, xlb) in LMH_BARS:
        poly_abs = _lmh_bar_polygon_1x(yt, yb, xlt, xlb, steps=12)
        poly_rel = [((px - LMH_X) * s, (py - LMH_Y) * s) for (px, py) in poly_abs]
        bm = Image.new("L", (W, H), 0)
        ImageDraw.Draw(bm).polygon(poly_rel, fill=255)
        mask = morph_fillet(np.array(bm) > 127, 0.8, s)
        sdf = (distance_transform_edt(~mask) - distance_transform_edt(mask)) / float(s)
        gy, gx = np.gradient(sdf)
        gl = np.sqrt(gx * gx + gy * gy) + 1e-6
        nx2, ny2 = gx / gl, gy / gl
        dist_in = np.maximum(0.0, -sdf)
        u_dom = np.clip(dist_in / 2.2, 0.0, 1.0)
        slope = np.sqrt(np.clip(1.0 - u_dom * u_dom, 0.0, 1.0)) * 0.80
        nx, ny = nx2 * slope, ny2 * slope
        nz = np.sqrt(np.clip(1.0 - nx * nx - ny * ny, 0.15, 1.0))
        ndotl = np.clip(nx * LIGHT_DIR[0] + ny * LIGHT_DIR[1] + nz * LIGHT_DIR[2], 0.0, 1.0)
        ndoth = np.clip(nx * HALF_DIR[0] + ny * HALF_DIR[1] + nz * HALF_DIR[2], 0.0, 1.0)
        alpha = 1.0 - _smoothstep(-0.35, 0.35, sdf)
        edge_ao = 0.72 + 0.28 * _smoothstep(0.0, 1.2, dist_in)
        bar_data.append((poly_rel, mask, alpha, ndotl, ndoth, edge_ao))

    for key, _n, _short, _card, _sc, _tc, _trim, led_rgb, _hex, _day_rgb, _day_hex in ACCENT_THEMES:
        out_dir = os.path.join(ASSETS_DIR, "lmh", key)
        ensure_dir(out_dir)

        for level in range(4):
            glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            gd = ImageDraw.Draw(glow)
            fg_arr = np.zeros((H, W, 4), dtype=np.float32)

            for idx, (poly_rel, _mask, alpha, ndotl, ndoth, edge_ao) in enumerate(bar_data):
                # Inverted fill: idx 2 = L (bottom, lit when level >= 1), idx 1 = M (level >= 2), idx 0 = H (level >= 3)
                bar_rank = 2 - idx
                if bar_rank < level:
                    gd.polygon(poly_rel, fill=led_rgb + (105,))
                    diff = (0.68 + 0.42 * ndotl) * edge_ao
                    spec = 0.46 * (ndoth ** 10)
                    for ch_i in range(3):
                        bc = float(led_rgb[ch_i])
                        col = np.clip(bc * diff + (255.0 - bc * 0.25) * spec, 0.0, 255.0)
                        fg_arr[:, :, ch_i] = fg_arr[:, :, ch_i] * (1.0 - alpha) + col * alpha
                else:
                    # Unlit dark smoked acrylic lens with subtle specular rim
                    unlit = np.clip((20.0 + 18.0 * ndotl) * edge_ao + 32.0 * (ndoth ** 10), 10.0, 72.0)
                    for ch_i in range(3):
                        fg_arr[:, :, ch_i] = fg_arr[:, :, ch_i] * (1.0 - alpha) + unlit * alpha
                fg_arr[:, :, 3] = np.maximum(fg_arr[:, :, 3], alpha * 255.0)

            glow = glow.filter(ImageFilter.GaussianBlur(radius=2.2 * s))
            comp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            comp.alpha_composite(glow)
            comp.alpha_composite(Image.fromarray(np.clip(fg_arr, 0, 255).astype(np.uint8), mode="RGBA"))
            comp.resize((LMH_W, LMH_H), Image.Resampling.LANCZOS).save(
                os.path.join(out_dir, f"{level}.png"), optimize=True
            )


def generate_pwr_dial():
    """Generate 11-state (0..10) 3D sunken radial PWR dial with directional turret wall cast shadow."""
    out_dir = os.path.join(ASSETS_DIR, "pwr_dial")
    ensure_dir(out_dir)
    size = PWR_DIAL_SIZE  # 114
    s = 4
    S = size * s
    c = S // 2
    r_out = 53 * s
    r_in = 33.0 * s

    # Precompute 3D directional turret inner wall shadow + radial metallic sheen
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    dx = (xx - c) / float(s)
    dy = (yy - c) / float(s)
    dist = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    aniso = 0.5 + 0.5 * np.cos(2.0 * (ang + 0.72))

    # Turret inner wall at r=53 casts shadow down-right (dx=+4.8, dy=+6.0)
    aperture = (dist <= 53.0).astype(np.float32)
    sh_x, sh_y = int(round(4.6 * s)), int(round(5.8 * s))
    shifted = np.zeros_like(aperture)
    shifted[sh_y:, sh_x:] = aperture[:-sh_y, :-sh_x]
    turret_cast = (1.0 - gaussian_filter(shifted, sigma=3.0 * s)) * 0.40
    rim_ao = (1.0 - _smoothstep(0.0, 4.5, np.clip(53.0 - dist, 0.0, 10.0))) * 0.10
    dial_shade = np.clip(1.0 - turret_cast - rim_ao, 0.48, 1.0)

    for level in range(11):
        img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        # Base metallic silver disc
        d.ellipse([c - r_out, c - r_out, c + r_out, c + r_out], fill=(224, 225, 222, 255))

        # 10 radial segments clockwise from 12 o'clock (-90 deg)
        for seg in range(10):
            a0 = -90 + seg * 36 + 2.1
            a1 = -90 + (seg + 1) * 36 - 2.1
            if seg < level:
                # 3D dark anodized charcoal wedge with subtle outer rim highlight
                d.pieslice([c - r_out + 5, c - r_out + 5, c + r_out - 5, c + r_out - 5],
                           start=a0, end=a1, fill=(32, 34, 36, 255))
                d.pieslice([c - r_out + 9, c - r_out + 9, c + r_out - 9, c + r_out - 9],
                           start=a0 + 0.6, end=a1 - 0.6, fill=(44, 46, 48, 255))
            else:
                # Inactive brushed silver-white wedge
                d.pieslice([c - r_out + 5, c - r_out + 5, c + r_out - 5, c + r_out - 5],
                           start=a0, end=a1, fill=(198, 200, 196, 255))

        # Central raised circular LCD hub for "82%"
        d.ellipse([c - r_in - int(2.2 * s), c - r_in - int(2.2 * s),
                   c + r_in + int(2.2 * s), c + r_in + int(2.2 * s)], fill=(234, 235, 232, 255))
        d.ellipse([c - r_in, c - r_in, c + r_in, c + r_in], fill=(230, 232, 228, 255),
                  outline=(34, 36, 36, 255), width=int(1.8 * s))

        # Apply 3D turret wall cast shadow + subtle anisotropic metallic sheen in NumPy
        arr = np.array(img, dtype=np.float32)
        in_ring = (dist >= 33.5) & (dist <= 52.5)
        sheen_boost = np.where(in_ring, (aniso - 0.5) * 18.0, 0.0)
        for ch_i in range(3):
            arr[:, :, ch_i] = np.clip((arr[:, :, ch_i] + sheen_boost) * dial_shade, 0, 255)
        # Clip cleanly to r <= 53.2
        alpha_c = np.clip((53.4 - dist) * 2.5, 0.0, 1.0) * (arr[:, :, 3] / 255.0)
        arr[:, :, 3] = np.clip(alpha_c * 255.0, 0, 255)

        Image.fromarray(arr.astype(np.uint8), mode="RGBA").resize(
            (size, size), Image.Resampling.LANCZOS
        ).save(os.path.join(out_dir, f"{level}.png"), optimize=True)


def generate_steps_bar():
    """Generate 11-state (0..10) 10-segment horizontal STEPS bar with LCD ink shadow & ghost cells."""
    out_dir = os.path.join(ASSETS_DIR, "steps_bar")
    ensure_dir(out_dir)
    s = 4
    W, H = STEPS_BAR_W * s, STEPS_BAR_H * s
    seg_w = 6.3 * s
    gap = 2.8 * s

    for level in range(11):
        ghost = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(ghost)
        fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fg)
        for i in range(10):
            x0 = int(round(i * (seg_w + gap)))
            x1 = int(round(x0 + seg_w))
            box = [x0, int(1.2 * s), x1, H - int(2.0 * s)]
            if i < level:
                fd.rounded_rectangle(box, radius=int(1.2 * s), fill=LCD_INK + (255,))
            else:
                gd.rounded_rectangle(box, radius=int(1.2 * s), fill=(34, 36, 33, 62))
        fg = add_lcd_ink_shadow(fg, dx_px=1.1, dy_px=1.5, shadow_alpha=0.22, blur_px=0.45, s=s)
        ghost.alpha_composite(fg)
        ghost.resize((STEPS_BAR_W, STEPS_BAR_H), Image.Resampling.LANCZOS).save(
            os.path.join(out_dir, f"{level}.png"), optimize=True
        )


def generate_clock_sprites():
    """Generate 7-segment Normal clock (with ghost & LCD shadow), AOD clock, and Seconds."""
    norm_dir = os.path.join(ASSETS_DIR, "clock")
    aod_dir = os.path.join(ASSETS_DIR, "clock_aod")
    sec_dir = os.path.join(ASSETS_DIR, "clock_sec")
    for d in (norm_dir, aod_dir, sec_dir):
        ensure_dir(d)

    for digit in "0123456789":
        render_7seg_digit(digit, CLOCK_DIGIT_W, CLOCK_DIGIT_H, LCD_INK,
                          ghost_color=LCD_GHOST, thick_ratio=0.174, slant=0.055, is_aod=False).save(
            os.path.join(norm_dir, f"{digit}.png"), optimize=True
        )
        render_7seg_digit(digit, AOD_DIGIT_W, AOD_DIGIT_H, AOD_WHITE,
                          ghost_color=None, thick_ratio=0.172, slant=0.055, is_aod=True).save(
            os.path.join(aod_dir, f"{digit}.png"), optimize=True
        )
        render_7seg_digit(digit, SEC_DIGIT_W, SEC_DIGIT_H, LCD_INK,
                          ghost_color=LCD_GHOST, thick_ratio=0.156, slant=0.055, is_aod=False).save(
            os.path.join(sec_dir, f"{digit}.png"), optimize=True
        )

    render_7seg_digit("", CLOCK_DIGIT_W, CLOCK_DIGIT_H, LCD_INK,
                      ghost_color=LCD_GHOST, thick_ratio=0.174, slant=0.055, is_aod=False).save(
        os.path.join(norm_dir, "ghost.png"), optimize=True
    )
    render_7seg_digit("", AOD_DIGIT_W, AOD_DIGIT_H, AOD_WHITE,
                      ghost_color=None, thick_ratio=0.172, slant=0.055, is_aod=True).save(
        os.path.join(aod_dir, "ghost.png"), optimize=True
    )

    render_7seg_colon(CLOCK_COLON_W, CLOCK_DIGIT_H, LCD_INK, is_aod=False).save(
        os.path.join(norm_dir, "colon.png"), optimize=True
    )
    render_7seg_colon(AOD_COLON_W, AOD_DIGIT_H, AOD_WHITE, is_aod=True).save(
        os.path.join(aod_dir, "colon.png"), optimize=True
    )

    s = 4
    for label in ("AM", "PM"):
        im = Image.new("RGBA", (30 * s, 15 * s), (0, 0, 0, 0))
        draw_wide_text(im, label, 15 * s, 7.5 * s, FONT_SEMI, 11.5 * s, LCD_INK, stretch_x=1.12)
        im = add_lcd_ink_shadow(im, dx_px=0.8, dy_px=1.0, shadow_alpha=0.18, blur_px=0.35, s=s)
        im.resize((30, 15), Image.Resampling.LANCZOS).save(
            os.path.join(norm_dir, f"{label.lower()}.png"), optimize=True
        )


def generate_font_set(out_subdir, font_size, color, chars_map, stretch_x=1.15,
                      add_shadow=True, bold_stroke_px=0.0, size_overrides=None):
    out_dir = os.path.join(ASSETS_DIR, out_subdir)
    ensure_dir(out_dir)
    s = 4
    metrics = {}
    h_out = int(round(font_size * 1.15))
    size_overrides = size_overrides or {}

    for fname, ch in chars_map.items():
        f_sz = size_overrides.get(fname, font_size)
        b_st = int(round(bold_stroke_px * s)) if bold_stroke_px > 0 else 0
        tmp_w = max(40, int(f_sz * len(ch) * 1.6)) * s
        tmp_h = h_out * s
        im = Image.new("RGBA", (tmp_w, tmp_h), (0, 0, 0, 0))
        draw_wide_text(im, ch, tmp_w // 2, tmp_h // 2, FONT_SEMI, f_sz * s,
                       color, stretch_x=stretch_x, bold_stroke=b_st)
        bbox = im.getbbox()
        if not bbox:
            continue
        # Tight uniform horizontal crop so TEXT_IMG and sprite text have crisp, even character spacing!
        x0 = max(0, bbox[0] - int(0.4 * s))
        x1 = min(tmp_w, bbox[2] + int(0.5 * s))
        crop = im.crop((x0, 0, x1, tmp_h))
        if add_shadow:
            crop = add_lcd_ink_shadow(crop, dx_px=0.95, dy_px=1.25, shadow_alpha=0.19, blur_px=0.4, s=s)
        w_out = max(4, int(round(crop.width / float(s))))
        crop.resize((w_out, h_out), Image.Resampling.LANCZOS).save(
            os.path.join(out_dir, f"{fname}.png"), optimize=True
        )
        metrics[fname] = {"w": w_out, "h": h_out}

    return metrics, h_out


def generate_all_data_fonts():
    base_chars = {str(d): str(d) for d in range(10)}
    extra_chars = {**base_chars, "dash": "-", "dot": ".", "pct": "%", "k": "k", "invalid": "--"}

    # Proportionate pure-black LCD data fonts with tight uniform spacing
    slot_metrics, slot_h = generate_font_set(
        "data/slot", 21, LCD_INK, extra_chars, stretch_x=1.03, add_shadow=False,
        bold_stroke_px=0.55, size_overrides={"pct": 15, "k": 16}
    )
    hr_metrics, hr_h = generate_font_set(
        "data/hr", 28, LCD_INK, {**base_chars, "dash": "-", "invalid": "--"},
        stretch_x=1.06, add_shadow=False, bold_stroke_px=0.80
    )
    pwr_metrics, pwr_h = generate_font_set(
        "data/pwr", 19, LCD_INK, {**base_chars, "pct": "%", "dash": "-"},
        stretch_x=1.04, add_shadow=False, bold_stroke_px=0.65, size_overrides={"pct": 14}
    )
    temp_chars = {**base_chars, "minus": "-", "degc": "°C", "degf": "°F", "invalid": "--"}
    temp_metrics, temp_h = generate_font_set(
        "data/temp", 20, LCD_INK, temp_chars, stretch_x=1.06, add_shadow=False,
        bold_stroke_px=0.68, size_overrides={"degc": 16, "degf": 16}
    )

    lbl_dir = os.path.join(ASSETS_DIR, "slot_labels")
    ensure_dir(lbl_dir)
    s = 4
    for key, label, _sc, _tc, _sample in DATA_FIELDS:
        im = Image.new("RGBA", (56 * s, 17 * s), (0, 0, 0, 0))
        fsize = 10 if len(label) >= 6 else 12
        draw_wide_text(im, label, 28 * s, 8.5 * s, FONT_SEMI, fsize * s, LCD_INK,
                       stretch_x=1.06, bold_stroke=int(0.42 * s))
        im.resize((56, 17), Image.Resampling.LANCZOS).save(
            os.path.join(lbl_dir, f"{key}.png"), optimize=True
        )

    return {
        "slot": slot_metrics, "slot_h": slot_h,
        "hr": hr_metrics, "hr_h": hr_h,
        "pwr": pwr_metrics, "pwr_h": pwr_h,
        "temp": temp_metrics, "temp_h": temp_h,
    }


def generate_weather_and_status_icons():
    """Generate 29 crisp black LCD weather icons (28x28) + alarm bell icon (20x20) with LCD ink shadow."""
    w_dir = os.path.join(ASSETS_DIR, "icons", "weather")
    ensure_dir(w_dir)
    s = 4
    sz = 28
    S = sz * s
    ink = LCD_INK + (255,)

    def draw_sun(d, cx, cy, r_core, r_ray0, r_ray1, n_rays=8):
        d.ellipse([cx - r_core, cy - r_core, cx + r_core, cy + r_core], fill=ink)
        for i in range(n_rays):
            a = math.radians(i * (360.0 / n_rays))
            d.line([
                (cx + r_ray0 * math.cos(a), cy + r_ray0 * math.sin(a)),
                (cx + r_ray1 * math.cos(a), cy + r_ray1 * math.sin(a)),
            ], fill=ink, width=int(2.1 * s))

    def draw_cloud(d, cx, cy, scale=1.0):
        u = scale * s
        d.ellipse([cx - 9.5 * u, cy - 3 * u, cx - 1 * u, cy + 5.5 * u], fill=ink)
        d.ellipse([cx - 5.5 * u, cy - 7.5 * u, cx + 5.5 * u, cy + 3.5 * u], fill=ink)
        d.ellipse([cx + 1 * u, cy - 3 * u, cx + 9.5 * u, cy + 5.5 * u], fill=ink)
        d.rectangle([cx - 5.5 * u, cy, cx + 5.5 * u, cy + 5.5 * u], fill=ink)

    def draw_drops(d, cx, cy, n=3):
        for i in range(n):
            ox = (i - (n - 1) / 2.0) * 5.4 * s
            d.line([(cx + ox, cy), (cx + ox - 1.6 * s, cy + 4.8 * s)], fill=ink, width=int(1.9 * s))

    def draw_snow(d, cx, cy, n=3):
        for i in range(n):
            ox = (i - (n - 1) / 2.0) * 5.6 * s
            r = 1.7 * s
            d.ellipse([cx + ox - r, cy - r, cx + ox + r, cy + r], fill=ink)

    def draw_bolt(d, cx, cy):
        pts = [
            (cx + 1 * s, cy - 1 * s),
            (cx - 2.6 * s, cy + 3.8 * s),
            (cx + 0.5 * s, cy + 3.8 * s),
            (cx - 1.6 * s, cy + 8.5 * s),
            (cx + 3.2 * s, cy + 2.6 * s),
            (cx, cy + 2.6 * s),
        ]
        d.polygon(pts, fill=ink)

    for idx in range(29):
        img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        c = S // 2
        if idx in (3, 28):
            draw_sun(d, c, c, 5.5 * s, 8.0 * s, 11.4 * s, 8)
        elif idx in (0, 25, 26):
            draw_sun(d, c + 3.8 * s, c - 4.2 * s, 3.6 * s, 5.5 * s, 7.6 * s, 8)
            draw_cloud(d, c - 1.6 * s, c + 3.6 * s, 0.96)
        elif idx == 4:
            draw_cloud(d, c, c + 1 * s, 1.12)
        elif idx in (1, 5, 7, 10, 18, 27):
            draw_cloud(d, c, c - 2.6 * s, 1.0)
            draw_drops(d, c, c + 4.6 * s, 3 if idx in (7, 10) else 2)
        elif idx in (2, 6, 8, 9, 12, 16, 19):
            draw_cloud(d, c, c - 2.6 * s, 1.0)
            draw_snow(d, c, c + 6.2 * s, 3)
        elif idx in (15, 20, 21, 24):
            draw_cloud(d, c, c - 3 * s, 1.0)
            draw_bolt(d, c, c + 2 * s)
        else:
            for ry in (-5, 0, 5):
                d.line([(c - 8.5 * s, c + ry * s), (c + 8.5 * s, c + ry * s)], fill=ink, width=int(2.2 * s))
        img = add_lcd_ink_shadow(img, dx_px=1.0, dy_px=1.3, shadow_alpha=0.18, blur_px=0.4, s=s)
        img.resize((26, 26), Image.Resampling.LANCZOS).save(os.path.join(w_dir, f"{idx}.png"), optimize=True)

    # Alarm bell icon (20x20)
    a_sz = 20
    AS = a_sz * s
    al = Image.new("RGBA", (AS, AS), (0, 0, 0, 0))
    ad = ImageDraw.Draw(al)
    ac = AS // 2
    ad.ellipse([ac - 6.5 * s, ac - 5.2 * s, ac + 6.5 * s, ac + 7.5 * s], outline=ink, width=int(1.9 * s))
    ad.arc([ac - 8.8 * s, ac - 8.5 * s, ac - 2.2 * s, ac - 2.0 * s], start=150, end=310, fill=ink, width=int(1.9 * s))
    ad.arc([ac + 2.2 * s, ac - 8.5 * s, ac + 8.8 * s, ac - 2.0 * s], start=230, end=30, fill=ink, width=int(1.9 * s))
    ad.line([(ac, ac + 1.2 * s), (ac, ac - 2.8 * s)], fill=ink, width=int(1.6 * s))
    ad.line([(ac, ac + 1.2 * s), (ac + 3.0 * s, ac + 2.8 * s)], fill=ink, width=int(1.6 * s))
    ad.line([(ac - 4.2 * s, ac + 6.6 * s), (ac - 6.0 * s, ac + 8.8 * s)], fill=ink, width=int(1.7 * s))
    ad.line([(ac + 4.2 * s, ac + 6.6 * s), (ac + 6.0 * s, ac + 8.8 * s)], fill=ink, width=int(1.7 * s))
    al = add_lcd_ink_shadow(al, dx_px=0.9, dy_px=1.2, shadow_alpha=0.18, blur_px=0.35, s=s)
    al.resize((a_sz, a_sz), Image.Resampling.LANCZOS).save(
        os.path.join(ASSETS_DIR, "icons", "alarm.png"), optimize=True
    )


def compose_normal_face(
    bg_base,
    accent_key="orange",
    led_rgb=(245, 58, 22),
    glow_rgb=(245, 50, 18),
    day_rgb=(255, 162, 36),
    pwr_level=8,
    pwr_keys=("8", "2", "pct"),
    include_slots=True,
    slots=(("hrv", ["3", "8"]), ("rhr", ["5", "2"]), ("bio", ["6", "0"])),
    hr_keys=("6", "4"),
    steps_level=8,
    date_parts=("MON", "30", "NOV"),
    temp_keys=("2", "4", "degc"),
    weather_idx=3,
    weather_cond="CLEAR",
    clock_digits=("1", "0", "colon", "0", "9"),
    sec_digits=("3", "6"),
    ampm="pm",
    show_alarm=True,
):
    """Compose a pixel-accurate 480x480 Normal-mode watchface preview."""
    prev = bg_base.copy()
    accent_ov = Image.open(os.path.join(ASSETS_DIR, "accents", f"{accent_key}.png")).convert("RGBA")
    prev.alpha_composite(accent_ov, (0, 0))

    lmh3 = Image.open(os.path.join(ASSETS_DIR, "lmh", accent_key, "3.png")).convert("RGBA")
    prev.alpha_composite(lmh3, (LMH_X, LMH_Y))

    pwr_im = Image.open(os.path.join(ASSETS_DIR, "pwr_dial", f"{pwr_level}.png")).convert("RGBA")
    prev.alpha_composite(pwr_im, (PWR_CX - PWR_DIAL_SIZE // 2, PWR_CY - PWR_DIAL_SIZE // 2))
    pwr_sample = Image.open(os.path.join(ASSETS_DIR, "data", "pwr", "0.png"))
    paste_centered_sprites(prev, "data/pwr", list(pwr_keys), PWR_CX, PWR_CY - pwr_sample.height // 2, gap=1)

    if include_slots:
        for idx, (fkey, digits) in enumerate(slots):
            cx = SLOT_CENTERS[idx]
            paste_centered_sprites(prev, "data/slot", list(digits), cx, SLOT_VAL_Y, gap=1)
            lbl = Image.open(os.path.join(ASSETS_DIR, "slot_labels", f"{fkey}.png")).convert("RGBA")
            prev.alpha_composite(lbl, (cx - lbl.width // 2, SLOT_LBL_Y))

    paste_centered_sprites(prev, "data/hr", list(hr_keys), HR_CENTER_X, HR_VAL_Y, gap=1)

    sbar = Image.open(os.path.join(ASSETS_DIR, "steps_bar", f"{steps_level}.png")).convert("RGBA")
    prev.alpha_composite(sbar, (STEPS_BAR_X, STEPS_BAR_Y))

    wd_s, day_s, mo_s = date_parts
    dp_cy = DATE_PILL_Y + DATE_PILL_H // 2
    draw_wide_text(prev, wd_s, DATE_PILL_X + 70, dp_cy, FONT_SEMI, 17, led_rgb,
                   stretch_x=1.18, tracking=1, anchor="rm", glow_rgb=glow_rgb)
    draw_wide_text(prev, day_s, DATE_PILL_X + DATE_PILL_W // 2, dp_cy, FONT_SEMI, 18, day_rgb,
                   stretch_x=1.18, tracking=1, anchor="mm", glow_rgb=day_rgb)
    draw_wide_text(prev, mo_s, DATE_PILL_X + DATE_PILL_W - 70, dp_cy, FONT_SEMI, 17, led_rgb,
                   stretch_x=1.18, tracking=1, anchor="lm", glow_rgb=glow_rgb)

    paste_centered_sprites(prev, "data/temp", list(temp_keys), 139, 258, gap=1)
    w_ic = Image.open(os.path.join(ASSETS_DIR, "icons", "weather", f"{weather_idx}.png")).convert("RGBA")
    prev.alpha_composite(w_ic, (176, 257))
    draw_wide_text(prev, weather_cond, 235, 270, FONT_SEMI, 13.5, LCD_INK, stretch_x=1.08)

    if show_alarm:
        alarm = Image.open(os.path.join(ASSETS_DIR, "icons", "alarm.png")).convert("RGBA")
        prev.alpha_composite(alarm, (79, 327))

    if ampm in ("am", "pm"):
        ap_im = Image.open(os.path.join(ASSETS_DIR, "clock", f"{ampm}.png")).convert("RGBA")
        prev.alpha_composite(ap_im, (73, 299))

    cx = CLOCK_X
    for idx, ch in enumerate(clock_digits):
        im = Image.open(os.path.join(ASSETS_DIR, "clock", f"{ch}.png")).convert("RGBA")
        prev.alpha_composite(im, (cx, CLOCK_Y))
        step_gap = CLOCK_COLON_GAP if idx in (1, 2) else CLOCK_GAP
        cx += im.width + step_gap

    sx = SEC_X
    for ch in sec_digits:
        im = Image.open(os.path.join(ASSETS_DIR, "clock_sec", f"{ch}.png")).convert("RGBA")
        prev.alpha_composite(im, (sx, SEC_Y))
        sx += im.width + SEC_GAP

    return prev


def apply_strict_circle_alpha(im, r_max=239.0):
    yy_c, xx_c = np.mgrid[0:480, 0:480].astype(np.float32)
    r_c = np.sqrt((xx_c - CX) ** 2 + (yy_c - CY) ** 2)
    mask_c = (np.clip((r_max - r_c) * 2.0, 0.0, 1.0) * 255).astype(np.uint8)
    out = im.copy()
    out.putalpha(Image.fromarray(np.minimum(np.array(out.getchannel("A")), mask_c), mode="L"))
    return out


def generate_editor_assets(bg_base):
    ed_dir = os.path.join(ASSETS_DIR, "editor")
    ensure_dir(ed_dir)

    # 1. Dimmed 3D watchface backdrop for Edit Mode (omits top 3 biometric slot values/labels)
    mask = compose_normal_face(
        bg_base,
        include_slots=False,
        hr_keys=("6", "8"),
        clock_digits=("1", "0", "colon", "0", "9"),
        sec_digits=("3", "6"),
    )
    scrim = Image.new("RGBA", (480, 480), (0, 0, 0, 128))
    mask = apply_strict_circle_alpha(Image.alpha_composite(mask, scrim), r_max=239.0)
    mask.save(os.path.join(ed_dir, "mask.png"), optimize=True)

    # 2. High-contrast LIGHT tips_BG pill (228x38, 4x supersampled) for black firmware tooltip text
    s_tip = 4
    tips_hi = Image.new("RGBA", (EDIT_TIPS_W * s_tip, EDIT_TIPS_H * s_tip), (0, 0, 0, 0))
    ImageDraw.Draw(tips_hi).rounded_rectangle(
        [0, 0, EDIT_TIPS_W * s_tip - 1, EDIT_TIPS_H * s_tip - 1],
        radius=12 * s_tip,
        fill=(242, 244, 240, 252),
        outline=(44, 48, 46, 255),
        width=int(1.8 * s_tip),
    )
    tips_hi.resize((EDIT_TIPS_W, EDIT_TIPS_H), Image.Resampling.LANCZOS).save(os.path.join(ed_dir, "tips.png"), optimize=True)

    def make_frame(w, h, color, fname, radius=10, width=3.5, inner_hi=None):
        s_f = 4
        im = Image.new("RGBA", (w * s_f, h * s_f), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle(
            [1 * s_f, 1 * s_f, (w - 1) * s_f - 1, (h - 1) * s_f - 1],
            radius=radius * s_f, outline=color, width=int(width * s_f),
        )
        if inner_hi is not None:
            ins = int((1 + width) * s_f)
            d.rounded_rectangle(
                [ins, ins, w * s_f - ins - 1, h * s_f - ins - 1],
                radius=max(2, (radius - 2) * s_f), outline=inner_hi, width=max(2, s_f),
            )
        im.resize((w, h), Image.Resampling.LANCZOS).save(os.path.join(ed_dir, fname), optimize=True)

    make_frame(EDIT_SLOT_W, EDIT_SLOT_H, (255, 136, 24, 255), "select_slot.png", radius=11, width=3.5, inner_hi=(255, 200, 120, 185))
    make_frame(EDIT_SLOT_W, EDIT_SLOT_H, (176, 182, 178, 200), "unselect_slot.png", radius=11, width=2.2)
    make_frame(EDIT_ACCENT_W, EDIT_ACCENT_H, (255, 136, 24, 255), "select_accent.png", radius=14, width=3.5, inner_hi=(255, 200, 120, 185))
    make_frame(EDIT_ACCENT_W, EDIT_ACCENT_H, (176, 182, 178, 195), "unselect_accent.png", radius=14, width=2.2)

    # 3. Larger Biometric Slot Tiles (84x74, 4x supersampled)
    s_slot = 4
    sw, sh = EDIT_SLOT_W * s_slot, EDIT_SLOT_H * s_slot
    ys_s = np.linspace(0.0, 1.0, sh, dtype=np.float32)[:, None]
    grad_r = (238.0 * (1.0 - ys_s) + 214.0 * ys_s)
    grad_g = (240.0 * (1.0 - ys_s) + 216.0 * ys_s)
    grad_b = (235.0 * (1.0 - ys_s) + 211.0 * ys_s)
    slot_grad = np.zeros((sh, sw, 4), dtype=np.uint8)
    slot_grad[:, :, 0] = np.broadcast_to(grad_r, (sh, sw)).astype(np.uint8)
    slot_grad[:, :, 1] = np.broadcast_to(grad_g, (sh, sw)).astype(np.uint8)
    slot_grad[:, :, 2] = np.broadcast_to(grad_b, (sh, sw)).astype(np.uint8)
    slot_grad[:, :, 3] = 250

    slot_mask = Image.new("L", (sw, sh), 0)
    ImageDraw.Draw(slot_mask).rounded_rectangle(
        [2 * s_slot, 2 * s_slot, (EDIT_SLOT_W - 2) * s_slot, (EDIT_SLOT_H - 2) * s_slot], radius=10 * s_slot, fill=255
    )
    slot_bg = Image.fromarray(slot_grad, mode="RGBA")
    slot_bg.putalpha(slot_mask)
    ImageDraw.Draw(slot_bg).rounded_rectangle(
        [2 * s_slot, 2 * s_slot, (EDIT_SLOT_W - 2) * s_slot, (EDIT_SLOT_H - 2) * s_slot],
        radius=10 * s_slot, outline=(34, 36, 34, 235), width=int(1.8 * s_slot),
    )

    for key, label, _sc, _tc, sample in DATA_FIELDS:
        im = slot_bg.copy()
        draw_wide_text(im, sample, (EDIT_SLOT_W // 2) * s_slot, 25 * s_slot, FONT_SEMI, 23.5 * s_slot, LCD_INK,
                       stretch_x=1.08, bold_stroke=int(0.60 * s_slot))
        fsize = 13.5 if len(label) >= 6 else 15.5
        draw_wide_text(im, label, (EDIT_SLOT_W // 2) * s_slot, 54 * s_slot, FONT_SEMI, fsize * s_slot, LCD_INK,
                       stretch_x=1.06, bold_stroke=int(0.45 * s_slot))
        im.resize((EDIT_SLOT_W, EDIT_SLOT_H), Image.Resampling.LANCZOS).save(os.path.join(ed_dir, f"field_{key}.png"), optimize=True)

    # 4. Larger Sculpted Carbon Theme Selector Cards (276x66, 4x supersampled)
    s_ac = 4
    aw, ah = EDIT_ACCENT_W * s_ac, EDIT_ACCENT_H * s_ac
    ys_a = np.linspace(0.0, 1.0, ah, dtype=np.float32)[:, None]
    ac_r = (32.0 * (1.0 - ys_a) + 14.0 * ys_a)
    ac_g = (34.0 * (1.0 - ys_a) + 15.0 * ys_a)
    ac_b = (38.0 * (1.0 - ys_a) + 18.0 * ys_a)
    ac_grad = np.zeros((ah, aw, 4), dtype=np.uint8)
    ac_grad[:, :, 0] = np.broadcast_to(ac_r, (ah, aw)).astype(np.uint8)
    ac_grad[:, :, 1] = np.broadcast_to(ac_g, (ah, aw)).astype(np.uint8)
    ac_grad[:, :, 2] = np.broadcast_to(ac_b, (ah, aw)).astype(np.uint8)
    ac_grad[:, :, 3] = 250

    ac_mask = Image.new("L", (aw, ah), 0)
    ImageDraw.Draw(ac_mask).rounded_rectangle(
        [2 * s_ac, 2 * s_ac, (EDIT_ACCENT_W - 2) * s_ac, (EDIT_ACCENT_H - 2) * s_ac], radius=13 * s_ac, fill=255
    )

    for key, _name, _short, card_label, _sc, _tc, trim_rgb, led_rgb, _hex, _day_rgb, _day_hex in ACCENT_THEMES:
        im = Image.fromarray(ac_grad, mode="RGBA")
        im.putalpha(ac_mask)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle(
            [2 * s_ac, 2 * s_ac, (EDIT_ACCENT_W - 2) * s_ac, (EDIT_ACCENT_H - 2) * s_ac],
            radius=13 * s_ac, outline=trim_rgb + (255,), width=int(2.4 * s_ac),
        )
        # Vertical trim_rgb tactical armor bar on left
        d.rounded_rectangle(
            [18 * s_ac, 14 * s_ac, 26 * s_ac, 52 * s_ac],
            radius=3 * s_ac, fill=trim_rgb + (255,),
        )
        # 3-bar slanted glowing L/M/H mini-gauge in led_rgb
        mini_bars = [
            (16, 24, 32, 62),
            (29, 37, 32, 58),
            (42, 50, 32, 54),
        ]
        glow_m = Image.new("RGBA", (aw, ah), (0, 0, 0, 0))
        gm_d = ImageDraw.Draw(glow_m)
        for yt, yb, x0_m, x1_m in mini_bars:
            pts = [
                (x0_m * s_ac, yt * s_ac),
                (x1_m * s_ac, yt * s_ac),
                ((x1_m + 4) * s_ac, yb * s_ac),
                (x0_m * s_ac, yb * s_ac),
            ]
            gm_d.polygon(pts, fill=led_rgb + (135,))
            d.polygon(pts, fill=led_rgb + (255,))
        glow_m = glow_m.filter(ImageFilter.GaussianBlur(radius=2.0 * s_ac))
        im.alpha_composite(glow_m)
        d = ImageDraw.Draw(im)
        for yt, yb, x0_m, x1_m in mini_bars:
            pts = [
                (x0_m * s_ac, yt * s_ac),
                (x1_m * s_ac, yt * s_ac),
                ((x1_m + 4) * s_ac, yb * s_ac),
                (x0_m * s_ac, yb * s_ac),
            ]
            d.polygon(pts, fill=led_rgb + (255,))

        draw_wide_text(
            im, card_label, 168 * s_ac, 33 * s_ac, FONT_SEMI, 18 * s_ac,
            led_rgb, stretch_x=1.08, glow_rgb=led_rgb,
        )
        im.resize((EDIT_ACCENT_W, EDIT_ACCENT_H), Image.Resampling.LANCZOS).save(os.path.join(ed_dir, f"accent_{key}.png"), optimize=True)


def write_glyphs_js(font_metrics):
    js_accents = [
        {"key": k, "label": n, "shortLabel": sh, "labelSc": sc, "labelTc": tc, "hex": h, "dayHex": dh}
        for k, n, sh, _card, sc, tc, _trim, _led, h, _day_rgb, dh in ACCENT_THEMES
    ]
    js_fields = [
        {"key": k, "label": lbl, "labelSc": sc, "labelTc": tc}
        for k, lbl, sc, tc, _sample in DATA_FIELDS
    ]
    layout = {
        "slotCenters": SLOT_CENTERS,
        "slotValY": SLOT_VAL_Y,
        "slotLblY": SLOT_LBL_Y,
        "editSlotCenters": EDIT_SLOT_CENTERS,
        "editSlotW": EDIT_SLOT_W,
        "editSlotH": EDIT_SLOT_H,
        "editSlotY": EDIT_SLOT_Y,
        "editAccent": {"x": EDIT_ACCENT_X, "y": EDIT_ACCENT_Y, "w": EDIT_ACCENT_W, "h": EDIT_ACCENT_H},
        "editTips": {"w": EDIT_TIPS_W, "h": EDIT_TIPS_H},
        "hrCenterX": HR_CENTER_X,
        "hrValY": HR_VAL_Y,
        "pwrCx": PWR_CX,
        "pwrCy": PWR_CY,
        "pwrDialSize": PWR_DIAL_SIZE,
        "datePill": {"x": DATE_PILL_X, "y": DATE_PILL_Y, "w": DATE_PILL_W, "h": DATE_PILL_H},
        "clockX": CLOCK_X,
        "clockY": CLOCK_Y,
        "clockDigitW": CLOCK_DIGIT_W,
        "clockDigitH": CLOCK_DIGIT_H,
        "clockColonW": CLOCK_COLON_W,
        "clockGap": CLOCK_GAP,
        "clockColonGap": CLOCK_COLON_GAP,
        "aodDigitW": AOD_DIGIT_W,
        "aodDigitH": AOD_DIGIT_H,
        "aodColonW": AOD_COLON_W,
        "aodGap": AOD_GAP,
        "aodClockY": AOD_CLOCK_Y,
        "aodDateY": AOD_DATE_Y,
        "secX": SEC_X,
        "secY": SEC_Y,
        "secDigitW": SEC_DIGIT_W,
        "secDigitH": SEC_DIGIT_H,
        "secGap": SEC_GAP,
        "lmh": {"x": LMH_X, "y": LMH_Y, "w": LMH_W, "h": LMH_H},
        "stepsBar": {"x": STEPS_BAR_X, "y": STEPS_BAR_Y, "w": STEPS_BAR_W, "h": STEPS_BAR_H},
    }
    content = (
        f"export const GLYPH_METRICS = {json.dumps(font_metrics, indent=2)}\n\n"
        f"export const ACCENT_COLORS = {json.dumps(js_accents, indent=2)}\n\n"
        f"export const DATA_FIELDS = {json.dumps(js_fields, indent=2)}\n\n"
        f"export const LAYOUT = {json.dumps(layout, indent=2)}\n"
    )
    with open(os.path.join(WATCHFACE_DIR, "glyphs.js"), "w", encoding="utf-8") as f:
        f.write(content)


def paste_centered_sprites(canvas, folder, keys, center_x, y, gap=1):
    imgs = [Image.open(os.path.join(ASSETS_DIR, folder, f"{k}.png")).convert("RGBA") for k in keys]
    total_w = sum(im.width for im in imgs) + gap * max(0, len(imgs) - 1)
    cur_x = int(round(center_x - total_w / 2))
    for im in imgs:
        canvas.alpha_composite(im, (cur_x, y))
        cur_x += im.width + gap


def render_previews(bg_base):
    """Render 480x480 Normal, Stress-Test, Edit-Mode & AOD previews, and verify OPR + transparency."""
    # 1. Standard Showcase Preview (10:09:36)
    prev = compose_normal_face(bg_base)
    prev.save(os.path.join(PREVIEW_DIR, "preview_normal.png"), optimize=True)
    prev.resize((324, 324), Image.Resampling.LANCZOS).save(
        os.path.join(ASSETS_DIR, "icon.png"), optimize=True
    )

    # 2. Stress-Test Preview (3-digit HR 148, 100% PWR, -12°C STORM, 420 / 98% / 8.4k, 12:58 PM, alarm)
    stress = compose_normal_face(
        bg_base,
        accent_key="green",
        led_rgb=(58, 236, 112),
        glow_rgb=(58, 236, 112),
        day_rgb=(186, 255, 92),
        pwr_level=10,
        pwr_keys=("1", "0", "0", "pct"),
        include_slots=True,
        slots=(("cal", ["4", "2", "0"]), ("spo2", ["9", "8", "pct"]), ("steps", ["8", "dot", "4", "k"])),
        hr_keys=("1", "4", "8"),
        steps_level=10,
        date_parts=("THU", "17", "DEC"),
        temp_keys=("minus", "1", "2", "degc"),
        weather_idx=15,
        weather_cond="STORM",
        clock_digits=("1", "2", "colon", "5", "8"),
        sec_digits=("4", "9"),
        ampm="pm",
        show_alarm=True,
    )
    stress.save(os.path.join(PREVIEW_DIR, "preview_normal_stress.png"), optimize=True)

    # 3. Exact On-Watch Edit Mode Simulation Preview
    ed_dir = os.path.join(ASSETS_DIR, "editor")
    ed_prev = Image.open(os.path.join(ed_dir, "mask.png")).convert("RGBA")
    slot_defaults = ["hrv", "rhr", "bio"]
    for idx, cx in enumerate(EDIT_SLOT_CENTERS):
        sx = cx - EDIT_SLOT_W // 2
        sy = EDIT_SLOT_Y
        ed_prev.alpha_composite(Image.open(os.path.join(ed_dir, f"field_{slot_defaults[idx]}.png")).convert("RGBA"), (sx, sy))
        ed_prev.alpha_composite(Image.open(os.path.join(ed_dir, "unselect_slot.png")).convert("RGBA"), (sx, sy))

    ax, ay = EDIT_ACCENT_X, EDIT_ACCENT_Y
    ed_prev.alpha_composite(Image.open(os.path.join(ed_dir, "accent_green.png")).convert("RGBA"), (ax, ay))
    ed_prev.alpha_composite(Image.open(os.path.join(ed_dir, "select_accent.png")).convert("RGBA"), (ax, ay))
    tips_im = Image.open(os.path.join(ed_dir, "tips.png")).convert("RGBA")
    tx, ty = ax + (EDIT_ACCENT_W - EDIT_TIPS_W) // 2, ay - EDIT_TIPS_H - 6
    ed_prev.alpha_composite(tips_im, (tx, ty))
    draw_wide_text(ed_prev, "Theme: Emerald", tx + EDIT_TIPS_W // 2, ty + EDIT_TIPS_H // 2, FONT_SEMI, 18, (0, 0, 0), stretch_x=1.0)
    apply_strict_circle_alpha(ed_prev, r_max=239.0).save(os.path.join(PREVIEW_DIR, "preview_edit.png"), optimize=True)

    # 4. AOD Previews & Programmatic OPR Verification (Large Centered Casio Outlined AOD!)
    def render_aod(time_digits, fname):
        aod_rgba = Image.new("RGBA", (480, 480), (0, 0, 0, 255))
        draw_wide_text(aod_rgba, "THU 17 DEC", 240, AOD_DATE_Y + 18, FONT_SEMI, 25, AOD_WHITE,
                       stretch_x=1.06, tracking=1)
        imgs = [Image.open(os.path.join(ASSETS_DIR, "clock_aod", f"{ch}.png")).convert("RGBA") for ch in time_digits]
        total_w = sum(im.width for im in imgs) + AOD_GAP * (len(imgs) - 1)
        cx_a = int(round((480 - total_w) / 2))
        for im in imgs:
            aod_rgba.alpha_composite(im, (cx_a, AOD_CLOCK_Y))
            cx_a += im.width + AOD_GAP
        out_rgb = aod_rgba.convert("RGB")
        out_rgb.save(os.path.join(PREVIEW_DIR, fname), optimize=True)

        arr_a = np.array(out_rgb, dtype=np.float32)
        yy_a, xx_a = np.mgrid[0:480, 0:480]
        circle = ((xx_a - 240) ** 2 + (yy_a - 240) ** 2) <= (240 ** 2)
        lit = (arr_a.max(axis=-1) > 10) & circle
        return 100.0 * lit.sum() / circle.sum()

    opr_1009 = render_aod(("1", "0", "colon", "0", "9"), "preview_aod.png")
    opr_1130 = render_aod(("1", "1", "colon", "3", "0"), "preview_aod_1130.png")
    opr_8888 = render_aod(("8", "8", "colon", "8", "8"), "preview_aod_8888.png")
    print(f"AOD OPR (10:09): {opr_1009:.2f}% | (11:30): {opr_1130:.2f}% | Worst-case (88:88): {opr_8888:.2f}%")

    for check_path in (os.path.join(ASSETS_DIR, "bg_base.png"), os.path.join(ASSETS_DIR, "editor", "mask.png")):
        im = Image.open(check_path).convert("RGBA")
        a = np.array(im.getchannel("A"))
        yy_c, xx_c = np.mgrid[0:480, 0:480]
        outside = ((xx_c - 240) ** 2 + (yy_c - 240) ** 2) > (239 ** 2)
        leaks = int((a[outside] > 0).sum())
        print(f"Corner transparency check ({os.path.basename(check_path)}): {leaks} opaque pixels outside circle")


def main():
    if os.path.exists(ASSETS_DIR):
        shutil.rmtree(ASSETS_DIR)
    ensure_dir(ASSETS_DIR)

    print("1/7 Building 3x supersampled 3D chassis (no outer bezel), 4-ear PWR turret & multi-tone accents...")
    bg_base = build_background_and_accents()
    print("2/7 Generating 3D glowing LED L/M/H Energy gauges...")
    generate_lmh_gauges()
    print("3/7 Generating 3D sunken radial PWR dial with cast shadow...")
    generate_pwr_dial()
    print("4/7 Generating 10-segment STEPS bar with LCD ink shadow...")
    generate_steps_bar()
    print("5/7 Generating 7-segment Normal, AOD (4x SDF + visible ghost) & Seconds clocks...")
    generate_clock_sprites()
    print("6/7 Generating LCD data fonts, weather icons & redesigned editor assets...")
    font_metrics = generate_all_data_fonts()
    generate_weather_and_status_icons()
    generate_editor_assets(bg_base)
    write_glyphs_js(font_metrics)
    print("7/7 Rendering previews (normal, stress, edit, AOD) & checking OPR...")
    render_previews(bg_base)
    print("Done!")


if __name__ == "__main__":
    main()
