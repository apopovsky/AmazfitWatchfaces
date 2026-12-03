import json
import math
import os
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT_DIR = os.path.dirname(BASE_DIR)
ASSETS_DIR = os.path.join(BASE_DIR, "assets", "rocky")
WATCHFACE_DIR = os.path.join(BASE_DIR, "watchface")
DOCS_DIR = os.path.join(ROOT_DIR, "docs")
ARTIFACT_DIR = os.environ.get("PREVIEW_DIR", os.path.join(BASE_DIR, "preview"))
os.makedirs(ARTIFACT_DIR, exist_ok=True)

COLORS = [
    ("lavender", "Lavender", "薰衣草", "薰衣草", (198, 164, 255), (140, 115, 182), 0xC6A4FF, 0x8C73B6),
    ("white",    "White",    "白色",   "白色",   (255, 255, 255), (175, 175, 175), 0xFFFFFF, 0xAFAFAF),
    ("mint",     "Mint",     "薄荷",   "薄荷",   (46, 255, 166),  (32, 180, 118),  0x2EFFA6, 0x20B476),
    ("cyan",     "Cyan",     "青色",   "青色",   (41, 217, 255),  (28, 152, 180),  0x29D9FF, 0x1C98B4),
    ("blue",     "Blue",     "蓝色",   "藍色",   (24, 144, 255),  (20, 105, 190),  0x1890FF, 0x1469BE),
    ("orange",   "Orange",   "橙色",   "橙色",   (255, 126, 24),  (185, 90, 18),   0xFF7E18, 0xB95A12),
    ("amber",    "Amber",    "琥珀",   "琥珀",   (245, 162, 24),  (175, 115, 18),  0xF5A218, 0xAF7312),
    ("red",      "Red",      "红色",   "紅色",   (255, 77, 90),   (185, 55, 65),   0xFF4D5A, 0xB93741),
]

STYLE_STATES = [
    ("solid",                "Solid",   "实心",     "實心",     True,  True),
    ("outline",              "Outline", "描边",     "描邊",     False, False),
    ("on_solid_off_outline", "Sol/Out", "实心/描边", "實心/描邊", True,  False),
    ("on_outline_off_solid", "Out/Sol", "描边/实心", "描邊/實心", False, True),
]

CLOCK_COMBOS = []
for c_key, c_label, c_sc, c_tc, _rgb, _aod_rgb, hex_norm, hex_aod in COLORS:
    for s_key, s_name, s_sc, s_tc, norm_solid, aod_solid in STYLE_STATES:
        CLOCK_COMBOS.append({
            "comboKey": f"{c_key}_{s_key}",
            "colorKey": c_key,
            "colorName": c_label,
            "normalHex": hex_norm,
            "aodHex": hex_aod,
            "styleKey": s_key,
            "styleName": s_name,
            "normalSolid": norm_solid,
            "aodSolid": aod_solid,
            "title": f"{c_label}: {s_name}",
            "titleSc": f"{c_sc}: {s_sc}",
            "titleTc": f"{c_tc}: {s_tc}",
        })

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
    ("batt",  "BATT",   "电量",  "電量",  "64%"),
]

HEART_RGB = (255, 67, 90)
HEART_HEX = 0xFF435A

FONT_BAHN = r"C:\Windows\Fonts\bahnschrift.ttf"
FONT_ARIAL_BLACK = r"C:\Windows\Fonts\ariblk.ttf"
FONT_ARIAL_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_SEGOE_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def load_bahn(size, weight=700, width=100):
    font = ImageFont.truetype(FONT_BAHN, size)
    try:
        font.set_variation_by_axes([weight, width])
    except Exception:
        pass
    return font


def apply_circle_mask(im):
    mask_c = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask_c).ellipse([0, 0, im.width - 1, im.height - 1], fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask_c)
    return out


def render_lavender_glyph(ch, color_rgba, target_h=98, outline=False):
    """Render bold geometric sans digits sized for round-screen safe margins."""
    scale = 4
    H = target_h * scale
    if ch == ":":
        W = 20 * scale
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        dot_d = 18 * scale
        x0 = (W - dot_d) // 2
        for frac in (0.21, 0.61):
            y0 = int(H * frac)
            d.ellipse([x0, y0, x0 + dot_d, y0 + dot_d], fill=color_rgba)
        return im.resize((20, target_h), Image.Resampling.LANCZOS)

    canvas_w, canvas_h = 1000, 1000
    font_path = FONT_ARIAL_BLACK if os.path.exists(FONT_ARIAL_BLACK) else FONT_ARIAL_BOLD
    font = ImageFont.truetype(font_path, int(target_h * scale * 1.22))
    im = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((150, 100), ch, font=font, fill=color_rgba, stroke_width=int(1.6 * scale), stroke_fill=color_rgba)

    ref = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    ImageDraw.Draw(ref).text((150, 100), "0", font=font, fill=color_rgba, stroke_width=int(1.6 * scale), stroke_fill=color_rgba)
    rb = ref.getbbox()
    bb = im.getbbox()
    pad_y = 6
    top = max(0, min(rb[1], bb[1]) - pad_y)
    bottom = min(canvas_h, max(rb[3], bb[3]) + pad_y)
    cropped = im.crop((bb[0], top, bb[2], bottom))
    raw_ratio = cropped.width / max(1, rb[2] - rb[0])
    target_w = 48 if ch == "1" else max(64, round(74 * raw_ratio))

    if not outline:
        return cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)

    w_hi, h_hi = target_w * scale, target_h * scale
    im_hi = cropped.resize((w_hi, h_hi), Image.Resampling.LANCZOS)
    alpha = im_hi.getchannel("A")

    pad = 24
    padded = Image.new("L", (w_hi + 2 * pad, h_hi + 2 * pad), 0)
    padded.paste(alpha, (pad, pad))
    stroke_hi = 14
    eroded_padded = padded.filter(ImageFilter.MinFilter(size=2 * stroke_hi + 1))
    eroded = eroded_padded.crop((pad, pad, pad + w_hi, pad + h_hi))
    outline_alpha = ImageChops.subtract(alpha, eroded)

    out_hi = Image.new("RGBA", (w_hi, h_hi), (*color_rgba[:3], 255))
    out_hi.putalpha(outline_alpha)
    return out_hi.resize((target_w, target_h), Image.Resampling.LANCZOS)


