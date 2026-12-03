import json
import math
import os
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(BASE_DIR, "assets", "rocky")
WATCHFACE_DIR = os.path.join(BASE_DIR, "watchface")
ARTIFACT_DIR = os.environ.get("PREVIEW_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "preview"))
os.makedirs(ARTIFACT_DIR, exist_ok=True)

COLORS = [
    ("cyan",   "Cyan",   "青色", "青色", (41, 217, 255),  (28, 152, 180),  0x29D9FF, 0x1C98B4),
    ("white",  "White",  "白色", "白色", (255, 255, 255), (175, 175, 175), 0xFFFFFF, 0xAFAFAF),
    ("mint",   "Mint",   "薄荷", "薄荷", (46, 255, 166),  (32, 180, 118),  0x2EFFA6, 0x20B476),
    ("blue",   "Blue",   "蓝色", "藍色", (24, 144, 255),  (20, 105, 190),  0x1890FF, 0x1469BE),
    ("orange", "Orange", "橙色", "橙色", (255, 126, 24),  (185, 90, 18),   0xFF7E18, 0xB95A12),
    ("amber",  "Amber",  "琥珀", "琥珀", (245, 162, 24),  (175, 115, 18),  0xF5A218, 0xAF7312),
    ("red",    "Red",    "红色", "紅色", (255, 77, 90),   (185, 55, 65),   0xFF4D5A, 0xB93741),
    ("violet", "Violet", "紫罗兰", "紫羅蘭", (198, 164, 255), (140, 115, 182), 0xC6A4FF, 0x8C73B6),
]

HEART_RGB = (255, 67, 90)
HEART_HEX = 0xFF435A

FONT_BAHN = r"C:\Windows\Fonts\bahnschrift.ttf"
FONT_ARIAL_BLACK = r"C:\Windows\Fonts\ariblk.ttf"
FONT_ARIAL_BOLD = r"C:\Windows\Fonts\arialbd.ttf"
FONT_SEGOE_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def apply_circle_mask(im):
    mask_c = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask_c).ellipse([0, 0, im.width - 1, im.height - 1], fill=255)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im, (0, 0), mask_c)
    return out


def render_minimal_glyph(ch, color_rgba, target_h=98):
    """Render ultra-rounded bold geometric sans digits sized for round-screen safe margins."""
    scale = 4
    H = target_h * scale
    if ch == ":":
        W = 20 * scale
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        dot_d = 18 * scale
        x0 = (W - dot_d) // 2
        d.ellipse([x0, int(H * 0.21), x0 + dot_d, int(H * 0.21) + dot_d], fill=color_rgba)
        d.ellipse([x0, int(H * 0.61), x0 + dot_d, int(H * 0.61) + dot_d], fill=color_rgba)
        return im.resize((20, target_h), Image.Resampling.LANCZOS)

    canvas_w, canvas_h = 1000, 1000
    font_path = FONT_ARIAL_BLACK if os.path.exists(FONT_ARIAL_BLACK) else FONT_ARIAL_BOLD
    font = ImageFont.truetype(font_path, int(target_h * scale * 1.22))
    im = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((150, 100), ch, font=font, fill=color_rgba, stroke_width=int(2.0 * scale), stroke_fill=color_rgba)

    ref = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    ImageDraw.Draw(ref).text((150, 100), "0", font=font, fill=color_rgba, stroke_width=int(2.0 * scale), stroke_fill=color_rgba)
    rb = ref.getbbox()
    bb = im.getbbox()
    pad_y = 6
    top = max(0, min(rb[1], bb[1]) - pad_y)
    bottom = min(canvas_h, max(rb[3], bb[3]) + pad_y)
    cropped = im.crop((bb[0], top, bb[2], bottom))
    raw_ratio = cropped.width / max(1, rb[2] - rb[0])
    target_w = 48 if ch == "1" else max(64, round(74 * raw_ratio))
    return cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)


def render_minimal_glyph_outline(im_solid, color_rgba, stroke_px=3.5):
    """Convert a solid glyph to a crisp >=2px outlined AOD glyph to stay well under 10% OPR."""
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


