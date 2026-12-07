import json
import math
import os
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets", "rocky")
WATCHFACE_DIR = os.path.join(BASE_DIR, "watchface")
PREVIEW_DIR = os.environ.get("PREVIEW_DIR", os.path.join(BASE_DIR, "preview"))
FONTS_DIR = os.path.join(BASE_DIR, "scripts", "fonts")

FONT_DISPLAY = os.path.join(FONTS_DIR, "BaiJamjuree-SemiBold.ttf")
FONT_MEDIUM = os.path.join(FONTS_DIR, "BaiJamjuree-Medium.ttf")
FONT_FALLBACK = r"C:\Windows\Fonts\bahnschrift.ttf"

# Default accent #0 sampled directly from the official render (#D81D02..#E32004 -> #E02204)
ACCENT_COLORS = [
    ("red",    "Alpine Red",    "高山红",   "高山紅",   (224, 34, 4),    0xE02204),
    ("orange", "Signal Orange", "信号橙",   "信號橙",   (255, 87, 34),   0xFF5722),
    ("amber",  "Summit Amber",  "峰顶琥珀", "峰頂琥珀", (255, 179, 0),   0xFFB300),
    ("cyan",   "Glacier Cyan",  "冰川青",   "冰川青",   (0, 212, 255),   0x00D4FF),
    ("lime",   "Trail Lime",    "越野青柠", "越野青檸", (158, 255, 0),   0x9EFF00),
    ("white",  "Pure White",    "纯白",     "純白",     (255, 255, 255), 0xFFFFFF),
]

SLOT_METRICS = [
    ("sunrise", "Sunrise",    "日出",     "日出"),
    ("alt",     "Altitude",   "海拔",     "海拔"),
    ("sunset",  "Sunset",     "日落",     "日落"),
    ("hr",      "Heart Rate", "心率",     "心率"),
    ("steps",   "Steps",      "步数",     "步數"),
    ("kcal",    "Calories",   "热量",     "熱量"),
    ("dist",    "Distance",   "距离",     "距離"),
    ("hrv",     "HRV",        "心率变异", "心率變異"),
    ("rhr",     "Resting HR", "静息心率", "靜息心率"),
    ("bio",     "Energy",     "能量",     "能量"),
    ("pai",     "PAI",        "PAI",      "PAI"),
    ("spo2",    "SpO2",       "血氧",     "血氧"),
    ("baro",    "Pressure",   "气压",     "氣壓"),
]


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def load_font(size, semibold=False):
    path = FONT_DISPLAY if semibold else FONT_MEDIUM
    if not os.path.exists(path):
        path = FONT_FALLBACK
    return ImageFont.truetype(path, size)


def apply_circle_mask(im):
    mask_c = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask_c).ellipse([0, 0, im.width - 1, im.height - 1], fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask_c)
    return out


def apply_vertical_gradient(im_rgba, top_rgb=(255, 255, 255), bot_rgb=(208, 208, 208)):
    """Subtle top-to-bottom white-to-silver sheen matching the official Vertix 4 render."""
    w, h = im_rgba.size
    alpha = im_rgba.getchannel("A")
    grad = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gpx = grad.load()
    for y in range(h):
        t = y / max(1, h - 1)
        # Keep top 55% crisp white, gently shade bottom 45% to silver
        k = max(0.0, (t - 0.35) / 0.65)
        r = int(round(top_rgb[0] + (bot_rgb[0] - top_rgb[0]) * k))
        g = int(round(top_rgb[1] + (bot_rgb[1] - top_rgb[1]) * k))
        b = int(round(top_rgb[2] + (bot_rgb[2] - top_rgb[2]) * k))
        for x in range(w):
            gpx[x, y] = (r, g, b, 255)
    grad.putalpha(alpha)
    return grad