def generate_clock_sets():
    metrics = {"normal": {}, "aod": {}}
    glyphs = [(str(d), str(d)) for d in range(10)] + [(":", "colon")]

    for key, _, _, _, rgb, aod_rgb, _, _ in COLORS:
        rgba = (*rgb, 255)
        aod_rgba = (*aod_rgb, 255)

        dir_norm = os.path.join(ASSETS_DIR, "clock", key)
        dir_norm_out = os.path.join(ASSETS_DIR, "clock_outline", key)
        dir_aod = os.path.join(ASSETS_DIR, "clock_aod", key)
        dir_aod_out = os.path.join(ASSETS_DIR, "clock_aod_outline", key)
        for dpath in (dir_norm, dir_norm_out, dir_aod, dir_aod_out):
            ensure_dir(dpath)

        for ch, name in glyphs:
            im_n = render_lavender_glyph(ch, rgba, 98, outline=False)
            im_n.save(os.path.join(dir_norm, f"{name}.png"))
            render_lavender_glyph(ch, rgba, 98, outline=True).save(os.path.join(dir_norm_out, f"{name}.png"))
            if key == "white":
                metrics["normal"][ch] = {"w": im_n.width, "h": im_n.height}

            im_aod = render_lavender_glyph(ch, aod_rgba, 98, outline=False)
            im_aod.save(os.path.join(dir_aod, f"{name}.png"))
            render_lavender_glyph(ch, aod_rgba, 98, outline=True).save(os.path.join(dir_aod_out, f"{name}.png"))
            if key == "white":
                metrics["aod"][ch] = {"w": im_aod.width, "h": im_aod.height}

    return metrics


def generate_data_digits():
    font_path = FONT_SEGOE_BOLD if os.path.exists(FONT_SEGOE_BOLD) else FONT_ARIAL_BOLD

    def render_fixed_data_glyph(ch, rgb, size_px=34):
        scale = 4
        font = ImageFont.truetype(font_path, int(size_px * scale))
        ref = Image.new("RGBA", (260, 260), (0, 0, 0, 0))
        ImageDraw.Draw(ref).text((40, 40), "0", font=font, fill=(*rgb, 255))
        rb = ref.getbbox()

        im = Image.new("RGBA", (260, 260), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((40, 40), ch, font=font, fill=(*rgb, 255))
        bb = im.getbbox()
        if not bb:
            return Image.new("RGBA", (18, 30), (0, 0, 0, 0))
        top = min(rb[1], bb[1]) - 4
        bottom = max(rb[3], bb[3]) + 4
        pad_x = 4 if ch in ("-", "°", "%") else 2
        crop = im.crop((bb[0] - pad_x, top, bb[2] + pad_x, bottom))
        nw = max(1, round(crop.width / scale))
        nh = max(1, round(crop.height / scale))
        return crop.resize((nw, nh), Image.Resampling.LANCZOS)

    white_dir = os.path.join(ASSETS_DIR, "data", "white")
    ensure_dir(white_dir)
    for d in range(10):
        render_fixed_data_glyph(str(d), (255, 255, 255), 34).save(os.path.join(white_dir, f"{d}.png"))
    render_fixed_data_glyph("-", (255, 255, 255), 34).save(os.path.join(white_dir, "minus.png"))
    render_fixed_data_glyph("°", (255, 255, 255), 34).save(os.path.join(white_dir, "degree.png"))
    render_fixed_data_glyph("%", (255, 255, 255), 34).save(os.path.join(white_dir, "percent.png"))
    render_fixed_data_glyph("--", (140, 140, 140), 31).save(os.path.join(white_dir, "invalid.png"))

    top_dir = os.path.join(ASSETS_DIR, "data", "top")
    ensure_dir(top_dir)
    for d in range(10):
        render_fixed_data_glyph(str(d), (255, 255, 255), 31).save(os.path.join(top_dir, f"{d}.png"))
    render_fixed_data_glyph("-", (255, 255, 255), 31).save(os.path.join(top_dir, "minus.png"))
    render_fixed_data_glyph("°", (255, 255, 255), 31).save(os.path.join(top_dir, "degree.png"))
    render_fixed_data_glyph("%", (255, 255, 255), 31).save(os.path.join(top_dir, "percent.png"))
    render_fixed_data_glyph("--", (140, 140, 140), 29).save(os.path.join(top_dir, "invalid.png"))


def draw_battery_icon(level_frac, fill_rgb, out_path):
    scale = 4
    w, h = 44 * scale, 22 * scale
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, w - 14, h - 2], radius=5 * scale, outline=(255, 255, 255, 255), width=int(2.0 * scale))
    d.rounded_rectangle([w - 12, 6 * scale, w - 2, h - 6 * scale], radius=2 * scale, fill=(255, 255, 255, 255))
    inner_x0, inner_y0 = 6 * scale, 5 * scale
    inner_x1, inner_y1 = w - 18, h - 5 * scale
    max_fill = inner_x1 - inner_x0
    fw = max(2 * scale, int(max_fill * level_frac))
    if level_frac > 0.02:
        d.rounded_rectangle([inner_x0, inner_y0, inner_x0 + fw, inner_y1], radius=2 * scale, fill=(*fill_rgb, 255))
    im.resize((44, 22), Image.Resampling.LANCZOS).save(out_path)