def generate_clock_sets():
    metrics = {"normal": {}, "aod": {}}
    glyphs = [(str(d), str(d)) for d in range(10)] + [(":", "colon")]

    for key, _, _, _, rgb, aod_rgb, _, _ in COLORS:
        rgba = (*rgb, 255)
        aod_rgba = (*aod_rgb, 255)

        dir_norm = os.path.join(ASSETS_DIR, "clock", key)
        dir_aod = os.path.join(ASSETS_DIR, "clock_aod", key)
        ensure_dir(dir_norm)
        ensure_dir(dir_aod)

        for ch, name in glyphs:
            im_n = render_minimal_glyph(ch, rgba, 98)
            im_n.save(os.path.join(dir_norm, f"{name}.png"))
            if key == "white":
                metrics["normal"][ch] = {"w": im_n.width, "h": im_n.height}

            im_aod_solid = render_minimal_glyph(ch, aod_rgba, 98)
            im_aod = im_aod_solid if ch == ":" else render_minimal_glyph_outline(im_aod_solid, aod_rgba, stroke_px=3.5)
            im_aod.save(os.path.join(dir_aod, f"{name}.png"))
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
        render_fixed_data_glyph(str(d), (255, 255, 255), 33).save(os.path.join(white_dir, f"{d}.png"))
    render_fixed_data_glyph("-", (255, 255, 255), 33).save(os.path.join(white_dir, "minus.png"))
    render_fixed_data_glyph("°", (255, 255, 255), 33).save(os.path.join(white_dir, "degree.png"))
    render_fixed_data_glyph("%", (255, 255, 255), 33).save(os.path.join(white_dir, "percent.png"))
    render_fixed_data_glyph("--", (140, 140, 140), 30).save(os.path.join(white_dir, "invalid.png"))

    top_dir = os.path.join(ASSETS_DIR, "data", "top")
    ensure_dir(top_dir)
    for d in range(10):
        render_fixed_data_glyph(str(d), (255, 255, 255), 29).save(os.path.join(top_dir, f"{d}.png"))
    render_fixed_data_glyph("-", (255, 255, 255), 29).save(os.path.join(top_dir, "minus.png"))
    render_fixed_data_glyph("°", (255, 255, 255), 29).save(os.path.join(top_dir, "degree.png"))
    render_fixed_data_glyph("%", (255, 255, 255), 29).save(os.path.join(top_dir, "percent.png"))
    render_fixed_data_glyph("--", (140, 140, 140), 27).save(os.path.join(top_dir, "invalid.png"))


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
    nd.ellipse([ncx - 7 * ns, ncy - 7 * ns, ncx + 7 * ns, ncy + 7 * ns], fill=(225, 232, 248, 255))
    nd.ellipse([ncx - 2 * ns, ncy - 9 * ns, ncx + 10 * ns, ncy + 3 * ns], fill=(0, 0, 0, 0))
    nim.resize((18, 18), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "night.png"))

    wdir = os.path.join(icons_dir, "weather")
    ensure_dir(wdir)

    def draw_cloud(d, cx, cy, s, color=(240, 240, 240, 255)):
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