def render_clock_glyph(ch, color_rgba, target_h=104, gradient=True):
    """Render sleek squarish-rounded Bai Jamjuree SemiBold clock numerals."""
    scale = 4
    H = target_h * scale
    if ch == ":":
        W = 22 * scale
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        r = 7 * scale
        cx = W // 2
        y1 = int(H * 0.33)
        y2 = int(H * 0.67)
        d.rounded_rectangle([cx - r, y1 - r, cx + r, y1 + r], radius=int(2.5 * scale), fill=color_rgba)
        d.rounded_rectangle([cx - r, y2 - r, cx + r, y2 + r], radius=int(2.5 * scale), fill=color_rgba)
        out = im.resize((22, target_h), Image.Resampling.LANCZOS)
        return apply_vertical_gradient(out) if gradient else out

    canvas_w, canvas_h = 1000, 1000
    font = load_font(int(target_h * scale * 1.46), semibold=True)
    # Tiny 0.3px micro-weight to sit right between Medium and SemiBold
    stroke_w = int(0.3 * scale)

    ref = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    ImageDraw.Draw(ref).text((160, 100), "0", font=font, fill=color_rgba, stroke_width=stroke_w, stroke_fill=color_rgba)
    rb = ref.getbbox()
    ref_h = max(1, rb[3] - rb[1])

    im = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((160, 100), ch, font=font, fill=color_rgba, stroke_width=stroke_w, stroke_fill=color_rgba)
    bb = im.getbbox()

    pad_y = 6
    top = max(0, min(rb[1], bb[1]) - pad_y)
    bottom = min(canvas_h, max(rb[3], bb[3]) + pad_y)
    cropped = im.crop((bb[0] - 2, top, bb[2] + 2, bottom))

    # Preserve Bai Jamjuree's clean squarish aspect ratio with comfortable round-bezel margins
    aspect = cropped.width / max(1, cropped.height)
    target_w = max(36, round(target_h * aspect * 0.96))
    out = cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)
    return apply_vertical_gradient(out) if gradient else out


def render_outline_glyph(im_solid, color_rgba, stroke_px=2.8):
    """Crisp >=2px outlined AOD glyph to stay well under 10% OPR."""
    scale = 4
    w_hi, h_hi = im_solid.width * scale, im_solid.height * scale
    im_hi = im_solid.resize((w_hi, h_hi), Image.Resampling.LANCZOS)
    alpha = im_hi.getchannel("A")
    pad = 24
    padded = Image.new("L", (w_hi + 2 * pad, h_hi + 2 * pad), 0)
    padded.paste(alpha, (pad, pad))
    stroke_hi = max(8, int(round(stroke_px * scale)))
    eroded = padded.filter(ImageFilter.MinFilter(size=2 * stroke_hi + 1)).crop((pad, pad, pad + w_hi, pad + h_hi))
    outline_alpha = ImageChops.subtract(alpha, eroded)
    out_hi = Image.new("RGBA", (w_hi, h_hi), (*color_rgba[:3], 255))
    out_hi.putalpha(outline_alpha)
    return out_hi.resize(im_solid.size, Image.Resampling.LANCZOS)