def generate_icons():
    for key, _, _, _, rgb, _, _, _ in COLORS:
        bdir = os.path.join(ASSETS_DIR, "icons", "battery", key)
        ensure_dir(bdir)
        for idx, frac in enumerate([0.15, 0.35, 0.60, 0.82, 1.0]):
            draw_battery_icon(frac, rgb, os.path.join(bdir, f"{idx}.png"))

    icons_dir = os.path.join(ASSETS_DIR, "icons")
    ensure_dir(icons_dir)
    scale = 4
    w, h = 30 * scale, 28 * scale
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = []
    for deg in range(0, 360, 2):
        t = math.radians(deg)
        x = 16 * (math.sin(t) ** 3)
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        px = w / 2 + x * (w / 36.0)
        py = h / 2 + y * (h / 35.0) - 2
        pts.append((px, py))
    d.polygon(pts, fill=(*HEART_RGB, 255))
    im.resize((30, 28), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "heart.png"))

    # Separate Night Status Badge (18x18 crescent moon)
    ns = 4
    nim = Image.new("RGBA", (18 * ns, 18 * ns), (0, 0, 0, 0))
    nd = ImageDraw.Draw(nim)
    ncx, ncy = 9 * ns, 9 * ns
    nd.ellipse([ncx - 7 * ns, ncy - 7 * ns, ncx + 7 * ns, ncy + 7 * ns], fill=(198, 164, 255, 255))
    nd.ellipse([ncx - 2 * ns, ncy - 9 * ns, ncx + 10 * ns, ncy + 3 * ns], fill=(0, 0, 0, 0))
    nim.resize((18, 18), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "night.png"))

    wdir = os.path.join(icons_dir, "weather")
    ensure_dir(wdir)

    def draw_cloud(d, cx, cy, s, color=(235, 225, 255, 255)):
        d.ellipse([cx - 11 * s, cy - 5 * s, cx + 2 * s, cy + 8 * s], fill=color)
        d.ellipse([cx - 5 * s, cy - 10 * s, cx + 9 * s, cy + 5 * s], fill=color)
        d.ellipse([cx + 2 * s, cy - 4 * s, cx + 13 * s, cy + 8 * s], fill=color)
        d.rounded_rectangle([cx - 10 * s, cy + 1 * s, cx + 12 * s, cy + 8 * s], radius=3 * s, fill=color)

    def draw_sun(d, cx, cy, s, color=(255, 210, 70, 255)):
        d.ellipse([cx - 6 * s, cy - 6 * s, cx + 6 * s, cy + 6 * s], fill=color)
        for a in range(0, 360, 45):
            r1, r2 = 8 * s, 11.5 * s
            rad = math.radians(a)
            d.line(
                [cx + r1 * math.cos(rad), cy + r1 * math.sin(rad), cx + r2 * math.cos(rad), cy + r2 * math.sin(rad)],
                fill=color,
                width=max(2, int(2.2 * s)),
            )

    def draw_rain(d, cx, cy, s, count=3):
        for i in range(count):
            ox = cx - (count - 1) * 3.8 * s + i * 7.6 * s
            d.line([ox, cy + 9 * s, ox - 2 * s, cy + 14 * s], fill=(120, 195, 255, 255), width=max(2, int(2.2 * s)))

    def draw_snow(d, cx, cy, s, count=3):
        for i in range(count):
            ox = cx - (count - 1) * 3.8 * s + i * 7.6 * s
            d.ellipse([ox - 2 * s, cy + 9 * s, ox + 2 * s, cy + 13 * s], fill=(230, 245, 255, 255))

    def draw_bolt(d, cx, cy, s):
        pts = [(cx + 1 * s, cy + 6 * s), (cx - 3.5 * s, cy + 11 * s), (cx + 0.5 * s, cy + 11 * s), (cx - 2 * s, cy + 16 * s), (cx + 4.5 * s, cy + 10 * s), (cx + 0.5 * s, cy + 10 * s)]
        d.polygon(pts, fill=(255, 215, 65, 255))

    for idx in range(29):
        s = 4
        im = Image.new("RGBA", (30 * s, 28 * s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cx, cy = 15 * s, 13 * s
        sc = s * 0.88
        if idx in (3, 28):
            draw_sun(d, cx, cy + 1 * sc, sc)
        elif idx in (0, 4, 26):
            draw_cloud(d, cx, cy, sc)
        elif idx in (1, 5, 7, 10, 18, 21, 24, 27):
            draw_cloud(d, cx, cy - 2 * sc, sc * 0.95)
            draw_rain(d, cx, cy - 2 * sc, sc, 3 if idx in (7, 10, 18, 21, 24) else 2)
        elif idx in (2, 6, 8, 9, 16):
            draw_cloud(d, cx, cy - 2 * sc, sc * 0.95)
            draw_snow(d, cx, cy - 2 * sc, sc, 3)
        elif idx in (12, 19):
            draw_cloud(d, cx, cy - 2 * sc, sc * 0.95)
            draw_rain(d, cx - 2 * sc, cy - 2 * sc, sc, 2)
            draw_snow(d, cx + 4 * sc, cy - 2 * sc, sc, 1)
        elif idx in (15, 20):
            draw_cloud(d, cx, cy - 3 * sc, sc * 0.95)
            draw_bolt(d, cx, cy - 3 * sc, sc)
        elif idx in (13, 14, 17, 11, 22, 23):
            for row in (-4, 0, 4):
                d.rounded_rectangle([cx - 11 * sc, cy + row * sc - sc, cx + 11 * sc, cy + row * sc + sc], radius=sc, fill=(205, 205, 205, 255))
        else:
            draw_sun(d, cx + 5 * sc, cy - 4 * sc, sc * 0.7)
            draw_cloud(d, cx - 1 * sc, cy + 1 * sc, sc * 0.9)
        im.resize((30, 28), Image.Resampling.LANCZOS).save(os.path.join(wdir, f"{idx}.png"))


def generate_backgrounds():
    """Generate transparent RGBA background with top battery capsule and separate pill sprites."""
    s = 4
    pills_dir = os.path.join(ASSETS_DIR, "pills")
    ensure_dir(pills_dir)

    for key, _, _, _, rgb, _, _, _ in COLORS:
        im = Image.new("RGBA", (480 * s, 480 * s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)

        # Top battery capsule outline in secondary accent color (x=164..316, y=38..80, radius=21)
        d.rounded_rectangle(
            [164 * s, 38 * s, 316 * s, 80 * s],
            radius=21 * s,
            fill=(0, 0, 0, 0),
            outline=(*rgb, 255),
            width=int(2.2 * s),
        )
        apply_circle_mask(im.resize((480, 480), Image.Resampling.LANCZOS)).save(os.path.join(ASSETS_DIR, f"bg_{key}.png"))

        # Biometric pill sprite (168x66) used independently for left pill (x=68, y=282) & right pill (x=244, y=282)
        pill_border = (int(rgb[0] * 0.78), int(rgb[1] * 0.78), int(rgb[2] * 0.78), 255)
        pw, ph = 168, 66
        pim = Image.new("RGBA", (pw * s, ph * s), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pim)
        rx0, ry0 = 2 * s, 2 * s
        rx1, ry1 = (pw - 2) * s, (ph - 2) * s
        rmid_x = (pw // 2) * s
        pd.rounded_rectangle(
            [rx0, ry0, rx1, ry1],
            radius=16 * s,
            fill=(0, 0, 0, 0),
            outline=pill_border,
            width=int(2.0 * s),
        )
        pd.line(
            [(rmid_x, 12 * s), (rmid_x, (ph - 12) * s)],
            fill=pill_border,
            width=int(1.6 * s),
        )
        pim.resize((pw, ph), Image.Resampling.LANCZOS).save(os.path.join(pills_dir, f"pill_{key}.png"))


def generate_editor_assets():
    edir = os.path.join(ASSETS_DIR, "editor")
    ensure_dir(edir)
    for old_f in os.listdir(edir):
        if old_f.endswith(".png"):
            os.remove(os.path.join(edir, old_f))

    # 1. Neutral-Gray Full-Watchface Edit Mask (480x480) — circular clipped with transparent corners
    mask = Image.new("RGBA", (480, 480), (0, 0, 0, 220))
    dm = ImageDraw.Draw(mask)

    dm.arc([12, 12, 468, 468], start=132, end=228, fill=(32, 32, 32, 255), width=7)
    dm.arc([12, 12, 468, 468], start=132, end=218, fill=(96, 96, 96, 255), width=7)
    dm.arc([12, 12, 468, 468], start=-48, end=48, fill=(32, 32, 32, 255), width=7)
    dm.arc([12, 12, 468, 468], start=-38, end=48, fill=(96, 96, 96, 255), width=7)

    colon_im = Image.open(os.path.join(ASSETS_DIR, "clock", "white", "colon.png")).convert("RGBA")
    mask.alpha_composite(colon_im, (230, 166))

    for px in (68, 244):
        dm.rounded_rectangle([px + 2, 284, px + 166, 346], radius=16, fill=(16, 16, 16, 255), outline=(92, 92, 92, 255), width=2)
        dm.line([(px + 84, 294), (px + 84, 336)], fill=(92, 92, 92, 255), width=1)

    heart_im = Image.open(os.path.join(ASSETS_DIR, "icons", "heart.png")).convert("RGBA")
    r, g, b, a = heart_im.split()
    heart_dim = Image.merge("RGBA", (r, g, b, a.point(lambda p: int(p * 0.72))))
    mask.alpha_composite(heart_dim, (198, 358))
    font_hr = ImageFont.truetype(FONT_SEGOE_BOLD, 30)
    dm.text((236, 353), "47", font=font_hr, fill=(180, 180, 180, 255))

    spark_pts = [
        (175, 408), (185, 403), (195, 407), (205, 399), (215, 406),
        (225, 403), (235, 409), (245, 407), (255, 401), (265, 408),
        (275, 404), (285, 400), (295, 405), (305, 406),
    ]
    dm.line(spark_pts, fill=(185, 50, 68, 255), width=3)
    lx, ly = spark_pts[-1]
    dm.ellipse([lx - 3, ly - 3, lx + 3, ly + 3], fill=(185, 50, 68, 255))
    apply_circle_mask(mask).save(os.path.join(edir, "mask.png"))

    # 2. Custom-sized select / unselect frames for the 3 zone dimensions
    frame_specs = [
        (244, 112, 24),
        (184, 122, 16),
        (82, 66, 14),
    ]
    for fw, fh, rad in frame_specs:
        for prefix, border_col, bw in [
            ("select", (255, 255, 255, 255), 3),
            ("unselect", (110, 110, 110, 190), 2),
        ]:
            im = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle([1, 1, fw - 2, fh - 2], radius=rad, outline=border_col, width=bw)
            im.save(os.path.join(edir, f"{prefix}_{fw}x{fh}.png"))

    # 3. High-Contrast Light Tooltip Pill (164x28) — firmware draws tip text in black (#000000)
    tips = Image.new("RGBA", (164, 28), (0, 0, 0, 0))
    dt = ImageDraw.Draw(tips)
    dt.rounded_rectangle([1, 1, 162, 26], radius=11, fill=(238, 238, 238, 248), outline=(80, 80, 80, 255), width=1)
    tips.save(os.path.join(edir, "tips.png"))

    # 4. Synchronized Secondary Color Preview (244x112): Battery Capsule + Weather/Date + Side Arcs
    font_bat = ImageFont.truetype(FONT_SEGOE_BOLD, 24)
    font_sec_sub = ImageFont.truetype(FONT_SEGOE_BOLD, 20)
    bat_icon = Image.open(os.path.join(ASSETS_DIR, "icons", "battery", "white", "2.png")).convert("RGBA")
    w_sun = Image.open(os.path.join(ASSETS_DIR, "icons", "weather", "3.png")).convert("RGBA").resize((24, 22), Image.Resampling.LANCZOS)

    for key, _label, _sc, _tc, rgb, _, _, _ in COLORS:
        im_sec = Image.new("RGBA", (244, 112), (0, 0, 0, 0))
        dsec = ImageDraw.Draw(im_sec)

        dsec.arc([6, 14, 34, 96], start=135, end=225, fill=(*rgb, 255), width=5)
        dsec.arc([210, 14, 238, 96], start=-45, end=45, fill=(*rgb, 255), width=5)

        dsec.rounded_rectangle([46, 4, 198, 46], radius=21, fill=(14, 14, 14, 245), outline=(*rgb, 255), width=2)
        im_sec.alpha_composite(bat_icon, (64, 14))
        dsec.text((116, 8), "64%", font=font_bat, fill=(255, 255, 255, 255))

        # Bottom row: 18° | SUN 08 NOV centered in x=26..218
        b_deg = dsec.textbbox((0, 0), "18°", font=font_sec_sub)
        b_day = dsec.textbbox((0, 0), "SUN", font=font_sec_sub)
        b_08 = dsec.textbbox((0, 0), "08", font=font_sec_sub)
        b_nov = dsec.textbbox((0, 0), "NOV", font=font_sec_sub)
        w_deg = b_deg[2] - b_deg[0]
        w_day = b_day[2] - b_day[0]
        w_08 = b_08[2] - b_08[0]
        w_nov = b_nov[2] - b_nov[0]
        row_w = 24 + 4 + w_deg + 8 + 2 + 8 + w_day + 5 + w_08 + 5 + w_nov
        rx = (244 - row_w) // 2
        row_y = 69

        im_sec.alpha_composite(w_sun, (rx, row_y + 1))
        rx += 28
        dsec.text((rx - b_deg[0], row_y - b_deg[1]), "18°", font=font_sec_sub, fill=(255, 255, 255, 255))
        rx += w_deg + 8
        dsec.line([(rx, row_y + 1), (rx, row_y + 20)], fill=(125, 125, 125, 255), width=2)
        rx += 10
        dsec.text((rx - b_day[0], row_y - b_day[1]), "SUN", font=font_sec_sub, fill=(*rgb, 255))
        rx += w_day + 5
        dsec.text((rx - b_08[0], row_y - b_08[1]), "08", font=font_sec_sub, fill=(255, 255, 255, 255))
        rx += w_08 + 5
        dsec.text((rx - b_nov[0], row_y - b_nov[1]), "NOV", font=font_sec_sub, fill=(*rgb, 255))

        im_sec.save(os.path.join(edir, f"sec_{key}.png"))

    # 5. Unified Clock Previews (184x122): 8 Colors x 4 States = 32 sprites per side
    font_tag = ImageFont.truetype(FONT_SEGOE_BOLD, 13)
    for side_prefix, d_left, d_right, scale_f in [
        ("left", "1", "0", 0.88),
        ("right", "0", "9", 0.86),
    ]:
        for c_key, _label, _sc, _tc, rgb, _, _, _ in COLORS:
            for s_key, _sname, _ssc, _stc, norm_solid, aod_solid in STYLE_STATES:
                im_clk = Image.new("RGBA", (184, 122), (0, 0, 0, 0))
                dc = ImageDraw.Draw(im_clk)

                f1 = "clock" if norm_solid else "clock_outline"
                f2 = "clock" if aod_solid else "clock_outline"
                g1 = Image.open(os.path.join(ASSETS_DIR, f1, c_key, f"{d_left}.png")).convert("RGBA")
                g2 = Image.open(os.path.join(ASSETS_DIR, f2, c_key, f"{d_right}.png")).convert("RGBA")

                g1s = g1.resize((round(g1.width * scale_f), round(g1.height * scale_f)), Image.Resampling.LANCZOS)
                g2s = g2.resize((round(g2.width * scale_f), round(g2.height * scale_f)), Image.Resampling.LANCZOS)
                gap_d = 7
                tot_w = g1s.width + gap_d + g2s.width
                x1 = (184 - tot_w) // 2
                x2 = x1 + g1s.width + gap_d
                im_clk.alpha_composite(g1s, (x1, 8))
                im_clk.alpha_composite(g2s, (x2, 8))

                if norm_solid == aod_solid:
                    if norm_solid:
                        dc.rounded_rectangle([28, 105, 156, 113], radius=4, fill=(*rgb, 255))
                    else:
                        dc.rounded_rectangle([28, 105, 156, 113], radius=4, outline=(*rgb, 255), width=2)
                else:
                    b_on = dc.textbbox((0, 0), "ON", font=font_tag)
                    b_aod = dc.textbbox((0, 0), "AOD", font=font_tag)
                    cx1 = x1 + g1s.width // 2
                    cx2 = x2 + g2s.width // 2
                    dc.text((cx1 - (b_on[2] - b_on[0]) // 2 - b_on[0], 101 - b_on[1]), "ON", font=font_tag, fill=(*rgb, 255))
                    dc.text((cx2 - (b_aod[2] - b_aod[0]) // 2 - b_aod[0], 101 - b_aod[1]), "AOD", font=font_tag, fill=(205, 205, 205, 255))

                im_clk.save(os.path.join(edir, f"{side_prefix}_{c_key}_{s_key}.png"))

    # 6. Neutral Data Field Previews (82x66): field_<key>.png
    for fkey, flabel, _fsc, _ftc, fsample in DATA_FIELDS:
        im_f = Image.new("RGBA", (82, 66), (0, 0, 0, 0))
        df = ImageDraw.Draw(im_f)
        df.rounded_rectangle([4, 4, 77, 61], radius=12, fill=(18, 18, 18, 225))
        lbl_sz = 14 if len(flabel) >= 5 else 16
        font_fld_lbl = ImageFont.truetype(FONT_SEGOE_BOLD, lbl_sz)
        lb = df.textbbox((0, 0), flabel, font=font_fld_lbl)
        df.text(((82 - (lb[2] - lb[0])) // 2, 10 - lb[1]), flabel, font=font_fld_lbl, fill=(205, 205, 205, 255))

        val_size = 25 if len(fsample) <= 3 else 20
        font_fld_val = ImageFont.truetype(FONT_SEGOE_BOLD, val_size)
        vb = df.textbbox((0, 0), fsample, font=font_fld_val)
        df.text(((82 - (vb[2] - vb[0])) // 2, 32 - vb[1]), fsample, font=font_fld_val, fill=(255, 255, 255, 255))
        im_f.save(os.path.join(edir, f"field_{fkey}.png"))


def write_glyph_metrics_js(metrics):
    ensure_dir(WATCHFACE_DIR)
    palette = [
        {
            "key": key,
            "name": label,
            "nameSc": name_sc,
            "nameTc": name_tc,
            "normalHex": hex_norm,
            "aodHex": hex_aod,
        }
        for key, label, name_sc, name_tc, _, _, hex_norm, hex_aod in COLORS
    ]
    style_states = [
        {
            "key": key,
            "name": name,
            "normalSolid": norm_solid,
            "aodSolid": aod_solid,
        }
        for key, name, _, _, norm_solid, aod_solid in STYLE_STATES
    ]
    data_fields = [
        {
            "key": key,
            "label": label,
            "labelSc": label_sc,
            "labelTc": label_tc,
            "sample": sample,
        }
        for key, label, label_sc, label_tc, sample in DATA_FIELDS
    ]
    js = (
        "// Auto-generated by scripts/generate_assets.py\n"
        f"export const GLYPH_METRICS = {json.dumps(metrics, indent=2)}\n"
        f"export const PALETTE = {json.dumps(palette, indent=2)}\n"
        f"export const STYLE_STATES = {json.dumps(style_states, indent=2)}\n"
        f"export const CLOCK_COMBOS = {json.dumps(CLOCK_COMBOS, indent=2)}\n"
        f"export const DATA_FIELDS = {json.dumps(data_fields, indent=2)}\n"
    )
    with open(os.path.join(WATCHFACE_DIR, "glyphs.js"), "w", encoding="utf-8") as f:
        f.write(js)


def render_composite_preview(
    left_key,
    right_key,
    sec_key,
    metrics,
    out_path,
    left_outline=False,
    right_outline=False,
    aod_mode=False,
    fields=None,
):
    if fields is None:
        fields = [("HRV", "66"), ("RHR", "44"), ("ENERGY", "55"), ("PAI", "84")]

    c_left = next(c for c in COLORS if c[0] == left_key)
    c_right = next(c for c in COLORS if c[0] == right_key)
    c_sec = next(c for c in COLORS if c[0] == sec_key)
    left_rgb, right_rgb, sec_rgb = c_left[4], c_right[4], c_sec[4]

    if aod_mode:
        canvas = Image.new("RGBA", (480, 480), (0, 0, 0, 255))
        d = ImageDraw.Draw(canvas)
        font_aod_dt = ImageFont.truetype(FONT_SEGOE_BOLD, 26)
        db = d.textbbox((0, 0), "SUN 08 NOV", font=font_aod_dt)
        d.text(((480 - (db[2] - db[0])) // 2, 282 - db[1]), "SUN 08 NOV", font=font_aod_dt, fill=(158, 158, 158, 255))

        mset = metrics["aod"]
        digits = [
            ("1", left_key, "clock_aod_outline" if left_outline else "clock_aod"),
            ("0", left_key, "clock_aod_outline" if left_outline else "clock_aod"),
            (":", "white", "clock_aod"),
            ("0", right_key, "clock_aod_outline" if right_outline else "clock_aod"),
            ("9", right_key, "clock_aod_outline" if right_outline else "clock_aod"),
        ]
        gap_d, gap_c = 6, 10
        total_w = mset["1"]["w"] + gap_d + mset["0"]["w"] + gap_c + mset[":"]["w"] + gap_c + mset["0"]["w"] + gap_d + mset["9"]["w"]
        cur_x = round((480 - total_w) / 2)
        for idx, (ch, ckey, folder) in enumerate(digits):
            fname = "colon.png" if ch == ":" else f"{ch}.png"
            gim = Image.open(os.path.join(ASSETS_DIR, folder, ckey, fname))
            canvas.alpha_composite(gim, (cur_x, 166))
            cur_x += gim.width + (gap_c if idx in (1, 2) else gap_d)
    else:
        canvas = Image.new("RGBA", (480, 480), (0, 0, 0, 255))
        bg_img = Image.open(os.path.join(ASSETS_DIR, f"bg_{sec_key}.png")).convert("RGBA")
        canvas.alpha_composite(bg_img, (0, 0))
        left_pill = Image.open(os.path.join(ASSETS_DIR, "pills", f"pill_{left_key}.png")).convert("RGBA")
        right_pill = Image.open(os.path.join(ASSETS_DIR, "pills", f"pill_{right_key}.png")).convert("RGBA")
        canvas.alpha_composite(left_pill, (68, 282))
        canvas.alpha_composite(right_pill, (244, 282))
        d = ImageDraw.Draw(canvas)

        d.arc([12, 12, 468, 468], start=132, end=228, fill=(42, 42, 42, 255), width=7)
        d.arc([12, 12, 468, 468], start=132, end=218, fill=(*sec_rgb, 255), width=7)
        d.arc([12, 12, 468, 468], start=-48, end=48, fill=(42, 42, 42, 255), width=7)
        d.arc([12, 12, 468, 468], start=-38, end=48, fill=(*sec_rgb, 255), width=7)

        bat_icon = Image.open(os.path.join(ASSETS_DIR, "icons", "battery", "white", "2.png"))
        canvas.alpha_composite(bat_icon, (182, 48))
        font_bat = ImageFont.truetype(FONT_SEGOE_BOLD, 28)
        d.text((234, 42), "64%", font=font_bat, fill=(255, 255, 255, 255))

        w_icon = Image.open(os.path.join(ASSETS_DIR, "icons", "weather", "3.png"))
        canvas.alpha_composite(w_icon, (92, 100))
        font_sub = ImageFont.truetype(FONT_SEGOE_BOLD, 26)
        font_cond = ImageFont.truetype(FONT_SEGOE_BOLD, 14)
        d.text((130, 98), "18°", font=font_sub, fill=(255, 255, 255, 255))
        cb_w = d.textbbox((0, 0), "CLEAR", font=font_cond)
        d.text((132 - (cb_w[2] - cb_w[0]) // 2, 131), "CLEAR", font=font_cond, fill=(205, 195, 225, 255))

        d.line([200, 102, 200, 144], fill=(110, 110, 110, 255), width=2)
        d.text((214, 107), "SUN", font=font_sub, fill=(*sec_rgb, 255))
        d.text((278, 107), "08", font=font_sub, fill=(255, 255, 255, 255))
        d.text((318, 107), "NOV", font=font_sub, fill=(*sec_rgb, 255))

        mset = metrics["normal"]
        digits = [
            ("1", left_key, "clock_outline" if left_outline else "clock"),
            ("0", left_key, "clock_outline" if left_outline else "clock"),
            (":", "white", "clock"),
            ("0", right_key, "clock_outline" if right_outline else "clock"),
            ("9", right_key, "clock_outline" if right_outline else "clock"),
        ]
        gap_d, gap_c = 6, 10
        total_w = mset["1"]["w"] + gap_d + mset["0"]["w"] + gap_c + mset[":"]["w"] + gap_c + mset["0"]["w"] + gap_d + mset["9"]["w"]
        cur_x = round((480 - total_w) / 2)
        for idx, (ch, ckey, folder) in enumerate(digits):
            fname = "colon.png" if ch == ":" else f"{ch}.png"
            gim = Image.open(os.path.join(ASSETS_DIR, folder, ckey, fname))
            canvas.alpha_composite(gim, (cur_x, 166))
            cur_x += gim.width + (gap_c if idx in (1, 2) else gap_d)

        font_val = ImageFont.truetype(FONT_SEGOE_BOLD, 30)
        centers = [111, 193, 287, 369]
        for idx, (cx_col, (lbl, val)) in enumerate(zip(centers, fields)):
            l_rgb = left_rgb if idx < 2 else right_rgb
            font_lbl = ImageFont.truetype(FONT_SEGOE_BOLD, 16 if len(lbl) >= 5 else 18)
            lb = d.textbbox((0, 0), lbl, font=font_lbl)
            d.text((cx_col - (lb[2] - lb[0]) // 2, 288), lbl, font=font_lbl, fill=(*l_rgb, 255))
            vb = d.textbbox((0, 0), val, font=font_val)
            d.text((cx_col - (vb[2] - vb[0]) // 2, 307), val, font=font_val, fill=(255, 255, 255, 255))

        heart = Image.open(os.path.join(ASSETS_DIR, "icons", "heart.png"))
        canvas.alpha_composite(heart, (198, 358))
        d.text((236, 353), "47", font=font_val, fill=(255, 255, 255, 255))

        spark_pts = [
            (175, 408), (185, 403), (195, 407), (205, 399), (215, 406),
            (225, 403), (235, 409), (245, 407), (255, 401), (265, 408),
            (275, 404), (285, 400), (295, 405), (305, 406),
        ]
        d.line(spark_pts, fill=(*HEART_RGB, 255), width=3)
        lx, ly = spark_pts[-1]
        d.ellipse([lx - 3, ly - 3, lx + 3, ly + 3], fill=(*HEART_RGB, 255))

    out = apply_circle_mask(canvas)
    ensure_dir(os.path.dirname(out_path))
    out.save(out_path)
    return out


def render_edit_mode_preview(out_path):
    edir = os.path.join(ASSETS_DIR, "editor")
    canvas = Image.open(os.path.join(edir, "mask.png")).convert("RGBA")

    zones = [
        (118, 36, 244, 112, "sec_lavender.png", False),
        (42, 162, 184, 122, "left_white_on_solid_off_outline.png", True),
        (254, 162, 184, 122, "right_lavender_solid.png", False),
        (70, 282, 82, 66, "field_hrv.png", False),
        (154, 282, 82, 66, "field_rhr.png", False),
        (244, 282, 82, 66, "field_bio.png", False),
        (328, 282, 82, 66, "field_pai.png", False),
    ]
    for zx, zy, zw, zh, prev_name, selected in zones:
        prev_im = Image.open(os.path.join(edir, prev_name)).convert("RGBA")
        frame_name = f"select_{zw}x{zh}.png" if selected else f"unselect_{zw}x{zh}.png"
        frame_im = Image.open(os.path.join(edir, frame_name)).convert("RGBA")
        canvas.alpha_composite(prev_im, (zx, zy))
        canvas.alpha_composite(frame_im, (zx, zy))

    tips_im = Image.open(os.path.join(edir, "tips.png")).convert("RGBA")
    canvas.alpha_composite(tips_im, (52, 128))
    dt = ImageDraw.Draw(canvas)
    font_tip = ImageFont.truetype(FONT_SEGOE_BOLD, 14)
    tb = dt.textbbox((0, 0), "White: Sol/Out", font=font_tip)
    dt.text((52 + (164 - (tb[2] - tb[0])) // 2 - tb[0], 128 + (28 - (tb[3] - tb[1])) // 2 - tb[1]), "White: Sol/Out", font=font_tip, fill=(0, 0, 0, 255))

    out = apply_circle_mask(canvas)
    ensure_dir(os.path.dirname(out_path))
    out.save(out_path)
    return out


def main():
    ensure_dir(ASSETS_DIR)
    metrics = generate_clock_sets()
    generate_data_digits()
    generate_icons()
    generate_backgrounds()
    generate_editor_assets()
    write_glyph_metrics_js(metrics)

    prev = render_composite_preview(
        "white",
        "lavender",
        "lavender",
        metrics,
        os.path.join(ARTIFACT_DIR, "preview_dual_lavender.png"),
        left_outline=False,
        right_outline=False,
        aod_mode=False,
    )
    render_composite_preview(
        "white",
        "lavender",
        "lavender",
        metrics,
        os.path.join(ARTIFACT_DIR, "preview_dual_lavender_aod.png"),
        left_outline=True,
        right_outline=True,
        aod_mode=True,
    )
    render_edit_mode_preview(os.path.join(ARTIFACT_DIR, "preview_dual_lavender_edit.png"))

    ensure_dir(DOCS_DIR)
    prev.save(os.path.join(DOCS_DIR, "lavender_preview.png"))
    prev.resize((324, 324), Image.Resampling.LANCZOS).save(os.path.join(ASSETS_DIR, "icon.png"))
    print("TR3X Lavender v2.0.0 Option B assets generated successfully!")


if __name__ == "__main__":
    main()