def generate_background():
    """Generate transparent RGBA background with top battery capsule and 2x2 crosshair divider lines."""
    s = 4
    im = Image.new("RGBA", (480 * s, 480 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Top battery capsule outline (x=164..316, y=38..80, radius=21)
    d.rounded_rectangle(
        [164 * s, 38 * s, 316 * s, 80 * s],
        radius=21 * s,
        fill=(0, 0, 0, 0),
        outline=(255, 255, 255, 255),
        width=int(2.2 * s),
    )

    # 2x2 open crosshair divider lines (pure neutral gray R==G==B, shifted up for bottom safe margin)
    d.line([(76 * s, 316 * s), (404 * s, 316 * s)], fill=(92, 92, 92, 255), width=int(1.6 * s))
    d.line([(240 * s, 280 * s), (240 * s, 352 * s)], fill=(92, 92, 92, 255), width=int(1.6 * s))

    out = apply_circle_mask(im.resize((480, 480), Image.Resampling.LANCZOS))
    out.save(os.path.join(ASSETS_DIR, "bg.png"))


def generate_editor_assets():
    edir = os.path.join(ASSETS_DIR, "editor")
    ensure_dir(edir)

    mask = apply_circle_mask(Image.new("RGBA", (480, 480), (0, 0, 0, 185)))
    mask.save(os.path.join(edir, "mask.png"))

    box_w, box_h = 156, 136
    for fname, border_col, bw in [("select.png", (255, 255, 255, 255), 3), ("unselect.png", (110, 110, 110, 200), 2)]:
        im = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([2, 2, box_w - 3, box_h - 3], radius=16, outline=border_col, width=bw)
        im.save(os.path.join(edir, fname))

    # High-contrast light tooltip pill (hardcoded black text on Zepp OS)
    tips = Image.new("RGBA", (136, 28), (0, 0, 0, 0))
    dt = ImageDraw.Draw(tips)
    dt.rounded_rectangle([1, 1, 134, 26], radius=11, fill=(236, 236, 236, 248), outline=(175, 175, 175, 255), width=1)
    tips.save(os.path.join(edir, "tips.png"))

    font_zone = ImageFont.truetype(FONT_SEGOE_BOLD, 14)
    font_lbl = ImageFont.truetype(FONT_SEGOE_BOLD, 16)
    font_mini = ImageFont.truetype(FONT_SEGOE_BOLD, 12)
    font_clock_mini = ImageFont.truetype(FONT_ARIAL_BLACK, 32)

    for key, label, _, _, rgb, _, _, _ in COLORS:
        # 1. Primary card: "DATA / GRID" + miniature 2x2 crosshair grid + color name
        im_p = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        dp = ImageDraw.Draw(im_p)
        dp.rounded_rectangle([6, 6, box_w - 7, box_h - 7], radius=14, fill=(18, 18, 18, 245))
        dp.rounded_rectangle([14, 11, box_w - 15, 33], radius=7, fill=(38, 38, 38, 255))
        zb = dp.textbbox((0, 0), "DATA / GRID", font=font_zone)
        dp.text(((box_w - (zb[2] - zb[0])) // 2, 13 - zb[1]), "DATA / GRID", font=font_zone, fill=(255, 255, 255, 255))

        dp.line([(24, 67), (box_w - 24, 67)], fill=(96, 96, 96, 255), width=2)
        dp.line([(box_w // 2, 44), (box_w // 2, 90)], fill=(96, 96, 96, 255), width=2)
        dp.text((34, 47), "HRV", font=font_mini, fill=(*rgb, 255))
        dp.text((90, 47), "RHR", font=font_mini, fill=(*rgb, 255))
        dp.text((24, 72), "ENERGY", font=font_mini, fill=(*rgb, 255))
        dp.text((92, 72), "PAI", font=font_mini, fill=(*rgb, 255))

        cb = dp.textbbox((0, 0), label.upper(), font=font_lbl)
        dp.text(((box_w - (cb[2] - cb[0])) // 2, 103 - cb[1]), label.upper(), font=font_lbl, fill=(*rgb, 255))
        im_p.save(os.path.join(edir, f"primary_{key}.png"))

        # 2. Secondary card: "MINUTES COLOR" + miniature "10:09" + color name
        im_s = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        ds = ImageDraw.Draw(im_s)
        ds.rounded_rectangle([6, 6, box_w - 7, box_h - 7], radius=14, fill=(18, 18, 18, 245))
        ds.rounded_rectangle([14, 11, box_w - 15, 33], radius=7, fill=(38, 38, 38, 255))
        zb2 = ds.textbbox((0, 0), "MINUTES COLOR", font=font_zone)
        ds.text(((box_w - (zb2[2] - zb2[0])) // 2, 13 - zb2[1]), "MINUTES COLOR", font=font_zone, fill=(255, 255, 255, 255))

        b10 = ds.textbbox((0, 0), "10:", font=font_clock_mini)
        b09 = ds.textbbox((0, 0), "09", font=font_clock_mini)
        w10 = b10[2] - b10[0]
        w09 = b09[2] - b09[0]
        tot_w = w10 + 4 + w09
        sx = (box_w - tot_w) // 2
        ds.text((sx - b10[0], 50 - b10[1]), "10:", font=font_clock_mini, fill=(255, 255, 255, 255))
        ds.text((sx + w10 + 4 - b09[0], 50 - b09[1]), "09", font=font_clock_mini, fill=(*rgb, 255))

        ds.text(((box_w - (cb[2] - cb[0])) // 2, 103 - cb[1]), label.upper(), font=font_lbl, fill=(*rgb, 255))
        im_s.save(os.path.join(edir, f"secondary_{key}.png"))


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
    js = (
        "// Auto-generated by scripts/generate_assets.py\n"
        f"export const GLYPH_METRICS = {json.dumps(metrics, indent=2)}\n"
        f"export const PALETTE = {json.dumps(palette, indent=2)}\n"
    )
    with open(os.path.join(WATCHFACE_DIR, "glyphs.js"), "w", encoding="utf-8") as f:
        f.write(js)


def render_composite_preview(accent_key, digit_key, metrics, out_path):
    canvas = Image.new("RGBA", (480, 480), (0, 0, 0, 255))
    bg_img = Image.open(os.path.join(ASSETS_DIR, "bg.png")).convert("RGBA")
    canvas.alpha_composite(bg_img, (0, 0))
    d = ImageDraw.Draw(canvas)

    c_acc = next(c for c in COLORS if c[0] == accent_key)
    acc_rgb = c_acc[4]

    # Top battery inside capsule
    bat_icon = Image.open(os.path.join(ASSETS_DIR, "icons", "battery", "white", "2.png"))
    canvas.alpha_composite(bat_icon, (182, 48))
    font_bat = ImageFont.truetype(FONT_SEGOE_BOLD, 28)
    d.text((234, 42), "64%", font=font_bat, fill=(255, 255, 255, 255))

    # Weather (condition icon + temp + supplementary condition text) | Unified English Date
    w_icon = Image.open(os.path.join(ASSETS_DIR, "icons", "weather", "3.png"))
    canvas.alpha_composite(w_icon, (92, 100))
    font_sub = ImageFont.truetype(FONT_SEGOE_BOLD, 26)
    font_cond = ImageFont.truetype(FONT_SEGOE_BOLD, 14)
    d.text((130, 98), "18°", font=font_sub, fill=(255, 255, 255, 255))
    cb_w = d.textbbox((0, 0), "CLEAR", font=font_cond)
    d.text((132 - (cb_w[2] - cb_w[0]) // 2, 131), "CLEAR", font=font_cond, fill=(195, 195, 195, 255))

    d.line([200, 102, 200, 144], fill=(110, 110, 110, 255), width=2)
    d.text((216, 107), "SUN 08 NOV", font=font_sub, fill=(255, 255, 255, 255))

    # Centered Time 10:09 (compact 98px tall, safe round-screen margins)
    mset = metrics["normal"]
    digits = [("1", "white"), ("0", "white"), (":", "white"), ("0", digit_key), ("9", digit_key)]
    gap_d = 6
    gap_c = 10
    total_w = mset["1"]["w"] + gap_d + mset["0"]["w"] + gap_c + mset[":"]["w"] + gap_c + mset["0"]["w"] + gap_d + mset["9"]["w"]
    cur_x = round((480 - total_w) / 2)
    time_y = 166
    for idx, (ch, ckey) in enumerate(digits):
        fname = "colon.png" if ch == ":" else f"{ch}.png"
        gim = Image.open(os.path.join(ASSETS_DIR, "clock", ckey, fname))
        canvas.alpha_composite(gim, (cur_x, time_y))
        cur_x += gim.width + (gap_c if idx in (1, 2) else gap_d)

    # 2x2 Grid labels & values (ENERGY instead of BIO)
    font_lbl = ImageFont.truetype(FONT_SEGOE_BOLD, 18)
    font_val = ImageFont.truetype(FONT_SEGOE_BOLD, 30)
    quads = [
        ("HRV",    "66", 122, 286, 174, 278),
        ("RHR",    "44", 292, 286, 344, 278),
        ("ENERGY", "55", 122, 326, 174, 318),
        ("PAI",    "84", 292, 326, 344, 318),
    ]
    for lbl, val, lcx, ly, vx, vy in quads:
        lb = d.textbbox((0, 0), lbl, font=font_lbl)
        d.text((lcx - (lb[2] - lb[0]) // 2, ly), lbl, font=font_lbl, fill=(*acc_rgb, 255))
        d.text((vx, vy), val, font=font_val, fill=(255, 255, 255, 255))

    # Bottom HR + sparkline (safe round-screen margins: x=175..305, y=398..416)
    heart = Image.open(os.path.join(ASSETS_DIR, "icons", "heart.png"))
    canvas.alpha_composite(heart, (198, 362))
    d.text((236, 357), "47", font=font_val, fill=(255, 255, 255, 255))

    spark_pts = [
        (175, 410), (185, 405), (195, 409), (205, 401), (215, 408),
        (225, 405), (235, 411), (245, 409), (255, 403), (265, 410),
        (275, 406), (285, 402), (295, 407), (305, 408),
    ]
    d.line(spark_pts, fill=(*HEART_RGB, 255), width=3)
    lx, ly = spark_pts[-1]
    d.ellipse([lx - 3, ly - 3, lx + 3, ly + 3], fill=(*HEART_RGB, 255))

    out = apply_circle_mask(canvas)
    ensure_dir(os.path.dirname(out_path))
    out.save(out_path)
    return out


def main():
    ensure_dir(ASSETS_DIR)
    metrics = generate_clock_sets()
    generate_data_digits()
    generate_icons()
    generate_background()
    generate_editor_assets()
    write_glyph_metrics_js(metrics)

    prev = render_composite_preview("cyan", "white", metrics, os.path.join(ARTIFACT_DIR, "preview_minimal_grid.png"))
    prev.resize((324, 324), Image.Resampling.LANCZOS).save(os.path.join(ASSETS_DIR, "icon.png"))
    print("Minimal Grid assets generated successfully!")


if __name__ == "__main__":
    main()