def render_small_text_glyph(ch, color_rgba, target_h=26, semibold=False):
    """Render crisp Bai Jamjuree glyphs for temperature, slot values, and battery."""
    scale = 4
    canvas_w, canvas_h = 400, 400
    font = load_font(int(target_h * scale * 1.38), semibold=semibold)

    ref = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    ImageDraw.Draw(ref).text((60, 60), "0", font=font, fill=color_rgba)
    rb = ref.getbbox()

    if ch == "-":
        w = max(10, round(target_h * 0.44))
        im = Image.new("RGBA", (w * scale, target_h * scale), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cy = (target_h * scale) // 2
        th = max(6, int(target_h * scale * 0.11))
        d.rounded_rectangle([2 * scale, cy - th // 2, (w - 2) * scale, cy + th // 2], radius=th // 2, fill=color_rgba)
        return im.resize((w, target_h), Image.Resampling.LANCZOS)

    if ch == "--":
        w = max(22, round(target_h * 0.90))
        im = Image.new("RGBA", (w * scale, target_h * scale), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cy = (target_h * scale) // 2
        th = max(6, int(target_h * scale * 0.11))
        gap = 3 * scale
        seg = (w * scale - 4 * scale - gap) // 2
        d.rounded_rectangle([2 * scale, cy - th // 2, 2 * scale + seg, cy + th // 2], radius=th // 2, fill=color_rgba)
        d.rounded_rectangle([2 * scale + seg + gap, cy - th // 2, 2 * scale + 2 * seg + gap, cy + th // 2], radius=th // 2, fill=color_rgba)
        return im.resize((w, target_h), Image.Resampling.LANCZOS)

    im = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((60, 60), ch, font=font, fill=color_rgba)
    bb = im.getbbox()

    top = min(rb[1], bb[1]) - 4
    bottom = max(rb[3], bb[3]) + 4
    cropped = im.crop((bb[0] - 2, top, bb[2] + 2, bottom))
    scale_f = target_h / max(1, (bottom - top))
    target_w = max(6, round(cropped.width * scale_f))
    return cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)


def draw_slot_icon(metric, rgb, size=34):
    """Draw crisp 4x supersampled vector icons for each metric."""
    s = 4
    S = size * s
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (*rgb, 255)
    dim = (rgb[0], rgb[1], rgb[2], 190)
    cx, cy = S // 2, S // 2

    if metric in ("sunrise", "sunset"):
        hy = int(S * 0.72)
        d.rounded_rectangle([int(S * 0.10), hy, int(S * 0.90), hy + int(S * 0.085)], radius=int(S * 0.04), fill=col)
        r = int(S * 0.21)
        d.pieslice([cx - r, hy - r, cx + r, hy + r], 180, 360, fill=col)
        for deg in (-65, -35, 35, 65):
            rad = math.radians(deg - 90)
            r1 = int(S * 0.29)
            r2 = int(S * 0.40)
            x1 = cx + math.cos(rad) * r1
            y1 = hy + math.sin(rad) * r1
            x2 = cx + math.cos(rad) * r2
            y2 = hy + math.sin(rad) * r2
            d.line([(x1, y1), (x2, y2)], fill=col, width=int(S * 0.075))
        ay_top = int(S * 0.10)
        ay_mid = int(S * 0.24)
        aw = int(S * 0.14)
        if metric == "sunrise":
            d.line([(cx - aw, ay_mid), (cx, ay_top), (cx + aw, ay_mid)], fill=col, width=int(S * 0.08), joint="curve")
        else:
            d.line([(cx - aw, ay_top + int(S * 0.03)), (cx, ay_mid + int(S * 0.03)), (cx + aw, ay_top + int(S * 0.03))], fill=col, width=int(S * 0.08), joint="curve")

    elif metric == "alt":
        base_y = int(S * 0.84)
        d.polygon([(int(S * 0.08), base_y), (int(S * 0.34), int(S * 0.34)), (int(S * 0.56), base_y)], fill=col)
        d.polygon([(int(S * 0.42), base_y), (int(S * 0.62), int(S * 0.16)), (int(S * 0.66), int(S * 0.16)), (int(S * 0.48), base_y)], fill=(0, 0, 0, 0))
        d.polygon([(int(S * 0.46), base_y), (int(S * 0.66), int(S * 0.16)), (int(S * 0.92), base_y)], fill=col)
        d.polygon([(int(S * 0.34), int(S * 0.34)), (int(S * 0.44), int(S * 0.58)), (int(S * 0.38), int(S * 0.84)), (int(S * 0.52), int(S * 0.84))], fill=(0, 0, 0, 75))

    elif metric == "hr":
        pts = []
        for deg in range(0, 360, 4):
            t = math.radians(deg)
            x = 16 * (math.sin(t) ** 3)
            y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
            pts.append((cx + x * S * 0.023, cy + y * S * 0.023 + S * 0.02))
        d.polygon(pts, fill=col)

    elif metric == "rhr":
        pts = []
        for deg in range(0, 360, 4):
            t = math.radians(deg)
            x = 16 * (math.sin(t) ** 3)
            y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
            pts.append((cx + x * S * 0.023, cy + y * S * 0.023 + S * 0.02))
        d.polygon(pts, fill=col)
        d.line([(int(S * 0.28), int(S * 0.50)), (int(S * 0.42), int(S * 0.50)), (int(S * 0.48), int(S * 0.36)), (int(S * 0.54), int(S * 0.62)), (int(S * 0.60), int(S * 0.50)), (int(S * 0.72), int(S * 0.50))], fill=(0, 0, 0, 255), width=int(S * 0.065), joint="curve")

    elif metric == "steps":
        d.ellipse([int(S * 0.18), int(S * 0.16), int(S * 0.46), int(S * 0.56)], fill=col)
        d.ellipse([int(S * 0.22), int(S * 0.59), int(S * 0.44), int(S * 0.78)], fill=col)
        d.ellipse([int(S * 0.54), int(S * 0.30), int(S * 0.82), int(S * 0.70)], fill=col)
        d.ellipse([int(S * 0.56), int(S * 0.73), int(S * 0.78), int(S * 0.90)], fill=col)

    elif metric == "kcal":
        d.polygon([(cx, int(S * 0.10)), (int(S * 0.76), int(S * 0.48)), (int(S * 0.78), int(S * 0.70)), (int(S * 0.66), int(S * 0.86)), (cx, int(S * 0.90)), (int(S * 0.34), int(S * 0.86)), (int(S * 0.22), int(S * 0.70)), (int(S * 0.26), int(S * 0.44)), (int(S * 0.38), int(S * 0.52))], fill=col)
        d.ellipse([int(S * 0.38), int(S * 0.58), int(S * 0.62), int(S * 0.84)], fill=(0, 0, 0, 120))

    elif metric == "dist":
        d.ellipse([int(S * 0.14), int(S * 0.14), int(S * 0.38), int(S * 0.38)], fill=col)
        d.ellipse([int(S * 0.21), int(S * 0.21), int(S * 0.31), int(S * 0.31)], fill=(0, 0, 0, 255))
        d.ellipse([int(S * 0.62), int(S * 0.62), int(S * 0.86), int(S * 0.86)], fill=col)
        d.line([(int(S * 0.36), int(S * 0.28)), (int(S * 0.74), int(S * 0.28)), (int(S * 0.26), int(S * 0.72)), (int(S * 0.64), int(S * 0.72))], fill=col, width=int(S * 0.085), joint="curve")

    elif metric == "hrv":
        d.line([(int(S * 0.08), cy), (int(S * 0.26), cy), (int(S * 0.36), int(S * 0.24)), (int(S * 0.48), int(S * 0.78)), (int(S * 0.60), int(S * 0.18)), (int(S * 0.70), cy), (int(S * 0.92), cy)], fill=col, width=int(S * 0.09), joint="curve")

    elif metric == "bio":
        d.arc([int(S * 0.10), int(S * 0.10), int(S * 0.90), int(S * 0.90)], 30, 330, fill=dim, width=int(S * 0.085))
        d.polygon([(int(S * 0.56), int(S * 0.16)), (int(S * 0.34), int(S * 0.54)), (int(S * 0.50), int(S * 0.54)), (int(S * 0.44), int(S * 0.84)), (int(S * 0.68), int(S * 0.44)), (int(S * 0.52), int(S * 0.44))], fill=col)

    elif metric == "pai":
        d.arc([int(S * 0.10), int(S * 0.10), int(S * 0.90), int(S * 0.90)], -90, 200, fill=col, width=int(S * 0.11))
        d.arc([int(S * 0.28), int(S * 0.28), int(S * 0.72), int(S * 0.72)], -90, 140, fill=dim, width=int(S * 0.09))
        d.ellipse([cx - int(S * 0.07), cy - int(S * 0.07), cx + int(S * 0.07), cy + int(S * 0.07)], fill=col)

    elif metric == "spo2":
        d.polygon([(cx, int(S * 0.10)), (int(S * 0.76), int(S * 0.56)), (int(S * 0.24), int(S * 0.56))], fill=col)
        d.ellipse([int(S * 0.22), int(S * 0.36), int(S * 0.78), int(S * 0.88)], fill=col)
        d.arc([int(S * 0.32), int(S * 0.48), int(S * 0.68), int(S * 0.78)], 120, 210, fill=(0, 0, 0, 220), width=int(S * 0.07))

    elif metric == "baro":
        d.arc([int(S * 0.12), int(S * 0.14), int(S * 0.88), int(S * 0.90)], 150, 390, fill=col, width=int(S * 0.10))
        d.line([(cx, int(S * 0.58)), (int(S * 0.70), int(S * 0.32))], fill=col, width=int(S * 0.085))
        d.ellipse([cx - int(S * 0.09), int(S * 0.58) - int(S * 0.09), cx + int(S * 0.09), int(S * 0.58) + int(S * 0.09)], fill=col)

    return im.resize((size, size), Image.Resampling.LANCZOS)


def draw_temp_arrow(direction, rgb, w=12, h=18):
    s = 4
    W, H = w * s, h * s
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    col = (*rgb, 255)
    cx = W // 2
    lw = int(1.9 * s)
    if direction == "down":
        d.line([(cx, int(H * 0.18)), (cx, int(H * 0.80))], fill=col, width=lw)
        d.line([(int(W * 0.18), int(H * 0.56)), (cx, int(H * 0.82)), (int(W * 0.82), int(H * 0.56))], fill=col, width=lw, joint="curve")
    else:
        d.line([(cx, int(H * 0.82)), (cx, int(H * 0.20))], fill=col, width=lw)
        d.line([(int(W * 0.18), int(H * 0.44)), (cx, int(H * 0.18)), (int(W * 0.82), int(H * 0.44))], fill=col, width=lw, joint="curve")
    return im.resize((w, h), Image.Resampling.LANCZOS)


def draw_separator_bar(rgb, w=3, h=22):
    """Sleek 2px vertical red separator matching the official Coros Vertix 4 render."""
    s = 4
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([int(0.5 * s), 0, int((w - 0.5) * s), h * s], radius=int(1.0 * s), fill=(*rgb, 255))
    return im.resize((w, h), Image.Resampling.LANCZOS)


def draw_battery_icon(level_idx, w=36, h=18):
    """Sleek horizontal battery icon matching the official render."""
    s = 4
    W, H = w * s, h * s
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    is_low = level_idx <= 1
    frame_col = (224, 34, 4, 255) if is_low else (175, 175, 175, 255)
    fill_col = (224, 34, 4, 255) if is_low else (245, 245, 245, 255)

    body_w = int(W * 0.87)
    bw = int(2.0 * s)
    d.rounded_rectangle([bw // 2, bw // 2, body_w - bw // 2, H - bw // 2], radius=int(3.2 * s), outline=frame_col, width=bw)
    nub_y1 = int(H * 0.30)
    nub_y2 = int(H * 0.70)
    d.rounded_rectangle([body_w + int(1 * s), nub_y1, W - int(0.8 * s), nub_y2], radius=int(1.5 * s), fill=frame_col)

    ratios = [0.0, 0.20, 0.40, 0.60, 0.80, 1.0]
    ratio = ratios[level_idx]
    if ratio > 0:
        pad = int(4.2 * s)
        max_fw = body_w - 2 * pad
        fw = max(int(3.2 * s), int(max_fw * ratio))
        d.rounded_rectangle([pad, pad, pad + fw, H - pad], radius=int(1.4 * s), fill=fill_col)

    return im.resize((w, h), Image.Resampling.LANCZOS)


def generate_editor_assets():
    ed_dir = os.path.join(ASSETS_DIR, "editor")
    ensure_dir(ed_dir)

    mask_im = Image.new("RGBA", (480, 480), (0, 0, 0, 115))
    mask_im = apply_circle_mask(mask_im)
    mask_im.save(os.path.join(ed_dir, "mask.png"))

    s = 4
    tw, th = 168, 30
    tips = Image.new("RGBA", (tw * s, th * s), (0, 0, 0, 0))
    td = ImageDraw.Draw(tips)
    td.rounded_rectangle([2 * s, 2 * s, (tw - 2) * s, (th - 2) * s], radius=12 * s, fill=(236, 236, 236, 248), outline=(180, 180, 180, 255), width=int(1.5 * s))
    tips.resize((tw, th), Image.Resampling.LANCZOS).save(os.path.join(ed_dir, "tips.png"))

    for name, bw, bh in [("accent", 260, 86), ("slot", 104, 86)]:
        for state, col, lw in [("select", (255, 255, 255, 255), 3), ("unselect", (160, 160, 160, 140), 2)]:
            fr = Image.new("RGBA", (bw * s, bh * s), (0, 0, 0, 0))
            fd = ImageDraw.Draw(fr)
            fd.rounded_rectangle([lw * s, lw * s, (bw - lw) * s, (bh - lw) * s], radius=16 * s, outline=col, width=lw * s)
            fr.resize((bw, bh), Image.Resampling.LANCZOS).save(os.path.join(ed_dir, f"{state}_{name}.png"))

    f_prev = load_font(20, semibold=True)
    for key, label, _, _, rgb, _ in ACCENT_COLORS:
        im = Image.new("RGBA", (260, 86), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([18, 22, 58, 62], radius=10, fill=(*rgb, 255), outline=(255, 255, 255, 200), width=2)
        d.text((74, 30), label.upper(), font=f_prev, fill=(255, 255, 255, 255))
        im.save(os.path.join(ed_dir, f"accent_{key}.png"))

    f_slot = load_font(16, semibold=True)
    default_red = ACCENT_COLORS[0][4]
    for key, label, _, _ in SLOT_METRICS:
        im = Image.new("RGBA", (104, 86), (0, 0, 0, 0))
        ico = draw_slot_icon(key, default_red, size=34)
        im.paste(ico, ((104 - 34) // 2, 10), ico)
        d = ImageDraw.Draw(im)
        short = label.upper()[:8]
        bb = d.textbbox((0, 0), short, font=f_slot)
        tw_txt = bb[2] - bb[0]
        d.text(((104 - tw_txt) // 2, 52), short, font=f_slot, fill=(255, 255, 255, 255))
        im.save(os.path.join(ed_dir, f"slot_{key}.png"))


def compute_circular_opr(im_rgba):
    px = im_rgba.load()
    lit = 0.0
    total = 0
    r2 = 240 * 240
    for y in range(480):
        dy2 = (y - 239.5) ** 2
        for x in range(480):
            if (x - 239.5) ** 2 + dy2 <= r2:
                total += 1
                r, g, b, a = px[x, y]
                if a > 0:
                    lit += ((r + g + b) / (3.0 * 255.0)) * (a / 255.0)
    return (lit / total) * 100.0 if total else 0.0


def paste_sprite_string(canvas, text_str, folder, metrics_map, center_x, y, gap=2):
    key_map = {":": "colon", ".": "dot", "-": "dash", "%": "pct", "k": "k"}
    items = []
    total_w = 0
    for ch in text_str:
        k = key_map.get(ch, ch)
        if k not in metrics_map:
            continue
        im_g = Image.open(os.path.join(ASSETS_DIR, folder, f"{k}.png"))
        items.append(im_g)
        total_w += im_g.width
    if len(items) > 1:
        total_w += gap * (len(items) - 1)
    cur_x = round(center_x - total_w / 2)
    for g in items:
        canvas.paste(g, (cur_x, y), g)
        cur_x += g.width + gap
    return total_w


def render_mockup(time_str, date_parts, temps, slots, batt_pct, accent_rgb, aod=False, slot_metrics=None):
    im = Image.new("RGBA", (480, 480), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)

    # Clock (identical Y in normal & AOD!)
    clock_dir = os.path.join(ASSETS_DIR, "clock", "aod" if aod else "normal")
    chars = list(time_str)
    gap = 8
    total_w = 0
    glyph_ims = []
    for ch in chars:
        name = "colon" if ch == ":" else ch
        g = Image.open(os.path.join(clock_dir, f"{name}.png"))
        glyph_ims.append((ch, g))
        total_w += g.width
    total_w += gap * (len(chars) - 1)
    cur_x = round((480 - total_w) / 2)
    clock_y = 162
    for ch, g in glyph_ims:
        im.paste(g, (cur_x, clock_y), g)
        cur_x += g.width + gap

    if aod:
        return apply_circle_mask(im)

    # Row 1: Date (WED  02  DEC)
    f_date_reg = load_font(27, semibold=False)
    f_date_day = load_font(29, semibold=True)
    w_day, w_num, w_mon = date_parts
    b1 = d.textbbox((0, 0), w_day, font=f_date_reg)
    b2 = d.textbbox((0, 0), w_num, font=f_date_day)
    b3 = d.textbbox((0, 0), w_mon, font=f_date_reg)
    sp = 16
    date_tw = (b1[2] - b1[0]) + sp + (b2[2] - b2[0]) + sp + (b3[2] - b3[0])
    dx = round((480 - date_tw) / 2)
    dy = 60
    d.text((dx - b1[0], dy + 1), w_day, font=f_date_reg, fill=(242, 242, 242, 255))
    dx += (b1[2] - b1[0]) + sp
    d.text((dx - b2[0], dy), w_num, font=f_date_day, fill=(*accent_rgb, 255))
    dx += (b2[2] - b2[0]) + sp
    d.text((dx - b3[0], dy + 1), w_mon, font=f_date_reg, fill=(242, 242, 242, 255))

    # Row 2: Temp strip (↓ 12°  |  18°C  |  ↑ 24°)
    low_s, cur_s, high_s = temps
    arrow_dn = draw_temp_arrow("down", accent_rgb, 12, 18)
    arrow_up = draw_temp_arrow("up", accent_rgb, 12, 18)
    sep = draw_separator_bar(accent_rgb, 3, 22)

    f_tmm = load_font(24, semibold=False)
    f_tcur = load_font(27, semibold=False)

    im.paste(sep, (182, 110), sep)
    im.paste(sep, (295, 110), sep)

    lb = d.textbbox((0, 0), low_s, font=f_tmm)
    lw_t = lb[2] - lb[0]
    lx = round(129 - (12 + 5 + lw_t) / 2)
    im.paste(arrow_dn, (lx, 112), arrow_dn)
    d.text((lx + 17 - lb[0], 108), low_s, font=f_tmm, fill=(224, 224, 224, 255))

    cb = d.textbbox((0, 0), cur_s, font=f_tcur)
    cw_t = cb[2] - cb[0]
    d.text((round(240 - cw_t / 2) - cb[0], 106), cur_s, font=f_tcur, fill=(255, 255, 255, 255))

    hb = d.textbbox((0, 0), high_s, font=f_tmm)
    hw_t = hb[2] - hb[0]
    hx = round(351 - (12 + 5 + hw_t) / 2)
    im.paste(arrow_up, (hx, 112), arrow_up)
    d.text((hx + 17 - hb[0], 108), high_s, font=f_tmm, fill=(224, 224, 224, 255))

    # Row 4: 3 Metric Columns at cx = 122, 240, 358 using exact Bai Jamjuree sprites
    centers = [122, 240, 358]
    for cx, (m_key, val_s) in zip(centers, slots):
        ico = draw_slot_icon(m_key, accent_rgb, 34)
        im.paste(ico, (cx - 17, 296), ico)
        paste_sprite_string(im, val_s, "data/slot", slot_metrics, cx, 342, gap=2)

    # Row 5: Bottom Battery ([icon] 38%) using exact Bai Jamjuree sprites
    b_idx = 0 if batt_pct <= 5 else min(5, max(1, math.ceil(batt_pct / 20.0)))
    b_ico = draw_battery_icon(b_idx, 36, 18)
    b_str = f"{batt_pct}%"
    key_map = {"%": "pct"}
    b_glyphs = [Image.open(os.path.join(ASSETS_DIR, "data", "slot", f"{key_map.get(c, c)}.png")) for c in b_str]
    bt_w = sum(g.width for g in b_glyphs) + 2 * (len(b_glyphs) - 1)
    btotal = 36 + 10 + bt_w
    bx = round(240 - btotal / 2)
    im.paste(b_ico, (bx, 405), b_ico)
    cx_b = bx + 46
    for g in b_glyphs:
        im.paste(g, (cx_b, 401), g)
        cx_b += g.width + 2

    return apply_circle_mask(im)


def main():
    ensure_dir(ASSETS_DIR)
    ensure_dir(WATCHFACE_DIR)
    ensure_dir(PREVIEW_DIR)

    # 1. Clock normal & AOD glyphs (Bai Jamjuree SemiBold + subtle silver bottom gradient)
    norm_dir = os.path.join(ASSETS_DIR, "clock", "normal")
    aod_dir = os.path.join(ASSETS_DIR, "clock", "aod")
    ensure_dir(norm_dir)
    ensure_dir(aod_dir)

    clock_metrics = {"normal": {}, "aod": {}}
    glyphs = [(str(i), str(i)) for i in range(10)] + [(":", "colon")]
    for ch, name in glyphs:
        im_n = render_clock_glyph(ch, (255, 255, 255, 255), target_h=104, gradient=True)
        im_n.save(os.path.join(norm_dir, f"{name}.png"))
        clock_metrics["normal"][ch] = {"w": im_n.width, "h": im_n.height}

        im_aod_src = render_clock_glyph(ch, (224, 224, 224, 255), target_h=104, gradient=False)
        im_aod = im_aod_src if ch == ":" else render_outline_glyph(im_aod_src, (224, 224, 224, 255), stroke_px=2.8)
        im_aod.save(os.path.join(aod_dir, f"{name}.png"))
        clock_metrics["aod"][ch] = {"w": im_aod.width, "h": im_aod.height}

    # 2. Temperature TEXT_IMG font sets (Bai Jamjuree Medium)
    for folder, color_rgba, th, units in [
        ("temp_cur", (255, 255, 255, 255), 26, [("degc", "°C"), ("degf", "°F")]),
        ("temp_mm",  (224, 224, 224, 255), 23, [("deg", "°")]),
    ]:
        tdir = os.path.join(ASSETS_DIR, "data", folder)
        ensure_dir(tdir)
        for d_i in range(10):
            render_small_text_glyph(str(d_i), color_rgba, target_h=th).save(os.path.join(tdir, f"{d_i}.png"))
        render_small_text_glyph("-", color_rgba, target_h=th).save(os.path.join(tdir, "minus.png"))
        render_small_text_glyph("--", color_rgba, target_h=th).save(os.path.join(tdir, "invalid.png"))
        for uname, ustr in units:
            render_small_text_glyph(ustr, color_rgba, target_h=th).save(os.path.join(tdir, f"{uname}.png"))

    # 3. Secondary Sprite Font for bottom 3 metric columns + battery (Bai Jamjuree Medium 25px)
    slot_dir = os.path.join(ASSETS_DIR, "data", "slot")
    ensure_dir(slot_dir)
    slot_glyph_specs = [
        ("0", "0"), ("1", "1"), ("2", "2"), ("3", "3"), ("4", "4"),
        ("5", "5"), ("6", "6"), ("7", "7"), ("8", "8"), ("9", "9"),
        ("colon", ":"), ("dot", "."), ("dash", "-"), ("pct", "%"), ("k", "k"),
    ]
    slot_metrics = {}
    for fname, ch in slot_glyph_specs:
        im_g = render_small_text_glyph(ch, (245, 245, 245, 255), target_h=25, semibold=False)
        im_g.save(os.path.join(slot_dir, f"{fname}.png"))
        slot_metrics[fname] = {"w": im_g.width, "h": im_g.height}
    render_small_text_glyph("--", (245, 245, 245, 255), target_h=25, semibold=False).save(os.path.join(slot_dir, "invalid.png"))

    # 4. Accent-colored separators, temp arrows, and slot icons
    for c_key, _, _, _, rgb, _ in ACCENT_COLORS:
        t_ico_dir = os.path.join(ASSETS_DIR, "icons", "temp", c_key)
        ensure_dir(t_ico_dir)
        draw_temp_arrow("down", rgb, 12, 18).save(os.path.join(t_ico_dir, "down.png"))
        draw_temp_arrow("up", rgb, 12, 18).save(os.path.join(t_ico_dir, "up.png"))
        draw_separator_bar(rgb, 3, 22).save(os.path.join(t_ico_dir, "sep.png"))

        s_ico_dir = os.path.join(ASSETS_DIR, "icons", "slot", c_key)
        ensure_dir(s_ico_dir)
        for m_key, _, _, _ in SLOT_METRICS:
            draw_slot_icon(m_key, rgb, 34).save(os.path.join(s_ico_dir, f"{m_key}.png"))

    # 5. Horizontal battery icons (0..5)
    bdir = os.path.join(ASSETS_DIR, "icons", "batt")
    ensure_dir(bdir)
    for idx in range(6):
        draw_battery_icon(idx, 36, 18).save(os.path.join(bdir, f"{idx}.png"))

    # 6. Editor assets
    generate_editor_assets()

    # 7. Write watchface/glyphs.js
    js_lines = [
        "// Auto-generated by scripts/generate_assets.py — do not edit manually",
        f"export const GLYPH_METRICS = {json.dumps(clock_metrics, indent=2)}",
        "",
        f"export const SLOT_FONT_METRICS = {json.dumps(slot_metrics, indent=2)}",
        "",
        "export const ACCENT_COLORS = " + json.dumps([
            {"key": k, "label": en, "labelSc": sc, "labelTc": tc, "hex": hx}
            for k, en, sc, tc, _, hx in ACCENT_COLORS
        ], indent=2, ensure_ascii=False),
        "",
        "export const SLOT_METRICS = " + json.dumps([
            {"key": k, "label": en, "labelSc": sc, "labelTc": tc}
            for k, en, sc, tc in SLOT_METRICS
        ], indent=2, ensure_ascii=False),
        "",
    ]
    with open(os.path.join(WATCHFACE_DIR, "glyphs.js"), "w", encoding="utf-8") as f:
        f.write("\n".join(js_lines))

    # 8. Render previews & high-res 324x324 icon.png
    red_rgb = ACCENT_COLORS[0][4]
    prev_ref = render_mockup(
        "08:36", ("MON", "20", "OCT"), ("12°", "18°C", "24°"),
        [("sunrise", "06:42"), ("alt", "45"), ("sunset", "19:58")],
        90, red_rgb, aod=False, slot_metrics=slot_metrics
    )
    prev_ref.save(os.path.join(PREVIEW_DIR, "preview_normal.png"))

    prev_store = render_mockup(
        "10:09", ("WED", "02", "DEC"), ("11°", "18°C", "24°"),
        [("sunrise", "06:42"), ("alt", "1240"), ("sunset", "19:58")],
        84, red_rgb, aod=False, slot_metrics=slot_metrics
    )
    prev_store.save(os.path.join(PREVIEW_DIR, "preview_store_1009.png"))
    prev_store.resize((324, 324), Image.Resampling.LANCZOS).save(os.path.join(ASSETS_DIR, "icon.png"))

    prev_aod_1009 = render_mockup("10:09", ("WED", "02", "DEC"), ("", "", ""), [], 0, red_rgb, aod=True, slot_metrics=slot_metrics)
    prev_aod_8888 = render_mockup("88:88", ("WED", "02", "DEC"), ("", "", ""), [], 0, red_rgb, aod=True, slot_metrics=slot_metrics)
    prev_aod_1009.save(os.path.join(PREVIEW_DIR, "preview_aod_1009.png"))
    prev_aod_8888.save(os.path.join(PREVIEW_DIR, "preview_aod_8888.png"))

    opr_1009 = compute_circular_opr(prev_aod_1009)
    opr_8888 = compute_circular_opr(prev_aod_8888)
    print("Assets regenerated successfully (Bai Jamjuree + Signal Red #E02204).")
    print(f"AOD OPR (10:09): {opr_1009:.2f}%  |  AOD OPR (88:88): {opr_8888:.2f}%  (Limit: <= 10.00%)")


if __name__ == "__main__":
    main()
