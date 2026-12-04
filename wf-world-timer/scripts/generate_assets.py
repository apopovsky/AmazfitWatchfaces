import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter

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

BAR_FIELDS = [
    ("steps", "STEPS", "步数", "步數"),
    ("cal",   "KCAL",  "热量", "熱量"),
    ("pai",   "PAI",   "PAI", "PAI"),
    ("dist",  "DIST",  "距离", "距離"),
    ("spo2",  "SPO2",  "血氧", "血氧"),
    ("batt",  "BATT",  "电量", "電量"),
]

RING_FIELDS = [
    ("batt",  "BATT",   "BATT", "电量", "電量", "82%"),
    ("bio",   "ENERGY", "ENG",  "能量", "能量", "60"),
    ("steps", "STEPS",  "STP",  "步数", "步數", "8.4k"),
    ("cal",   "KCAL",   "CAL",  "热量", "熱量", "420"),
    ("pai",   "PAI",    "PAI",  "PAI", "PAI", "215"),
    ("dist",  "DIST",   "KM",   "距离", "距離", "5.2"),
    ("spo2",  "SPO2",   "O2",   "血氧", "血氧", "98%"),
    ("hr",    "HR",     "BPM",  "心率", "心率", "64"),
]

PILL_FIELDS = [
    ("hr",    "HR",     "BPM", "心率", "心率", "64"),
    ("steps", "STEPS",  "STP", "步数", "步數", "8420"),
    ("cal",   "KCAL",   "CAL", "热量", "熱量", "420"),
    ("dist",  "DIST",   "KM",  "距离", "距離", "5.2"),
    ("pai",   "PAI",    "PAI", "PAI", "PAI", "215"),
    ("bio",   "ENERGY", "ENG", "能量", "能量", "60"),
    ("hrv",   "HRV",    "MS",  "HRV", "HRV", "38"),
    ("rhr",   "RHR",    "BPM", "静息心率", "靜息心率", "52"),
    ("spo2",  "SPO2",   "%",   "血氧", "血氧", "98"),
    ("alti",  "ALT",    "M",   "海拔", "海拔", "120"),
    ("batt",  "BATT",   "%",   "电量", "電量", "82"),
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


# Global 3D light direction (top-left, slightly forward) + secondary bounce rim light (bottom-right)
_L_RAW = np.array([-0.55, -0.72, 0.42], dtype=np.float32)
LIGHT_DIR = _L_RAW / np.linalg.norm(_L_RAW)
_H_RAW = LIGHT_DIR + np.array([0.0, 0.0, 1.0], dtype=np.float32)
HALF_DIR = _H_RAW / np.linalg.norm(_H_RAW)

_B_RAW = np.array([0.52, 0.68, 0.52], dtype=np.float32)
BACK_DIR = _B_RAW / np.linalg.norm(_B_RAW)
_BH_RAW = BACK_DIR + np.array([0.0, 0.0, 1.0], dtype=np.float32)
BACK_HALF = _BH_RAW / np.linalg.norm(_BH_RAW)


def _smoothstep(edge0, edge1, x):
    u = np.clip((x - edge0) / max(1e-6, (edge1 - edge0)), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def add_lcd_ink_shadow(im_4x, dx_px=1.35, dy_px=1.85, shadow_alpha=0.22, blur_px=0.65, s=4):
    """Add authentic vintage Casio LCD backing drop-shadow behind dark liquid crystal segments."""
    arr = np.array(im_4x, dtype=np.float32)
    alpha = arr[:, :, 3] / 255.0
    if alpha.max() < 0.01:
        return im_4x
    H, W = alpha.shape
    sx = int(round(dx_px * s))
    sy = int(round(dy_px * s))
    shifted = np.zeros_like(alpha)
    y_src0 = max(0, -sy)
    y_src1 = min(H, H - sy)
    x_src0 = max(0, -sx)
    x_src1 = min(W, W - sx)
    y_dst0 = max(0, sy)
    y_dst1 = min(H, H + sy)
    x_dst0 = max(0, sx)
    x_dst1 = min(W, W + sx)
    if y_src1 > y_src0 and x_src1 > x_src0:
        shifted[y_dst0:y_dst1, x_dst0:x_dst1] = alpha[y_src0:y_src1, x_src0:x_src1]
    if blur_px > 0:
        shifted = gaussian_filter(shifted, sigma=blur_px * s)
    sh_a = np.clip(shifted * shadow_alpha, 0.0, 1.0)
    # Composite foreground (arr) over shadow (dark olive-black)
    sh_r, sh_g, sh_b = 18.0, 24.0, 14.0
    fg_a = alpha
    out_a = fg_a + sh_a * (1.0 - fg_a)
    safe_a = np.maximum(out_a, 1e-6)
    out_r = (arr[:, :, 0] * fg_a + sh_r * sh_a * (1.0 - fg_a)) / safe_a
    out_g = (arr[:, :, 1] * fg_a + sh_g * sh_a * (1.0 - fg_a)) / safe_a
    out_b = (arr[:, :, 2] * fg_a + sh_b * sh_a * (1.0 - fg_a)) / safe_a
    out = np.zeros_like(arr, dtype=np.uint8)
    out[:, :, 0] = np.clip(out_r, 0, 255).astype(np.uint8)
    out[:, :, 1] = np.clip(out_g, 0, 255).astype(np.uint8)
    out[:, :, 2] = np.clip(out_b, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(out_a * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGBA")


def _pebble_normals(bump, k):
    gy, gx = np.gradient(bump)
    nx = -gx * k
    ny = -gy * k
    nz = np.ones_like(nx)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv_len
    ny *= inv_len
    nz *= inv_len
    ndotl = np.clip(nx * LIGHT_DIR[0] + ny * LIGHT_DIR[1] + nz * LIGHT_DIR[2], 0.0, 1.0)
    ndoth = np.clip(nx * HALF_DIR[0] + ny * HALF_DIR[1] + nz * HALF_DIR[2], 0.0, 1.0)
    return ndotl, ndoth


def make_resin_plate(S, s=4):
    """Generate 3-octave pebbled polymer textures for sunken dial floor (Tier 3) and raised shroud/rim (Tier 1 & 2)."""
    rng = np.random.default_rng(20261130)
    n1 = gaussian_filter(rng.standard_normal((S // 6, S // 6)).astype(np.float32), sigma=0.85)
    n2 = gaussian_filter(rng.standard_normal((S // 3, S // 3)).astype(np.float32), sigma=0.80)
    n3 = gaussian_filter(rng.standard_normal((S // 2, S // 2)).astype(np.float32), sigma=0.75)

    t1 = np.array(Image.fromarray(n1, mode="F").resize((S, S), Image.Resampling.BILINEAR), dtype=np.float32)
    t2 = np.array(Image.fromarray(n2, mode="F").resize((S, S), Image.Resampling.BILINEAR), dtype=np.float32)
    t3 = np.array(Image.fromarray(n3, mode="F").resize((S, S), Image.Resampling.BILINEAR), dtype=np.float32)
    bump = 0.45 * t1 + 0.35 * t2 + 0.20 * t3

    ndotl_d, ndoth_d = _pebble_normals(bump, k=2.5)
    ndotl_s, ndoth_s = _pebble_normals(bump, k=3.2)

    yy, xx = np.mgrid[:S, :S].astype(np.float32)
    dx = (xx - 240.0 * s) / (240.0 * s)
    dy = (yy - 240.0 * s) / (240.0 * s)
    macro_light = np.clip(0.5 - 0.32 * dx - 0.36 * dy, 0.0, 1.0)

    # Tier 3: Dark rich sunken dial floor (RGB565-safe neutral grays lum=4..21)
    dial_lum = np.clip(
        4.5 + 6.5 * macro_light + 7.5 * ndotl_d + (ndoth_d ** 18) * 6.0 + bump * 1.8,
        4.0,
        21.0,
    )
    # Tier 1 & 2: Tactile elevated pebbled polymer (lum=15..52)
    shroud_lum = np.clip(
        15.0 + 13.0 * macro_light + 15.0 * ndotl_s + (ndoth_s ** 16) * 14.0 + bump * 2.8,
        15.0,
        52.0,
    )

    dial_u8 = dial_lum.astype(np.uint8)
    arr = np.zeros((S, S, 4), dtype=np.uint8)
    arr[:, :, 0] = dial_u8
    arr[:, :, 1] = dial_u8
    arr[:, :, 2] = dial_u8
    arr[:, :, 3] = 255
    return arr, shroud_lum


def draw_molded_plastic_bezel(canvas_arr, shroud_lum, s=4):
    """
    Render the 3-tier tactical case architecture (RGB565-safe R==G==B):
      - Tier 1: Continuous 360° pebbled outer case rim (r=227.4..239.6) + pure-black separation trench (r=224.6..227.4)
      - Tier 2: Inner sculpted tactical shroud with top/bottom bridges, lateral flanks, and 4 circular screw ears
      - Tier 3: Sunken pebbled dial floor receiving inward contact creases & cast shadows
    """
    S = canvas_arr.shape[0]
    yy, xx = np.mgrid[:S, :S].astype(np.float32)
    dx = (xx - 240.0 * s) / float(s)
    dy = (yy - 240.0 * s) / float(s)
    x_1x = xx / float(s)
    y_1x = yy / float(s)
    r = np.sqrt(dx * dx + dy * dy)

    # --- Tier 2 Boolean Shroud Construction (r <= 224.6) ---
    # 1. Perimeter shroud wall + lateral flank bolsters (x<=37.5, x>=442.5 for y in 180..296)
    flank_left = (x_1x <= 37.5) & (y_1x >= 180.0) & (y_1x <= 296.0)
    flank_right = (x_1x >= 442.5) & (y_1x >= 180.0) & (y_1x <= 296.0)
    shroud_raw = (r >= 209.5) | flank_left | flank_right

    # Subtract circular cradle around Battery Ring (340, 112)
    dist_batt = np.sqrt((x_1x - 340.0) ** 2 + (y_1x - 112.0) ** 2)
    shroud_raw = shroud_raw & (dist_batt > 60.2)

    # 2. Top 12 o'clock Sculpted Bridge (encloses curved WORLD TIMER, ////, and top blue arcs)
    top_bridge_im = Image.new("L", (S, S), 0)
    ImageDraw.Draw(top_bridge_im).polygon([
        (138 * s, 12 * s), (342 * s, 12 * s),
        (318 * s, 59 * s), (282 * s, 63.5 * s),
        (198 * s, 63.5 * s), (162 * s, 59 * s),
    ], fill=255)
    top_bridge = (np.array(top_bridge_im) > 127) & (dist_batt > 60.5)
    shroud_raw = shroud_raw | top_bridge

    # 3. Bottom 6 o'clock Sculpted Bridge (encloses bottom blue arcs and ////, clears HR Pill)
    bot_bridge_im = Image.new("L", (S, S), 0)
    ImageDraw.Draw(bot_bridge_im).polygon([
        (148 * s, 440.5 * s), (332 * s, 440.5 * s),
        (344 * s, 468 * s), (136 * s, 468 * s),
    ], fill=255)
    bot_bridge = np.array(bot_bridge_im) > 127
    shroud_raw = shroud_raw | bot_bridge

    # 4. 4 Molded Circular Screw Ears ("Orejas") with outward radial tangents to r=224.6
    ear_im = Image.new("L", (S, S), 0)
    ed = ImageDraw.Draw(ear_im)
    r_ear = 16.0
    for ecx, ecy in [(59.0, 120.0), (421.0, 120.0), (106.0, 405.0), (374.0, 405.0)]:
        ed.ellipse([
            (ecx - r_ear) * s, (ecy - r_ear) * s,
            (ecx + r_ear) * s, (ecy + r_ear) * s,
        ], fill=255)
        vx = ecx - 240.0
        vy = ecy - 240.0
        vlen = math.hypot(vx, vy)
        ux_e, uy_e = vx / vlen, vy / vlen
        px_e, py_e = -uy_e * r_ear, ux_e * r_ear
        ox, oy = ecx + ux_e * 48.0, ecy + uy_e * 48.0
        ed.polygon([
            ((ecx + px_e) * s, (ecy + py_e) * s),
            ((ecx - px_e) * s, (ecy - py_e) * s),
            ((ox - px_e * 1.15) * s, (oy - py_e * 1.15) * s),
            ((ox + px_e * 1.15) * s, (oy + py_e * 1.15) * s),
        ], fill=255)
    shroud_raw = shroud_raw | (np.array(ear_im) > 127)

    # Clip shroud to interior of 360° separation trench (r <= 224.6)
    cavity_raw = (r <= 224.6) & (~shroud_raw)

    # Smooth morphological SDF filleting (fillet_px=7.0) for crisp injection-molded transitions
    r_f = 7.0 * s
    sdf0 = distance_transform_edt(~cavity_raw) - distance_transform_edt(cavity_raw)
    eroded = sdf0 <= -r_f
    sdf_c = distance_transform_edt(~eroded) - distance_transform_edt(eroded)
    cav_r = sdf_c <= r_f
    sdf1 = distance_transform_edt(~cav_r) - distance_transform_edt(cav_r)
    dilated = sdf1 <= r_f
    sdf_f = distance_transform_edt(~dilated) - distance_transform_edt(dilated)
    cavity_final = (sdf_f <= -r_f) & (r <= 224.6)

    # Signed distance in 1x logical pixels: negative inside sunken dial, positive on Tier 2 shroud
    sdf = (distance_transform_edt(~cavity_final) - distance_transform_edt(cavity_final)) / float(s)

    gy, gx = np.gradient(sdf)
    glen = np.sqrt(gx * gx + gy * gy) + 1e-6
    nx = gx / glen
    ny = gy / glen
    ndotl_2d = nx * LIGHT_DIR[0] + ny * LIGHT_DIR[1]

    dial_base = canvas_arr[:, :, 0].astype(np.float32)

    # Tier 3 darkening: inward contact crease (sdf in -1.8..0) + directional cast shadow (sdf in -9.0..0)
    dist_in = np.clip(-sdf, 0.0, 12.0)
    dir_in_sh = np.clip(0.55 - 0.50 * ndotl_2d, 0.20, 1.0)
    cast_sh = (1.0 - _smoothstep(0.0, 9.0, dist_in)) * (sdf <= 0.2) * dir_in_sh * 0.62
    contact_crease = (1.0 - _smoothstep(0.0, 1.8, dist_in)) * (sdf <= 0.15) * 0.72
    dial_shaded = dial_base * np.clip(1.0 - np.maximum(cast_sh, contact_crease), 0.18, 1.0)

    # Tier 2 Shroud surface (sdf >= 0 inside r <= 224.6)
    aa = 0.35
    on_shroud = _smoothstep(-aa, aa, sdf)
    shroud_body = shroud_lum.copy()

    # 3D stepped inner bevel wall (sdf in 0..4.2px)
    u_ch = np.clip(sdf / 4.2, 0.0, 1.0)
    in_chamfer = _smoothstep(-aa, aa, sdf) * (1.0 - _smoothstep(4.2 - aa, 4.2 + aa, sdf))
    slope_strength = np.sin(u_ch * math.pi) * 0.80
    c_nx = -nx * slope_strength
    c_ny = -ny * slope_strength
    c_nz = np.sqrt(np.clip(1.0 - c_nx * c_nx - c_ny * c_ny, 0.12, 1.0))
    c_ndotl = np.clip(c_nx * LIGHT_DIR[0] + c_ny * LIGHT_DIR[1] + c_nz * LIGHT_DIR[2], 0.0, 1.0)
    c_ndoth = np.clip(c_nx * HALF_DIR[0] + c_ny * HALF_DIR[1] + c_nz * HALF_DIR[2], 0.0, 1.0)
    c_back = np.clip(c_nx * BACK_DIR[0] + c_ny * BACK_DIR[1] + c_nz * BACK_DIR[2], 0.0, 1.0)
    chamfer_boost = (-8.0 + 48.0 * c_ndotl + 46.0 * (c_ndoth ** 10) + 28.0 * (c_back ** 1.4)) * in_chamfer

    # Subtle outer shroud edge catch-light right before the 360° black trench (r in 223.0..224.6)
    inv_r = 1.0 / np.maximum(r, 1e-4)
    rx_u = dx * inv_r
    ry_u = dy * inv_r
    out_lit = rx_u * LIGHT_DIR[0] + ry_u * LIGHT_DIR[1]
    back_lit = rx_u * BACK_DIR[0] + ry_u * BACK_DIR[1]
    shroud_outer_lip = _smoothstep(222.8, 223.8, r) * (1.0 - _smoothstep(224.3, 224.8, r))
    shroud_lip_hi = (10.0 + 26.0 * np.clip(out_lit, 0.0, 1.0) + 14.0 * np.clip(back_lit, 0.0, 1.0)) * shroud_outer_lip

    tier2_lum = shroud_body + chamfer_boost + shroud_lip_hi

    # Combine Tier 3 & Tier 2 inside r <= 224.6
    inner_lum = dial_shaded * (1.0 - on_shroud) + tier2_lum * on_shroud

    # --- Tier 1: Outer Case Rim (r = 227.4 .. 239.6) + 360° Separation Trench (r = 224.6 .. 227.4) ---
    outer_rim_w = _smoothstep(227.4 - aa, 227.4 + aa, r) * (1.0 - _smoothstep(239.5, 240.0, r))
    trench_w = _smoothstep(224.4, 224.8, r) * (1.0 - _smoothstep(227.2, 227.6, r))

    # Outer rim textured body + inner chamfer lip (r=227.4..229.2) + outer highlight crest (r=235.5..238.6)
    inner_rim_lip = _smoothstep(227.4, 228.1, r) * (1.0 - _smoothstep(228.7, 229.5, r))
    inner_rim_hi = (14.0 + 20.0 * np.clip(-out_lit * 0.6 + 0.4, 0.0, 1.0)) * inner_rim_lip

    u_crest = np.clip((r - 237.05) / 1.55, -1.0, 1.0)
    crest_dome = np.sqrt(np.clip(1.0 - u_crest * u_crest, 0.0, 1.0)) * _smoothstep(235.2, 236.0, r) * (1.0 - _smoothstep(238.4, 239.6, r))
    crest_hi = crest_dome * (16.0 + 72.0 * (np.clip(out_lit, 0.0, 1.0) ** 1.15) + 28.0 * (np.clip(back_lit, 0.0, 1.0) ** 1.35))

    outer_edge_fade = 1.0 - _smoothstep(238.5, 239.9, r)
    tier1_lum = (shroud_lum * 1.04 + inner_rim_hi + crest_hi) * outer_edge_fade

    # Final strictly neutral R == G == B luminance composition
    out_lum = inner_lum * (1.0 - outer_rim_w) + tier1_lum * outer_rim_w
    out_lum = out_lum * (1.0 - trench_w) + 3.0 * trench_w

    out_u8 = np.clip(out_lum, 0, 255).astype(np.uint8)
    canvas_arr[:, :, 0] = out_u8
    canvas_arr[:, :, 1] = out_u8
    canvas_arr[:, :, 2] = out_u8
    canvas_arr[:, :, 3] = 255


def draw_3d_screw(canvas_arr, cx_1x, cy_1x, r_head_1x=10.0, angle_deg=0.0, s=4):
    """Render a high-contrast brushed stainless-steel 3D Phillips screw seated in a deep counterbore collar."""
    cx = cx_1x * s
    cy = cy_1x * s
    r_h = r_head_1x
    r_moat_out = r_h + 2.1   # 12.1 px
    r_collar_out = r_h + 4.2 # 14.2 px
    pad = int(math.ceil((r_collar_out + 1.5) * s))

    H, W, _ = canvas_arr.shape
    x0 = max(0, int(cx) - pad)
    x1 = min(W, int(cx) + pad + 1)
    y0 = max(0, int(cy) - pad)
    y1 = min(H, int(cy) + pad + 1)

    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx = (xx - cx) / float(s)
    dy = (yy - cy) / float(s)
    dist = np.sqrt(dx * dx + dy * dy)

    inv_d = 1.0 / np.maximum(dist, 1e-4)
    ux = dx * inv_d
    uy = dy * inv_d
    radial_lit = ux * LIGHT_DIR[0] + uy * LIGHT_DIR[1]
    back_lit = ux * BACK_DIR[0] + uy * BACK_DIR[1]
    theta = np.arctan2(dy, dx)

    sub = canvas_arr[y0:y1, x0:x1].astype(np.float32)
    resin_lum = sub[:, :, 0]

    # 1. Sculpted Counterbore Collar Lip (r = 12.1 .. 14.2 px) around socket
    collar_band = _smoothstep(r_moat_out - 0.35, r_moat_out + 0.35, dist) * (1.0 - _smoothstep(r_collar_out - 0.5, r_collar_out + 0.4, dist))
    u_col = np.clip((dist - (r_moat_out + r_collar_out) * 0.5) / ((r_collar_out - r_moat_out) * 0.5), -1.0, 1.0)
    col_profile = np.sqrt(np.clip(1.0 - u_col * u_col, 0.0, 1.0))
    collar_lum = resin_lum * 1.15 + col_profile * (
        34.0 + 78.0 * (np.clip(-radial_lit * 0.65 + 0.35, 0.0, 1.0) ** 1.1)
        + 42.0 * (np.clip(radial_lit * 0.7 + 0.3, 0.0, 1.0) ** 1.2)
    )

    # 2. Deep Pure-Black Counterbore Moat (r = 10.0 .. 12.1 px)
    moat_lum = 2.0 + 3.0 * np.clip(-radial_lit * 0.5 + 0.5, 0.0, 1.0)

    # 3. High-Contrast Brushed Steel Dome (r <= 10.0 px)
    rn = np.clip(dist / r_h, 0.0, 1.0)
    dome_slope = np.where(rn < 0.76, rn * 0.44, 0.334 + (rn - 0.76) * 2.25)
    dome_slope = np.clip(dome_slope, 0.0, 0.93)
    hnx = ux * dome_slope
    hny = uy * dome_slope
    hnz = np.sqrt(np.clip(1.0 - hnx * hnx - hny * hny, 0.08, 1.0))

    ndotl = np.clip(hnx * LIGHT_DIR[0] + hny * LIGHT_DIR[1] + hnz * LIGHT_DIR[2], 0.0, 1.0)
    ndoth = np.clip(hnx * HALF_DIR[0] + hny * HALF_DIR[1] + hnz * HALF_DIR[2], 0.0, 1.0)
    b_ndotl = np.clip(hnx * BACK_DIR[0] + hny * BACK_DIR[1] + hnz * BACK_DIR[2], 0.0, 1.0)
    b_ndoth = np.clip(hnx * BACK_HALF[0] + hny * BACK_HALF[1] + hnz * BACK_HALF[2], 0.0, 1.0)

    aniso = 0.5 + 0.5 * np.cos(2.0 * (theta + 0.78))
    lathe = np.sin(dist * 3.9) * 3.8

    head_lum = (
        46.0
        + 108.0 * ndotl
        + 138.0 * (ndoth ** 11)
        + 54.0 * b_ndotl
        + 68.0 * (b_ndoth ** 10)
        + 26.0 * aniso * (0.4 + 0.6 * np.maximum(ndotl, b_ndotl))
        + lathe
    )
    # Crisp dark bevel contact rim right at outer edge + crown chamfer specular ring (rn ~ 0.77)
    outer_bevel = _smoothstep(r_h - 1.3, r_h - 0.25, dist)
    head_lum = head_lum * (1.0 - 0.52 * outer_bevel) + outer_bevel * np.clip(radial_lit * 95.0 + back_lit * 55.0 + 18.0, 0.0, 130.0)
    crown_ring = np.exp(-(((rn - 0.77) / 0.075) ** 2))
    head_lum += crown_ring * np.clip(radial_lit * 52.0 + back_lit * 36.0 + 20.0, 0.0, 82.0)

    # 4. Deep Crisp Tilted Phillips '+' Recess
    rad = math.radians(angle_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    rx = dx * ca + dy * sa
    ry = -dx * sa + dy * ca

    slot_len = r_h * 0.67
    slot_w = r_h * 0.19
    cross_d = np.minimum(
        np.maximum(np.abs(rx) - slot_len, np.abs(ry) - slot_w),
        np.maximum(np.abs(ry) - slot_len, np.abs(rx) - slot_w),
    )
    diamond_d = (np.abs(rx) + np.abs(ry)) * 0.7071 - (r_h * 0.27)
    phillips_d = np.minimum(cross_d, diamond_d)
    slot_mask = 1.0 - _smoothstep(-0.32, 0.36, phillips_d)

    slot_floor = 3.0 + 6.0 * np.clip((dx + dy) / (r_h * 0.9) + 0.5, 0.0, 1.0)

    rx_sh = (dx - 0.70) * ca + (dy - 0.70) * sa
    ry_sh = -(dx - 0.70) * sa + (dy - 0.70) * ca
    cross_d_sh = np.minimum(
        np.maximum(np.abs(rx_sh) - slot_len, np.abs(ry_sh) - slot_w),
        np.maximum(np.abs(ry_sh) - slot_len, np.abs(rx_sh) - slot_w),
    )
    diamond_d_sh = (np.abs(rx_sh) + np.abs(ry_sh)) * 0.7071 - (r_h * 0.27)
    groove_edge = (1.0 - _smoothstep(-0.32, 0.42, np.minimum(cross_d_sh, diamond_d_sh))) * (1.0 - slot_mask)

    head_lum = head_lum * (1.0 - 0.97 * slot_mask) + slot_floor * slot_mask
    head_lum = np.maximum(head_lum, groove_edge * 210.0) + groove_edge * 65.0

    # Combine collar + moat + steel head (strictly neutral R == G == B for RGB565)
    head_alpha = 1.0 - _smoothstep(r_h - 0.35, r_h + 0.35, dist)
    sock_alpha = 1.0 - _smoothstep(r_moat_out - 0.35, r_moat_out + 0.35, dist)
    collar_alpha = _smoothstep(r_moat_out - 0.35, r_moat_out + 0.35, dist) * (1.0 - _smoothstep(r_collar_out - 0.5, r_collar_out + 0.4, dist))

    inner_lum = moat_lum * (1.0 - head_alpha) + head_lum * head_alpha
    out_lum = resin_lum * (1.0 - collar_alpha) + collar_lum * collar_alpha
    out_lum = out_lum * (1.0 - sock_alpha) + inner_lum * sock_alpha

    out_u8 = np.clip(out_lum, 0, 255).astype(np.uint8)
    canvas_arr[y0:y1, x0:x1, 0] = out_u8
    canvas_arr[y0:y1, x0:x1, 1] = out_u8
    canvas_arr[y0:y1, x0:x1, 2] = out_u8
    canvas_arr[y0:y1, x0:x1, 3] = 255


def draw_sdf_lcd_panel(canvas_arr, mask_bool, y_min_px, y_max_px, fillet_px=3.5, s=4, glass_sheen=False):
    """
    Render a 3D recessed/beveled LCD cavity onto canvas_arr (HxWx4 uint8) from a boolean shape mask.
    Computes SDF normals for a raised metallic/gunmetal outer rim, recessed inner bevel wall,
    realistic directional inner cast shadow onto the olive LCD backing, subtle polarizer micro-grain,
    and optional curved glass specular sheen.
    """
    if fillet_px > 0:
        r_s = fillet_px * s
        sdf0 = distance_transform_edt(~mask_bool) - distance_transform_edt(mask_bool)
        eroded = sdf0 <= -r_s
        sdf_convex = distance_transform_edt(~eroded) - distance_transform_edt(eroded)
        mask_rounded = sdf_convex <= r_s
        sdf1 = distance_transform_edt(~mask_rounded) - distance_transform_edt(mask_rounded)
        dilated = sdf1 <= r_s
        sdf_concave = distance_transform_edt(~dilated) - distance_transform_edt(dilated)
        mask_final = sdf_concave <= -r_s
    else:
        mask_final = mask_bool

    # Final signed distance in 1x logical pixels (negative inside LCD, positive outside)
    sdf = (distance_transform_edt(~mask_final) - distance_transform_edt(mask_final)) / float(s)

    H, W, _ = canvas_arr.shape
    # Work on tight bounding box around the panel for speed
    active = sdf <= 11.0
    ys_idx, xs_idx = np.where(active)
    if ys_idx.size == 0:
        return
    by0 = max(0, int(ys_idx.min()) - 2)
    by1 = min(H, int(ys_idx.max()) + 3)
    bx0 = max(0, int(xs_idx.min()) - 2)
    bx1 = min(W, int(xs_idx.max()) + 3)

    sdf_b = sdf[by0:by1, bx0:bx1]
    bh, bw = sdf_b.shape

    # Compute outward unit 2D normal from SDF gradient
    gy, gx = np.gradient(sdf_b)
    glen = np.sqrt(gx * gx + gy * gy) + 1e-6
    nx = gx / glen
    ny = gy / glen
    # Directional alignment with top-left light (-1 = facing away, +1 = facing light)
    ndotl_2d = nx * LIGHT_DIR[0] + ny * LIGHT_DIR[1]

    # 1. Outer resin seating trench (3.7..4.9), subtle outer lip catch-light (4.9..6.2), and drop shadow (4.6..10.5)
    sub = canvas_arr[by0:by1, bx0:bx1].astype(np.float32)
    seating_trench = _smoothstep(3.5, 3.85, sdf_b) * (1.0 - _smoothstep(4.75, 5.1, sdf_b))
    outer_lip_catch = _smoothstep(4.85, 5.2, sdf_b) * (1.0 - _smoothstep(6.0, 6.4, sdf_b))
    shadow_falloff = _smoothstep(4.5, 5.2, sdf_b) * (1.0 - _smoothstep(5.2, 10.5, sdf_b))
    dir_shadow = np.clip(0.55 - 0.55 * ndotl_2d, 0.15, 1.0)
    outer_shadow = np.clip(shadow_falloff * dir_shadow * 0.62, 0.0, 0.65)
    sub[:, :, :3] *= (1.0 - np.maximum(outer_shadow, seating_trench * 0.78))[:, :, None]
    lip_boost = (8.0 + 18.0 * np.clip(-ndotl_2d * 0.6 + 0.4, 0.0, 1.0)) * outer_lip_catch
    sub[:, :, :3] += lip_boost[:, :, None]

    # 2. Olive LCD surface (sdf <= -0.9) with subtle gradient, polarizer micro-grain & inner cast shadow
    ys = np.arange(by0, by1, dtype=np.float32)[:, None]
    t_y = np.clip((ys - y_min_px * s) / max(1.0, (y_max_px - y_min_px) * s), 0.0, 1.0)
    xs = np.arange(bx0, bx1, dtype=np.float32)[None, :]
    t_x = np.clip((xs - bx0) / max(1.0, float(bw)), 0.0, 1.0)
    t = np.clip(0.75 * t_y + 0.25 * t_x, 0.0, 1.0)
    lcd_r = 181.0 * (1.0 - t) + 158.0 * t
    lcd_g = 192.0 * (1.0 - t) + 170.0 * t
    lcd_b = 150.0 * (1.0 - t) + 130.0 * t

    rng = np.random.default_rng(int(y_min_px * 100 + y_max_px))
    g_lo = rng.standard_normal((max(2, bh // 4), max(2, bw // 4))).astype(np.float32)
    grain = np.array(Image.fromarray(g_lo, mode="F").resize((bw, bh), Image.Resampling.BILINEAR), dtype=np.float32)
    lcd_r = lcd_r + grain * 2.1
    lcd_g = lcd_g + grain * 2.2
    lcd_b = lcd_b + grain * 1.9

    sh_dx = int(round(3.4 * s))
    sh_dy = int(round(4.4 * s))
    interior = (sdf_b <= -0.9).astype(np.float32)
    shifted_int = np.zeros_like(interior)
    if bh > sh_dy and bw > sh_dx:
        shifted_int[sh_dy:, sh_dx:] = interior[:bh - sh_dy, :bw - sh_dx]
    lit_interior = gaussian_filter(shifted_int, sigma=2.1 * s)
    cast_shadow = (1.0 - lit_interior) * 0.33
    ao_dist = np.clip(-sdf_b - 0.9, 0.0, 8.0)
    wall_ao = (1.0 - _smoothstep(0.0, 4.5, ao_dist)) * 0.04
    total_lcd_shade = np.clip(1.0 - cast_shadow - wall_ao, 0.58, 1.0)
    lcd_r *= total_lcd_shade
    lcd_g *= total_lcd_shade
    lcd_b *= total_lcd_shade

    if glass_sheen:
        u_g = t_x
        v_g = t_y
        sheen_band = np.exp(-(((v_g - 0.13 + 0.18 * u_g) / 0.11) ** 2)) * (1.0 - _smoothstep(0.08, 0.52, u_g))
        glint = np.exp(-(((u_g - 0.065) / 0.075) ** 2 + ((v_g - 0.075) / 0.075) ** 2))
        sheen = np.clip(sheen_band * 0.27 + glint * 0.40, 0.0, 0.54) * _smoothstep(0.0, 2.5, ao_dist)
        lcd_r = lcd_r + (248.0 - lcd_r) * sheen
        lcd_g = lcd_g + (250.0 - lcd_g) * sheen
        lcd_b = lcd_b + (242.0 - lcd_b) * sheen

    # 3. 3D Razor-Sharp Stepped Metallic Rim + Pure-Black Inner Gasket Step:
    #   - Pure-black inner gasket step: sdf in [-0.9 .. +1.4]
    #   - Dual-lit metallic outer rim:   sdf in [+1.4 .. +3.7]
    aa = 0.35
    w_lcd = 1.0 - _smoothstep(-0.9 - aa, -0.9 + aa, sdf_b)
    w_gasket = _smoothstep(-0.9 - aa, -0.9 + aa, sdf_b) * (1.0 - _smoothstep(1.4 - aa, 1.4 + aa, sdf_b))
    w_bevel = _smoothstep(1.4 - aa, 1.4 + aa, sdf_b) * (1.0 - _smoothstep(3.7 - aa, 3.7 + aa, sdf_b))
    alpha = 1.0 - _smoothstep(3.7 - aa, 3.7 + aa, sdf_b)

    gasket_v = 2.0 + 6.0 * np.clip(-ndotl_2d * 0.5 + 0.5, 0.0, 1.0)

    u_ridge = np.clip((sdf_b - 2.55) / 1.15, -1.0, 1.0)
    r_nx = nx * u_ridge * 0.85
    r_ny = ny * u_ridge * 0.85
    r_nz = np.sqrt(np.clip(1.0 - r_nx * r_nx - r_ny * r_ny, 0.08, 1.0))
    r_ndotl = np.clip(r_nx * LIGHT_DIR[0] + r_ny * LIGHT_DIR[1] + r_nz * LIGHT_DIR[2], 0.0, 1.0)
    r_ndoth = np.clip(r_nx * HALF_DIR[0] + r_ny * HALF_DIR[1] + r_nz * HALF_DIR[2], 0.0, 1.0)
    r_b_ndotl = np.clip(r_nx * BACK_DIR[0] + r_ny * BACK_DIR[1] + r_nz * BACK_DIR[2], 0.0, 1.0)
    r_b_ndoth = np.clip(r_nx * BACK_HALF[0] + r_ny * BACK_HALF[1] + r_nz * BACK_HALF[2], 0.0, 1.0)
    bevel_v = np.clip(
        26.0 + 98.0 * r_ndotl + 128.0 * (r_ndoth ** 11) + 64.0 * r_b_ndotl + 78.0 * (r_b_ndoth ** 10),
        0.0,
        242.0,
    )

    frame_v = w_gasket * gasket_v + w_bevel * bevel_v
    out_r = w_lcd * lcd_r + frame_v
    out_g = w_lcd * lcd_g + frame_v
    out_b = w_lcd * lcd_b + frame_v

    a = alpha[:, :, None]
    out_rgb = np.stack([out_r, out_g, out_b], axis=-1)
    blended = out_rgb * a + sub[:, :, :3] * (1.0 - a)
    canvas_arr[by0:by1, bx0:bx1, :3] = np.clip(blended, 0, 255).astype(np.uint8)
    canvas_arr[by0:by1, bx0:bx1, 3] = 255


def draw_curved_text(img, text, cx, cy, radius, font, char_angle_deg=4.15, embossed=True):
    """Render curved text centered at the top (-90 deg) with 3D metallic silver gradient & extrusion shadow."""
    total_ang = char_angle_deg * (len(text) - 1)
    start_ang = -90.0 - total_ang / 2.0
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        ang_deg = start_ang + i * char_angle_deg
        ang_rad = math.radians(ang_deg)
        box = 160
        mid = box // 2
        glyph_im = Image.new("RGBA", (box, box), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glyph_im)
        if embossed:
            # Multi-step 3D black extrusion shadow
            for dx_s, dy_s, a_s in [(6, 9, 235), (4, 6, 235), (2, 3, 210)]:
                gd.text((mid + dx_s, mid + dy_s), ch, font=font, fill=(0, 0, 0, a_s), anchor="mm")
            # Top-left bright metallic bevel edge
            gd.text((mid - 2, mid - 2), ch, font=font, fill=(255, 255, 255, 225), anchor="mm")
            # Metallic silver vertical gradient face (250 top -> 182 bottom, R==G==B)
            mask_im = Image.new("L", (box, box), 0)
            ImageDraw.Draw(mask_im).text((mid, mid), ch, font=font, fill=255, anchor="mm")
            m_arr = np.array(mask_im)
            ys_m, _ = np.where(m_arr > 0)
            if ys_m.size > 0:
                y_top, y_bot = int(ys_m.min()), max(int(ys_m.min()) + 1, int(ys_m.max()))
                yy_g = np.arange(box, dtype=np.float32)[:, None]
                t_g = np.clip((yy_g - y_top) / float(y_bot - y_top), 0.0, 1.0)
                grad_lum = np.broadcast_to((250.0 * (1.0 - t_g) + 182.0 * t_g), (box, box)).astype(np.uint8)
                face_arr = np.zeros((box, box, 4), dtype=np.uint8)
                face_arr[:, :, 0] = grad_lum
                face_arr[:, :, 1] = grad_lum
                face_arr[:, :, 2] = grad_lum
                face_arr[:, :, 3] = m_arr
                glyph_im.alpha_composite(Image.fromarray(face_arr, mode="RGBA"))
            else:
                gd.text((mid, mid), ch, font=font, fill=(224, 224, 224, 255), anchor="mm")
        else:
            gd.text((mid, mid), ch, font=font, fill=(224, 224, 224, 255), anchor="mm")
        rot = glyph_im.rotate(-(ang_deg + 90.0), resample=Image.Resampling.BICUBIC, expand=False)
        px = int(round(cx + radius * math.cos(ang_rad) - mid))
        py = int(round(cy + radius * math.sin(ang_rad) - mid))
        img.alpha_composite(rot, (px, py))


def render_7seg_glyph(ch, color_rgba, target_h, digit_w, thick_ratio=0.245, slant=0.095,
                      ghost_rgba=None, lcd_shadow=False):
    """Render chunky Casio 7-segment glyph with optional faint inactive ghost segments & LCD backing shadow."""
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
        if lcd_shadow:
            im = add_lcd_ink_shadow(im, dx_px=1.6, dy_px=2.2, shadow_alpha=0.24, blur_px=0.65, s=s)
        out_w = max(12, round(W / s))
        return im.resize((out_w, target_h), Image.Resampling.LANCZOS)

    slant_pad = int(round(target_h * slant)) + 6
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

    # When ghost_rgba is enabled, keep uniform 7-seg cell geometry (including '1') so ghost segments align cleanly
    uniform_cell = ghost_rgba is not None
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
            (x0 + dw - t, y0 + t + gap * 0.4) if (ch != "1" or uniform_cell) else (x0 + dw - t, y0),
            (x0 + dw, y0 + gap * 0.6) if (ch != "1" or uniform_cell) else (x0 + dw, y0),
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
            (x0 + dw, y0 + dh - gap * 0.6) if (ch != "1" or uniform_cell) else (x0 + dw, y0 + dh),
            (x0 + dw - t, y0 + dh - t - gap * 0.4) if (ch != "1" or uniform_cell) else (x0 + dw - t, y0 + dh),
        ],
    }

    # Draw active segments on their own layer so LCD shadow only applies to lit liquid crystal
    active_im = Image.new("RGBA", (W_full, H), (0, 0, 0, 0))
    da = ImageDraw.Draw(active_im)
    active_names = set(SEG_MAP[ch])
    for name in active_names:
        da.polygon([skew(px, py) for px, py in segs[name]], fill=color_rgba)

    if lcd_shadow:
        active_im = add_lcd_ink_shadow(active_im, dx_px=1.6, dy_px=2.2, shadow_alpha=0.24, blur_px=0.65, s=s)

    if ghost_rgba is not None:
        im = Image.new("RGBA", (W_full, H), (0, 0, 0, 0))
        dg = ImageDraw.Draw(im)
        for name in "abcdefg":
            if name not in active_names:
                dg.polygon([skew(px, py) for px, py in segs[name]], fill=ghost_rgba)
        im.alpha_composite(active_im)
    else:
        im = active_im

    if not uniform_cell:
        bb = im.getbbox()
        if bb:
            pad_x = 4
            cx0 = max(0, bb[0] - pad_x)
            cx1 = min(W_full, bb[2] + pad_x)
            im = im.crop((cx0, 0, cx1, H))
    else:
        # Tight uniform crop based on full '8' bounding box + shadow room
        ref_im = Image.new("RGBA", (W_full, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(ref_im)
        for name in "abcdefg":
            dr.polygon([skew(px, py) for px, py in segs[name]], fill=(255, 255, 255, 255))
        rbb = ref_im.getbbox()
        if rbb:
            cx0 = max(0, rbb[0] - 4)
            cx1 = min(W_full, rbb[2] + int(3.0 * s))
            im = im.crop((cx0, 0, cx1, H))

    out_w = max(14, round(im.width / s))
    return im.resize((out_w, target_h), Image.Resampling.LANCZOS)


def render_cropped_glyph(text, rgb, size_px, stroke_px=0.5, pad_x=4, ref_char="0", pad_y=4, lcd_shadow=False):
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

    extra_r = int(2.2 * s) if lcd_shadow else 0
    extra_b = int(2.4 * s) if lcd_shadow else 0
    top = max(0, min(rb[1], bb[1]) - pad_y)
    bottom = min(ch_box, max(rb[3], bb[3]) + pad_y + extra_b)
    crop = im.crop((max(0, bb[0] - pad_x), top, min(cw, bb[2] + pad_x + extra_r), bottom))
    if lcd_shadow:
        crop = add_lcd_ink_shadow(crop, dx_px=1.1, dy_px=1.5, shadow_alpha=0.20, blur_px=0.45, s=s)
    nw = max(1, round(crop.width / s))
    nh = max(1, round(crop.height / s))
    return crop.resize((nw, nh), Image.Resampling.LANCZOS)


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

    # Subtle ghost segments (alpha=15/255 ≈ 5.9%) for authentic Casio LCD look without hurting legibility
    ghost_col = (24, 32, 18, 15)
    chars = list("0123456789") + [":"]
    for ch in chars:
        fname = "colon.png" if ch == ":" else f"{ch}.png"

        im_norm = render_7seg_glyph(
            ch, LCD_INK + (255,), target_h=80, digit_w=55, thick_ratio=0.245, slant=0.095,
            ghost_rgba=ghost_col, lcd_shadow=True,
        )
        im_norm.save(os.path.join(norm_dir, fname))
        metrics["normal"][ch] = {"w": im_norm.width, "h": im_norm.height}

        im_aod = render_7seg_glyph(ch, AOD_WHITE + (255,), target_h=110, digit_w=68, thick_ratio=0.142, slant=0.095)
        im_aod.save(os.path.join(aod_dir, fname))
        metrics["aod"][ch] = {"w": im_aod.width, "h": im_aod.height}

    return metrics


def generate_data_and_text_sprites():
    """Generate tightly cropped bold sprites with {w, h} metrics for slots, temp, battery %, labels, and dates."""
    metrics = {}

    # 1. Main LCD slot & HR digits (data/lcd) - 31px bold (with subtle LCD backing shadow)
    lcd_dir = os.path.join(ASSETS_DIR, "data", "lcd")
    ensure_dir(lcd_dir)
    metrics["lcd"] = {}
    for ch in "0123456789":
        im = render_cropped_glyph(ch, LCD_INK, 31, stroke_px=0.45, pad_x=4, lcd_shadow=True)
        im.save(os.path.join(lcd_dir, f"{ch}.png"))
        metrics["lcd"][ch] = {"w": im.width, "h": im.height}
    for key, sym in [("dot", "."), ("pct", "%"), ("dash", "-"), ("invalid", "--")]:
        im = render_cropped_glyph(sym, LCD_INK, 31, stroke_px=0.45, pad_x=4, lcd_shadow=True)
        im.save(os.path.join(lcd_dir, f"{key}.png"))
        metrics["lcd"][key] = {"w": im.width, "h": im.height}

    # 2. Compact LCD slot digits for 4-5 char values (data/lcd_sm) - 24px bold
    lcd_sm_dir = os.path.join(ASSETS_DIR, "data", "lcd_sm")
    ensure_dir(lcd_sm_dir)
    metrics["lcd_sm"] = {}
    for ch in "0123456789":
        im = render_cropped_glyph(ch, LCD_INK, 24, stroke_px=0.38, pad_x=4, lcd_shadow=True)
        im.save(os.path.join(lcd_sm_dir, f"{ch}.png"))
        metrics["lcd_sm"][ch] = {"w": im.width, "h": im.height}
    for key, sym in [("dot", "."), ("pct", "%"), ("dash", "-")]:
        im = render_cropped_glyph(sym, LCD_INK, 24, stroke_px=0.38, pad_x=4, lcd_shadow=True)
        im.save(os.path.join(lcd_sm_dir, f"{key}.png"))
        metrics["lcd_sm"][key] = {"w": im.width, "h": im.height}

    # 3. Temperature font (data/temp) - 38px bold with tight °C (larger, centered in y=70..126)
    tdir = os.path.join(ASSETS_DIR, "data", "temp")
    ensure_dir(tdir)
    t_sample = None
    for ch in "0123456789":
        tim = render_cropped_glyph(ch, LCD_INK, 38, stroke_px=0.55, pad_x=4, lcd_shadow=True)
        tim.save(os.path.join(tdir, f"{ch}.png"))
        if ch == "0":
            t_sample = tim
    render_cropped_glyph("-", LCD_INK, 38, stroke_px=0.55, pad_x=4, lcd_shadow=True).save(os.path.join(tdir, "minus.png"))
    render_cropped_glyph("°C", LCD_INK, 36, stroke_px=0.5, pad_x=4, lcd_shadow=True).save(os.path.join(tdir, "degc.png"))
    render_cropped_glyph("--", LCD_INK, 36, stroke_px=0.5, pad_x=4, lcd_shadow=True).save(os.path.join(tdir, "invalid.png"))
    metrics["temp_h"] = t_sample.height

    # 3b. Dedicated larger HR / Bottom Pill font (data/hr) - 35px bold (dead-centered in pill y=389..433)
    hrdir = os.path.join(ASSETS_DIR, "data", "hr")
    ensure_dir(hrdir)
    metrics["hr"] = {}
    hr_sample = None
    for ch in "0123456789":
        him = render_cropped_glyph(ch, LCD_INK, 35, stroke_px=0.5, pad_x=4, lcd_shadow=True)
        him.save(os.path.join(hrdir, f"{ch}.png"))
        metrics["hr"][ch] = {"w": him.width, "h": him.height}
        if ch == "0":
            hr_sample = him
    for key, sym, sz, st in [
        ("dot", ".", 35, 0.5),
        ("pct", "%", 33, 0.45),
        ("dash", "-", 35, 0.5),
        ("invalid", "--", 33, 0.45),
    ]:
        him = render_cropped_glyph(sym, LCD_INK, sz, stroke_px=st, pad_x=4, lcd_shadow=True)
        him.save(os.path.join(hrdir, f"{key}.png"))
        metrics["hr"][key] = {"w": him.width, "h": him.height}
    metrics["hr_h"] = hr_sample.height

    # 4. Battery ring % font (data/batt) - 25px bold olive-sage (dead-centered at cy=112 for BATT default)
    bdir = os.path.join(ASSETS_DIR, "data", "batt")
    ensure_dir(bdir)
    metrics["batt"] = {}
    for ch in "0123456789":
        im = render_cropped_glyph(ch, LCD_TOP, 25, stroke_px=0.35, pad_x=4)
        im.save(os.path.join(bdir, f"{ch}.png"))
        metrics["batt"][ch] = {"w": im.width, "h": im.height}
    for key, sym in [("dot", "."), ("pct", "%"), ("dash", "-"), ("invalid", "--")]:
        im = render_cropped_glyph(sym, LCD_TOP, 25, stroke_px=0.35, pad_x=4)
        im.save(os.path.join(bdir, f"{key}.png"))
        metrics["batt"][key] = {"w": im.width, "h": im.height}

    # 4b. Compact circular ring font (data/batt_sm) - 19px bold olive-sage (for labeled ring metrics & 4-5 char values)
    bsmdir = os.path.join(ASSETS_DIR, "data", "batt_sm")
    ensure_dir(bsmdir)
    metrics["batt_sm"] = {}
    bsm_sample = None
    for ch in "0123456789":
        im = render_cropped_glyph(ch, LCD_TOP, 19, stroke_px=0.28, pad_x=3)
        im.save(os.path.join(bsmdir, f"{ch}.png"))
        metrics["batt_sm"][ch] = {"w": im.width, "h": im.height}
        if ch == "0":
            bsm_sample = im
    for key, sym in [("dot", "."), ("pct", "%"), ("dash", "-"), ("k", "k"), ("invalid", "--")]:
        im = render_cropped_glyph(sym, LCD_TOP, 19, stroke_px=0.28, pad_x=3)
        im.save(os.path.join(bsmdir, f"{key}.png"))
        metrics["batt_sm"][key] = {"w": im.width, "h": im.height}
    metrics["batt_sm_h"] = bsm_sample.height

    # 5. Fixed 76x20 bold labels for the 4 biometric slots (labels/) with subtle LCD shadow
    ldir = os.path.join(ASSETS_DIR, "labels")
    ensure_dir(ldir)
    s = 4
    f_lbl = load_bold_font(17 * s)
    f_lbl_sm = load_bold_font(14 * s)
    for f_key, f_label, _fsc, _ftc, _ in DATA_FIELDS:
        lim = Image.new("RGBA", (76 * s, 20 * s), (0, 0, 0, 0))
        use_f = f_lbl_sm if len(f_label) >= 5 else f_lbl
        ImageDraw.Draw(lim).text((38 * s, 10 * s), f_label, font=use_f, fill=LCD_INK_SOFT + (255,),
                                 anchor="mm", stroke_width=int(0.25 * s), stroke_fill=LCD_INK_SOFT + (255,))
        lim = add_lcd_ink_shadow(lim, dx_px=0.9, dy_px=1.2, shadow_alpha=0.18, blur_px=0.4, s=s)
        lim.resize((76, 20), Image.Resampling.LANCZOS).save(os.path.join(ldir, f"{f_key}.png"))

    # 5b. Fixed 68x18 embossed metallic labels for configurable horizontal progress bar (bar_labels/)
    bldir = os.path.join(ASSETS_DIR, "bar_labels")
    ensure_dir(bldir)
    f_blbl = load_bold_font(15 * s)
    for b_key, b_label, _bsc, _btc in BAR_FIELDS:
        blim = Image.new("RGBA", (68 * s, 18 * s), (0, 0, 0, 0))
        bd = ImageDraw.Draw(blim)
        bd.text((3.2 * s, 10.2 * s), b_label, font=f_blbl, fill=(0, 0, 0, 220), anchor="lm")
        bd.text((2 * s, 9 * s), b_label, font=f_blbl, fill=(216, 222, 228, 255), anchor="lm")
        blim.resize((68, 18), Image.Resampling.LANCZOS).save(os.path.join(bldir, f"{b_key}.png"))

    # 5c. Fixed 46x14 olive-sage micro-labels for configurable circular ring (ring_labels/)
    rldir = os.path.join(ASSETS_DIR, "ring_labels")
    ensure_dir(rldir)
    f_rlbl = load_bold_font(11 * s)
    for r_key, _r_title, r_short, _rsc, _rtc, _r_sample in RING_FIELDS:
        rlim = Image.new("RGBA", (46 * s, 14 * s), (0, 0, 0, 0))
        ImageDraw.Draw(rlim).text((23 * s, 7 * s), r_short, font=f_rlbl, fill=LCD_TOP + (255,), anchor="mm")
        rlim.resize((46, 14), Image.Resampling.LANCZOS).save(os.path.join(rldir, f"{r_key}.png"))

    # 5d. Fixed 46x24 dark LCD unit labels for configurable bottom pill (pill_units/)
    pudir = os.path.join(ASSETS_DIR, "pill_units")
    ensure_dir(pudir)
    f_punit = load_bold_font(17 * s)
    for p_key, _p_title, p_unit, _psc, _ptc, _p_sample in PILL_FIELDS:
        puim = Image.new("RGBA", (46 * s, 24 * s), (0, 0, 0, 0))
        ImageDraw.Draw(puim).text((23 * s, 12 * s), p_unit, font=f_punit, fill=LCD_INK + (255,),
                                  anchor="mm", stroke_width=int(0.32 * s), stroke_fill=LCD_INK + (255,))
        puim = add_lcd_ink_shadow(puim, dx_px=1.2, dy_px=1.7, shadow_alpha=0.22, blur_px=0.55, s=s)
        puim.resize((46, 24), Image.Resampling.LANCZOS).save(os.path.join(pudir, f"{p_key}.png"))

    # 5e. Fixed 30x28 dark LCD silhouette icons for configurable bottom pill (pill_icons/)
    pidir = os.path.join(ASSETS_DIR, "pill_icons")
    ensure_dir(pidir)
    ink = LCD_INK + (255,)
    for p_key, _p_title, _p_unit, _psc, _ptc, _p_sample in PILL_FIELDS:
        pim = Image.new("RGBA", (30 * s, 28 * s), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pim)
        cx_i, cy_i = 15 * s, 14 * s
        if p_key == "hr":
            draw_heart_shape(pd, cx_i, cy_i, 26 * s, 24 * s, ink)
        elif p_key == "rhr":
            draw_heart_shape(pd, cx_i, cy_i, 26 * s, 24 * s, ink)
            # Crisp inner rest pulse cutout to distinguish resting HR from live HR
            pd.line([
                (cx_i - 6.5 * s, cy_i - 0.5 * s), (cx_i - 2.5 * s, cy_i - 0.5 * s),
                (cx_i - 0.5 * s, cy_i - 5.0 * s), (cx_i + 1.8 * s, cy_i + 4.0 * s),
                (cx_i + 3.5 * s, cy_i - 0.5 * s), (cx_i + 6.5 * s, cy_i - 0.5 * s),
            ], fill=(0, 0, 0, 0), width=max(2, int(2.2 * s)))
        elif p_key == "steps":
            # Two crisp retro shoe/footprint silhouettes
            pd.ellipse([cx_i - 9.5 * s, cy_i - 10 * s, cx_i - 1.5 * s, cy_i + 1.5 * s], fill=ink)
            pd.ellipse([cx_i - 8.5 * s, cy_i + 2.8 * s, cx_i - 2.5 * s, cy_i + 8.5 * s], fill=ink)
            pd.ellipse([cx_i + 1.5 * s, cy_i - 6 * s, cx_i + 9.5 * s, cy_i + 5.5 * s], fill=ink)
            pd.ellipse([cx_i + 2.5 * s, cy_i + 6.8 * s, cx_i + 8.5 * s, cy_i + 12 * s], fill=ink)
        elif p_key == "cal":
            # Bold solid flame silhouette
            pts = [
                (cx_i, cy_i - 11.5 * s),
                (cx_i + 5.5 * s, cy_i - 4.5 * s),
                (cx_i + 8.5 * s, cy_i + 2.0 * s),
                (cx_i + 6.5 * s, cy_i + 8.5 * s),
                (cx_i, cy_i + 11.5 * s),
                (cx_i - 6.8 * s, cy_i + 8.5 * s),
                (cx_i - 8.5 * s, cy_i + 1.5 * s),
                (cx_i - 4.5 * s, cy_i - 5.0 * s),
                (cx_i - 2.0 * s, cy_i - 2.5 * s),
            ]
            pd.polygon(pts, fill=ink)
            pd.ellipse([cx_i - 3.2 * s, cy_i + 1.8 * s, cx_i + 3.2 * s, cy_i + 8.2 * s], fill=(0, 0, 0, 0))
        elif p_key == "dist":
            # Map pin silhouette
            pd.ellipse([cx_i - 8.2 * s, cy_i - 11 * s, cx_i + 8.2 * s, cy_i + 5.4 * s], fill=ink)
            pd.polygon([
                (cx_i - 7.3 * s, cy_i + 0.5 * s),
                (cx_i + 7.3 * s, cy_i + 0.5 * s),
                (cx_i, cy_i + 11.5 * s),
            ], fill=ink)
            pd.ellipse([cx_i - 3.4 * s, cy_i - 6.2 * s, cx_i + 3.4 * s, cy_i + 0.6 * s], fill=(0, 0, 0, 0))
        elif p_key == "pai":
            # Ascending 3-bar activity emblem
            pd.rounded_rectangle([cx_i - 10 * s, cy_i + 2 * s, cx_i - 4.5 * s, cy_i + 10 * s], radius=1.2 * s, fill=ink)
            pd.rounded_rectangle([cx_i - 2.7 * s, cy_i - 4 * s, cx_i + 2.8 * s, cy_i + 10 * s], radius=1.2 * s, fill=ink)
            pd.rounded_rectangle([cx_i + 4.5 * s, cy_i - 10 * s, cx_i + 10 * s, cy_i + 10 * s], radius=1.2 * s, fill=ink)
        elif p_key == "bio":
            # Bold lightning bolt (BioCharge)
            pts = [
                (cx_i + 2.0 * s, cy_i - 11.5 * s),
                (cx_i - 7.5 * s, cy_i + 1.0 * s),
                (cx_i - 0.5 * s, cy_i + 1.0 * s),
                (cx_i - 2.5 * s, cy_i + 11.5 * s),
                (cx_i + 7.5 * s, cy_i - 1.2 * s),
                (cx_i + 0.8 * s, cy_i - 1.2 * s),
            ]
            pd.polygon(pts, fill=ink)
        elif p_key == "hrv":
            # Crisp ECG / HRV pulse waveform
            pd.line([
                (cx_i - 11.5 * s, cy_i + 1 * s),
                (cx_i - 6.5 * s, cy_i + 1 * s),
                (cx_i - 3.5 * s, cy_i - 9.5 * s),
                (cx_i + 0.5 * s, cy_i + 9.5 * s),
                (cx_i + 4.2 * s, cy_i - 5.0 * s),
                (cx_i + 6.8 * s, cy_i + 1 * s),
                (cx_i + 11.5 * s, cy_i + 1 * s),
            ], fill=ink, width=max(2, int(2.7 * s)), joint="curve")
        elif p_key == "spo2":
            # Water / O2 droplet silhouette
            pd.polygon([
                (cx_i, cy_i - 11.2 * s),
                (cx_i + 8.0 * s, cy_i + 2.2 * s),
                (cx_i - 8.0 * s, cy_i + 2.2 * s),
            ], fill=ink)
            pd.ellipse([cx_i - 8.2 * s, cy_i - 2.8 * s, cx_i + 8.2 * s, cy_i + 11.2 * s], fill=ink)
            pd.arc([cx_i - 4.8 * s, cy_i + 0.8 * s, cx_i + 4.8 * s, cy_i + 8.6 * s],
                   start=110, end=185, fill=(0, 0, 0, 0), width=max(2, int(2.0 * s)))
        elif p_key == "alti":
            # Twin mountain peaks
            pd.polygon([
                (cx_i - 11.5 * s, cy_i + 9.5 * s),
                (cx_i - 2.5 * s, cy_i - 9.5 * s),
                (cx_i + 5.5 * s, cy_i + 9.5 * s),
            ], fill=ink)
            pd.polygon([
                (cx_i - 1.0 * s, cy_i + 9.5 * s),
                (cx_i + 5.5 * s, cy_i - 3.8 * s),
                (cx_i + 11.5 * s, cy_i + 9.5 * s),
            ], fill=ink)
        elif p_key == "batt":
            # Crisp horizontal battery cell with 3 bars
            pd.rounded_rectangle([cx_i - 11 * s, cy_i - 6.5 * s, cx_i + 8.5 * s, cy_i + 6.5 * s],
                                 radius=2.0 * s, outline=ink, width=max(2, int(2.1 * s)))
            pd.rounded_rectangle([cx_i + 8.5 * s, cy_i - 3.0 * s, cx_i + 11.5 * s, cy_i + 3.0 * s],
                                 radius=1.0 * s, fill=ink)
            for bi in range(3):
                bx0 = cx_i - 7.8 * s + bi * 5.0 * s
                pd.rectangle([bx0, cy_i - 3.4 * s, bx0 + 3.4 * s, cy_i + 3.4 * s], fill=ink)
        pim = add_lcd_ink_shadow(pim, dx_px=1.2, dy_px=1.7, shadow_alpha=0.22, blur_px=0.55, s=s)
        pim.resize((30, 28), Image.Resampling.LANCZOS).save(os.path.join(pidir, f"{p_key}.png"))

    # 6. Normal & AOD Unified English Date Sprite Sets (date_norm/ & date_aod/)
    for folder, rgb, size_px, stroke_px, use_sh in [
        ("date_norm", LCD_INK, 24, 0.42, True),
        ("date_aod", AOD_WHITE, 32, 0.52, False),
    ]:
        ddir = os.path.join(ASSETS_DIR, folder)
        ensure_dir(ddir)
        metrics[folder] = {"wd": {}, "d": {}, "m": {}}
        for wd_idx, wd_str in DAYS_EN.items():
            im = render_cropped_glyph(wd_str, rgb, size_px, stroke_px=stroke_px, pad_x=4, ref_char="SUN", lcd_shadow=use_sh)
            im.save(os.path.join(ddir, f"wd_{wd_idx}.png"))
            metrics[folder]["wd"][str(wd_idx)] = {"w": im.width, "h": im.height}
        for dch in "0123456789":
            im = render_cropped_glyph(dch, rgb, size_px, stroke_px=stroke_px, pad_x=4, ref_char="SUN", lcd_shadow=use_sh)
            im.save(os.path.join(ddir, f"d_{dch}.png"))
            metrics[folder]["d"][dch] = {"w": im.width, "h": im.height}
        for m_idx, m_str in MONTHS_EN.items():
            im = render_cropped_glyph(m_str, rgb, size_px, stroke_px=stroke_px, pad_x=4, ref_char="SUN", lcd_shadow=use_sh)
            im.save(os.path.join(ddir, f"m_{m_idx}.png"))
            metrics[folder]["m"][str(m_idx)] = {"w": im.width, "h": im.height}

    return metrics


def generate_icons():
    """Generate dark LCD silhouette weather icons (36x30), separate night badge (16x16), 7-bar & 12-seg ring."""
    icons_dir = os.path.join(ASSETS_DIR, "icons")
    ensure_dir(icons_dir)

    # 1. 29-State Retro Dark LCD Weather Silhouettes (36x30) - strictly weather condition
    wdir = os.path.join(icons_dir, "weather")
    ensure_dir(wdir)
    ink = LCD_INK + (255,)
    ink_soft = (42, 50, 36, 255)

    # Separate Night Status Badge (16x16 dark LCD crescent moon)
    ns = 4
    nim = Image.new("RGBA", (16 * ns, 16 * ns), (0, 0, 0, 0))
    nd = ImageDraw.Draw(nim)
    ncx, ncy = 8 * ns, 8 * ns
    nd.ellipse([ncx - 6.2 * ns, ncy - 6.2 * ns, ncx + 6.2 * ns, ncy + 6.2 * ns], fill=ink)
    nd.ellipse([ncx - 1.5 * ns, ncy - 7.5 * ns, ncx + 8.5 * ns, ncy + 2.5 * ns], fill=(0, 0, 0, 0))
    nim = add_lcd_ink_shadow(nim, dx_px=0.8, dy_px=1.1, shadow_alpha=0.18, blur_px=0.4, s=ns)
    nim.resize((16, 16), Image.Resampling.LANCZOS).save(os.path.join(icons_dir, "night.png"))

    def draw_cloud(d, cx, cy, sc, color=ink):
        d.ellipse([cx - 11.5 * sc, cy - 4.5 * sc, cx + 2.0 * sc, cy + 8.5 * sc], fill=color)
        d.ellipse([cx - 5.0 * sc, cy - 10.5 * sc, cx + 9.0 * sc, cy + 5.0 * sc], fill=color)
        d.ellipse([cx + 2.0 * sc, cy - 4.5 * sc, cx + 13.0 * sc, cy + 8.5 * sc], fill=color)
        d.rounded_rectangle([cx - 10.5 * sc, cy + 1 * sc, cx + 12.0 * sc, cy + 8.5 * sc], radius=3.2 * sc, fill=color)

    def draw_sun(d, cx, cy, sc, color=ink):
        d.ellipse([cx - 6.2 * sc, cy - 6.2 * sc, cx + 6.2 * sc, cy + 6.2 * sc], fill=color)
        for a in range(0, 360, 45):
            r1, r2 = 8.4 * sc, 12.0 * sc
            rad = math.radians(a)
            d.line([cx + r1 * math.cos(rad), cy + r1 * math.sin(rad),
                    cx + r2 * math.cos(rad), cy + r2 * math.sin(rad)],
                   fill=color, width=max(2, int(2.3 * sc)))

    def draw_rain(d, cx, cy, sc, count=3):
        for i in range(count):
            ox = cx - (count - 1) * 4.0 * sc + i * 8.0 * sc
            d.line([ox, cy + 8.5 * sc, ox - 2.2 * sc, cy + 13.5 * sc], fill=ink, width=max(2, int(2.2 * sc)))

    def draw_snow(d, cx, cy, sc, count=3):
        for i in range(count):
            ox = cx - (count - 1) * 4.0 * sc + i * 8.0 * sc
            d.ellipse([ox - 2.2 * sc, cy + 8.5 * sc, ox + 2.2 * sc, cy + 12.9 * sc], fill=ink)

    def draw_bolt(d, cx, cy, sc):
        pts = [(cx + 1 * sc, cy + 5.5 * sc), (cx - 3.5 * sc, cy + 10.5 * sc), (cx + 0.5 * sc, cy + 10.5 * sc),
               (cx - 1.5 * sc, cy + 15.0 * sc), (cx + 4.5 * sc, cy + 9.5 * sc), (cx + 0.5 * sc, cy + 9.5 * sc)]
        d.polygon(pts, fill=ink)

    for idx in range(29):
        sc = 4
        wim = Image.new("RGBA", (36 * sc, 30 * sc), (0, 0, 0, 0))
        wd = ImageDraw.Draw(wim)
        cx, cy = 18 * sc, 14 * sc
        if idx in (3, 28):
            draw_sun(wd, cx, cy + 1 * sc, sc)
        elif idx in (0, 4, 26):
            draw_cloud(wd, cx, cy + 1 * sc, sc)
        elif idx in (1, 5, 7, 10, 18, 21, 24, 27):
            draw_cloud(wd, cx, cy - 1.5 * sc, sc * 0.92)
            draw_rain(wd, cx, cy - 1.5 * sc, sc * 0.92, 3 if idx in (7, 10, 18, 21, 24) else 2)
        elif idx in (2, 6, 8, 9, 16):
            draw_cloud(wd, cx, cy - 1.5 * sc, sc * 0.92)
            draw_snow(wd, cx, cy - 1.5 * sc, sc * 0.92, 3)
        elif idx in (12, 19):
            draw_cloud(wd, cx, cy - 1.5 * sc, sc * 0.92)
            draw_rain(wd, cx - 2 * sc, cy - 1.5 * sc, sc * 0.92, 2)
            draw_snow(wd, cx + 4 * sc, cy - 1.5 * sc, sc * 0.92, 1)
        elif idx in (15, 20):
            draw_cloud(wd, cx, cy - 2 * sc, sc * 0.92)
            draw_bolt(wd, cx, cy - 2 * sc, sc * 0.92)
        elif idx in (13, 14, 17, 11, 22, 23):
            for row in (-4.5, 0, 4.5):
                wd.rounded_rectangle([cx - 11 * sc, cy + row * sc - 1.4 * sc, cx + 11 * sc, cy + row * sc + 1.4 * sc],
                                     radius=1.4 * sc, fill=ink)
        else:
            draw_sun(wd, cx + 5 * sc, cy - 4 * sc, sc * 0.62, ink_soft)
            draw_cloud(wd, cx - 1.5 * sc, cy + 1.5 * sc, sc * 0.90)
        wim = add_lcd_ink_shadow(wim, dx_px=1.0, dy_px=1.4, shadow_alpha=0.20, blur_px=0.45, s=sc)
        wim.resize((36, 30), Image.Resampling.LANCZOS).save(os.path.join(wdir, f"{idx}.png"))

    # 2. 7-Segment Horizontal Progress Bar with 3D recessed tray & beveled cells (138x17 at x=132, y=140)
    s = 4
    bbar_dir = os.path.join(ASSETS_DIR, "batt_bar")
    ensure_dir(bbar_dir)
    for filled in range(8):
        bim = Image.new("RGBA", (138 * s, 17 * s), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bim)
        # Sharper recessed dark tray behind the 7 cells (top-left shadow, crisp bottom-right lip)
        bd.rounded_rectangle([0, 0, 138 * s - 1, 17 * s - 1], radius=3 * s,
                             fill=(6, 7, 6, 242), outline=(64, 68, 64, 235), width=int(1.0 * s))
        bd.line([(2 * s, 16.0 * s), (136 * s, 16.0 * s)], fill=(122, 128, 122, 180), width=int(0.9 * s))
        for i in range(7):
            bx = (2.5 + i * 19.2) * s
            bw = 16.0 * s
            by0, by1 = 2.4 * s, 14.6 * s
            if i < filled:
                # Active recessed olive LCD block with top inner shadow & crisp bottom catch-light
                bd.rectangle([bx, by0, bx + bw, by1], fill=(174, 186, 145, 255))
                bd.rectangle([bx, by0, bx + bw, by0 + 2.2 * s], fill=(116, 126, 96, 255))
                bd.rectangle([bx, by0, bx + 1.8 * s, by1], fill=(128, 138, 108, 255))
                bd.rectangle([bx + 1.5 * s, by1 - 1.6 * s, bx + bw, by1], fill=(202, 212, 172, 255))
            else:
                # Empty dark recessed cell with crisp high-contrast olive rim
                bd.rectangle([bx, by0, bx + bw, by1], fill=(10, 12, 10, 255),
                             outline=(152, 162, 132, 235), width=int(1.3 * s))
                bd.line([(bx + 1.4 * s, by0 + 1.4 * s), (bx + bw - 1.4 * s, by0 + 1.4 * s)],
                        fill=(3, 4, 3, 255), width=int(1.3 * s))
        bim.resize((138, 17), Image.Resampling.LANCZOS).save(os.path.join(bbar_dir, f"{filled}.png"))

    # 3. 12-Segment Circular 3D Battery Ring Gauge (0..12 filled, 118x118 at x=281, y=53 -> center 340, 112)
    bring_dir = os.path.join(ASSETS_DIR, "batt_ring")
    ensure_dir(bring_dir)
    S_ring = 118
    RS = S_ring * s
    cx_f = cy_f = RS / 2.0
    yy, xx = np.mgrid[:RS, :RS].astype(np.float32)
    dx = (xx - cx_f) / float(s)
    dy = (yy - cy_f) / float(s)
    dist = np.sqrt(dx * dx + dy * dy)
    inv_d = 1.0 / np.maximum(dist, 1e-4)
    ux = dx * inv_d
    uy = dy * inv_d
    rad_lit = ux * LIGHT_DIR[0] + uy * LIGHT_DIR[1]

    # Precompute static 3D dual-lit steel bezel ring & pure-black trenches (R==G==B)
    aa = 0.38
    w_outer_sh = _smoothstep(54.8, 55.3, dist) * (1.0 - _smoothstep(55.4, 59.0, dist))
    w_outer_bez = _smoothstep(49.2 - aa, 49.2 + aa, dist) * (1.0 - _smoothstep(55.0 - aa, 55.0 + aa, dist))
    w_inwall = _smoothstep(47.4 - aa, 47.4 + aa, dist) * (1.0 - _smoothstep(49.2 - aa, 49.2 + aa, dist))
    w_chan = _smoothstep(32.4 - aa, 32.4 + aa, dist) * (1.0 - _smoothstep(47.4 - aa, 47.4 + aa, dist))
    w_hub_rim = _smoothstep(30.2 - aa, 30.2 + aa, dist) * (1.0 - _smoothstep(32.4 - aa, 32.4 + aa, dist))
    w_core = 1.0 - _smoothstep(30.2 - aa, 30.2 + aa, dist)

    # Outer metallic bezel dome normal (crest at r=52.1) with dual-lobe lighting
    u_ob = np.clip((dist - 52.1) / 2.9, -1.0, 1.0)
    ob_nx = ux * u_ob * 0.85
    ob_ny = uy * u_ob * 0.85
    ob_nz = np.sqrt(np.clip(1.0 - ob_nx * ob_nx - ob_ny * ob_ny, 0.08, 1.0))
    ob_ndotl = np.clip(ob_nx * LIGHT_DIR[0] + ob_ny * LIGHT_DIR[1] + ob_nz * LIGHT_DIR[2], 0.0, 1.0)
    ob_ndoth = np.clip(ob_nx * HALF_DIR[0] + ob_ny * HALF_DIR[1] + ob_nz * HALF_DIR[2], 0.0, 1.0)
    ob_b_ndotl = np.clip(ob_nx * BACK_DIR[0] + ob_ny * BACK_DIR[1] + ob_nz * BACK_DIR[2], 0.0, 1.0)
    ob_b_ndoth = np.clip(ob_nx * BACK_HALF[0] + ob_ny * BACK_HALF[1] + ob_nz * BACK_HALF[2], 0.0, 1.0)
    ob_lum = np.clip(
        26.0 + 94.0 * ob_ndotl + 122.0 * (ob_ndoth ** 11) + 58.0 * ob_b_ndotl + 72.0 * (ob_b_ndoth ** 10),
        0.0,
        235.0,
    )

    # Pure-black inner recess trench (r=47.4..49.2)
    inwall_lum = 3.0 + 4.0 * np.clip(-rad_lit * 0.5 + 0.5, 0.0, 1.0)

    # Inner hub rim metallic bevel (crest at r=31.3) with dual-lobe lighting
    u_hr = np.clip((dist - 31.3) / 1.1, -1.0, 1.0)
    hr_nx = ux * u_hr * 0.82
    hr_ny = uy * u_hr * 0.82
    hr_nz = np.sqrt(np.clip(1.0 - hr_nx * hr_nx - hr_ny * hr_ny, 0.1, 1.0))
    hr_ndotl = np.clip(hr_nx * LIGHT_DIR[0] + hr_ny * LIGHT_DIR[1] + hr_nz * LIGHT_DIR[2], 0.0, 1.0)
    hr_ndoth = np.clip(hr_nx * HALF_DIR[0] + hr_ny * HALF_DIR[1] + hr_nz * HALF_DIR[2], 0.0, 1.0)
    hr_b_ndotl = np.clip(hr_nx * BACK_DIR[0] + hr_ny * BACK_DIR[1] + hr_nz * BACK_DIR[2], 0.0, 1.0)
    hr_b_ndoth = np.clip(hr_nx * BACK_HALF[0] + hr_ny * BACK_HALF[1] + hr_nz * BACK_HALF[2], 0.0, 1.0)
    hr_lum = np.clip(
        24.0 + 82.0 * hr_ndotl + 96.0 * (hr_ndoth ** 10) + 50.0 * hr_b_ndotl + 60.0 * (hr_b_ndoth ** 10),
        0.0,
        205.0,
    )

    # Recessed dark center core (strictly neutral R==G==B)
    core_sh = np.clip(0.55 - 0.35 * (dx / 30.0) - 0.35 * (dy / 30.0), 0.15, 1.0)
    core_lum = 7.0 + 8.0 * (1.0 - core_sh)

    # Directional inner cast shadow across the 12-segment channel
    chan_dist_out = np.clip(47.4 - dist, 0.0, 15.0)
    chan_dist_in = np.clip(dist - 32.4, 0.0, 15.0)
    sh_from_outer = (1.0 - _smoothstep(0.0, 4.6, chan_dist_out)) * np.clip(0.35 + 0.65 * rad_lit, 0.12, 1.0) * 0.42
    sh_from_inner = (1.0 - _smoothstep(0.0, 3.4, chan_dist_in)) * np.clip(0.30 - 0.55 * rad_lit, 0.10, 0.85) * 0.34
    chan_shade = np.clip(1.0 - sh_from_outer - sh_from_inner, 0.54, 1.0)

    for filled in range(13):
        seg_im = Image.new("RGBA", (RS, RS), (8, 10, 8, 255))
        sd = ImageDraw.Draw(seg_im)
        cx_i = cy_i = RS // 2
        r_seg_out = 47.6 * s
        for seg in range(12):
            a0 = -90 + seg * 30 + 2.4
            a1 = -90 + (seg + 1) * 30 - 2.4
            seg_col = (176, 188, 146, 255) if seg < filled else (30, 34, 26, 255)
            sd.pieslice([cx_i - r_seg_out, cy_i - r_seg_out, cx_i + r_seg_out, cy_i + r_seg_out],
                        start=a0, end=a1, fill=seg_col)
        seg_arr = np.array(seg_im, dtype=np.float32)

        chan_r = seg_arr[:, :, 0] * chan_shade
        chan_g = seg_arr[:, :, 1] * chan_shade
        chan_b = seg_arr[:, :, 2] * chan_shade

        neutral_lum = w_outer_bez * ob_lum + w_inwall * inwall_lum + w_hub_rim * hr_lum + w_core * core_lum
        out_r = neutral_lum + w_chan * chan_r
        out_g = neutral_lum + w_chan * chan_g
        out_b = neutral_lum + w_chan * chan_b

        solid_a = 1.0 - _smoothstep(55.0 - aa, 55.0 + aa, dist)
        sh_dir = np.clip(0.60 - 0.48 * rad_lit, 0.22, 1.0)
        sh_a = w_outer_sh * sh_dir * 0.78
        total_a = np.clip(solid_a + sh_a * (1.0 - solid_a), 0.0, 1.0)
        out_r *= solid_a
        out_g *= solid_a
        out_b *= solid_a
        safe_a = np.maximum(total_a, 1e-6)
        out_r = np.where(solid_a > 0.001, out_r / safe_a, 0.0)
        out_g = np.where(solid_a > 0.001, out_g / safe_a, 0.0)
        out_b = np.where(solid_a > 0.001, out_b / safe_a, 0.0)

        out = np.zeros((RS, RS, 4), dtype=np.uint8)
        out[:, :, 0] = np.clip(out_r, 0, 255).astype(np.uint8)
        out[:, :, 1] = np.clip(out_g, 0, 255).astype(np.uint8)
        out[:, :, 2] = np.clip(out_b, 0, 255).astype(np.uint8)
        out[:, :, 3] = np.clip(total_a * 255.0, 0, 255).astype(np.uint8)
        Image.fromarray(out, mode="RGBA").resize((S_ring, S_ring), Image.Resampling.LANCZOS).save(
            os.path.join(bring_dir, f"{filled}.png")
        )


def draw_heart_shape(draw, cx, cy, w, h, color):
    pts = []
    for deg in range(0, 360, 2):
        t = math.radians(deg)
        x = 16 * (math.sin(t) ** 3)
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * (w / 36.0), cy + y * (h / 35.0)))
    draw.polygon(pts, fill=color)


def generate_background():
    """Generate the 480x480 3D tactile World Timer retro LCD background (3-tier resin case, metallic rims, screws)."""
    s = 4
    S = 480 * s

    # 1. 3-Tier Pebbled Polymer Case Architecture (Outer Rim + 360° Trench + Sculpted Shroud + Sunken Dial)
    canvas_arr, shroud_lum = make_resin_plate(S, s=s)
    draw_molded_plastic_bezel(canvas_arr, shroud_lum, s=s)
    yy, xx = np.ogrid[:S, :S]
    r_center_sq = (xx - 240.0 * s) ** 2 + (yy - 240.0 * s) ** 2

    def poly_mask(pts_1x):
        m = Image.new("L", (S, S), 0)
        ImageDraw.Draw(m).polygon([(px * s, py * s) for px, py in pts_1x], fill=255)
        return np.array(m) > 127

    # 2. 4 Recessed 3D Machined Steel Phillips screws seated in sculpted counterbore ears
    for scx, scy, ang in [(59, 120, 22.0), (421, 120, -24.0), (106, 405, 19.0), (374, 405, -21.0)]:
        draw_3d_screw(canvas_arr, scx, scy, r_head_1x=10.0, angle_deg=ang, s=s)

    # 3. 3D Sculpted/Recessed SDF LCD Panels
    # 3a. Upper-Left Weather Panel (84..270, 70..126) sculpted by concentric bezel arc R=204
    weather_base = poly_mask(chamfer_poly(84, 70, 270, 126, 8))
    weather_mask = weather_base & (r_center_sq <= (204.0 * s) ** 2)
    draw_sdf_lcd_panel(canvas_arr, weather_mask, 70, 126, fillet_px=3.0, s=s, glass_sheen=False)

    # 3b. Center Main Clock Panel (44..436, 172..306) with curved glass sheen
    clock_poly = [
        (66, 172), (414, 172),
        (436, 204), (436, 286),
        (422, 306), (58, 306),
        (44, 286), (44, 204),
    ]
    clock_base = poly_mask(clock_poly) & (r_center_sq <= (205.0 * s) ** 2)
    cradle_sq = (xx - 340.0 * s) ** 2 + (yy - 112.0 * s) ** 2
    clock_mask = clock_base & (cradle_sq >= (62.5 * s) ** 2)
    draw_sdf_lcd_panel(canvas_arr, clock_mask, 172, 306, fillet_px=4.5, s=s, glass_sheen=True)

    # 3c. Lower 4-Slot Biometric Panel (48..432, 316..378)
    slot_base = poly_mask(chamfer_poly(48, 316, 432, 378, 8, 8))
    slot_mask = slot_base & (r_center_sq <= (209.0 * s) ** 2)
    draw_sdf_lcd_panel(canvas_arr, slot_mask, 316, 378, fillet_px=4.5, s=s, glass_sheen=False)

    # 3d. Bottom Compact HR Pill (160..320, 389..433)
    hr_m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(hr_m).rounded_rectangle([160 * s, 389 * s, 320 * s, 433 * s], radius=22 * s, fill=255)
    draw_sdf_lcd_panel(canvas_arr, np.array(hr_m) > 127, 389, 433, fillet_px=0.0, s=s, glass_sheen=False)

    # 4. Crisp 3D Vector Overlays (curved embossed title, recessed top/bottom blue arcs + ////, side accents, pointers)
    im = Image.fromarray(canvas_arr, mode="RGBA")
    d = ImageDraw.Draw(im)

    # Curved 3D metallic silver "WORLD TIMER" following top sculpted bridge
    f_wt = load_bold_font(20 * s, prefer_bahn=True, weight=700, width=102)
    draw_curved_text(im, "WORLD TIMER", 240 * s, 240 * s, 206.5 * s, f_wt, char_angle_deg=3.95, embossed=True)

    # Top motif: 2 recessed enamel ice-blue curved arcs flanking 4 dual-facet metallic ticks (////)
    top_r = 193.5 * s
    top_box = [240 * s - top_r, 240 * s - top_r, 240 * s + top_r, 240 * s + top_r]
    top_box_well = [240 * s - top_r - 0.3 * s, 240 * s - top_r - 0.3 * s, 240 * s + top_r + 0.3 * s, 240 * s + top_r + 0.3 * s]
    d.arc(top_box_well, start=-107.7, end=-96.3, fill=(4, 5, 6, 235), width=int(5.6 * s))
    d.arc(top_box_well, start=-83.7, end=-72.3, fill=(4, 5, 6, 235), width=int(5.6 * s))
    d.arc(top_box, start=-107.0, end=-97.0, fill=(72, 168, 238, 255), width=int(3.4 * s))
    d.arc(top_box, start=-83.0, end=-73.0, fill=(72, 168, 238, 255), width=int(3.4 * s))
    top_r_hi = 194.2 * s
    top_box_hi = [240 * s - top_r_hi, 240 * s - top_r_hi, 240 * s + top_r_hi, 240 * s + top_r_hi]
    d.arc(top_box_hi, start=-106.5, end=-97.5, fill=(198, 238, 255, 235), width=int(1.2 * s))
    d.arc(top_box_hi, start=-82.5, end=-73.5, fill=(198, 238, 255, 235), width=int(1.2 * s))

    for i in range(4):
        tx = (225 + i * 8.5) * s
        # Recessed dark slot
        d.polygon([
            (tx + 2.2 * s, 43.8 * s), (tx + 7.2 * s, 43.8 * s),
            (tx + 4.4 * s, 55.2 * s), (tx - 0.6 * s, 55.2 * s),
        ], fill=(4, 5, 6, 235))
        # Lower/right steel facet
        d.polygon([
            (tx + 2.8 * s, 44.5 * s), (tx + 6.2 * s, 44.5 * s),
            (tx + 3.4 * s, 54.5 * s), (tx, 54.5 * s),
        ], fill=(142, 148, 154, 255))
        # Bright upper-left metallic bevel facet
        d.polygon([
            (tx + 2.8 * s, 44.5 * s), (tx + 4.7 * s, 44.5 * s),
            (tx + 1.9 * s, 54.5 * s), (tx, 54.5 * s),
        ], fill=(242, 246, 250, 255))

    # Arc-aligned 6 beveled ice-blue side ticks on left & right (following r=209.5..220.5 inside flank bolsters)
    for yc in (219, 228, 237, 246, 255, 264):
        dy_t = yc - 240
        dx_in = math.sqrt(209.5 * 209.5 - dy_t * dy_t)
        dx_out = math.sqrt(220.5 * 220.5 - dy_t * dy_t)
        y0, y1 = (yc - 2.2) * s, (yc + 2.2) * s
        for x_l, x_r in [((240 - dx_out) * s, (240 - dx_in) * s), ((240 + dx_in) * s, (240 + dx_out) * s)]:
            d.rounded_rectangle([x_l - 1.3 * s, y0 - 1.1 * s, x_r + 1.3 * s, y1 + 1.4 * s],
                                radius=2.1 * s, fill=(4, 5, 6, 238))
            d.rounded_rectangle([x_l, y0, x_r, y1], radius=1.5 * s, fill=(72, 168, 238, 255))
            d.rounded_rectangle([x_l + 0.8 * s, y0 + 0.4 * s, x_r - 0.8 * s, y0 + 1.8 * s],
                                radius=0.8 * s, fill=(198, 238, 255, 235))

    # Bottom recessed enamel ice-blue curved arcs flanking 4 dual-facet metallic slanted ticks (////)
    bot_r = 215.5 * s
    bot_box = [240 * s - bot_r, 240 * s - bot_r, 240 * s + bot_r, 240 * s + bot_r]
    bot_box_well = [240 * s - bot_r - 0.3 * s, 240 * s - bot_r - 0.3 * s, 240 * s + bot_r + 0.3 * s, 240 * s + bot_r + 0.3 * s]
    d.arc(bot_box_well, start=70.8, end=82.2, fill=(4, 5, 6, 235), width=int(5.6 * s))
    d.arc(bot_box_well, start=97.8, end=109.2, fill=(4, 5, 6, 235), width=int(5.6 * s))
    d.arc(bot_box, start=71.5, end=81.5, fill=(72, 168, 238, 255), width=int(3.5 * s))
    d.arc(bot_box, start=98.5, end=108.5, fill=(72, 168, 238, 255), width=int(3.5 * s))
    bot_r_hi = 214.7 * s
    bot_box_hi = [240 * s - bot_r_hi, 240 * s - bot_r_hi, 240 * s + bot_r_hi, 240 * s + bot_r_hi]
    d.arc(bot_box_hi, start=72.0, end=81.0, fill=(198, 238, 255, 235), width=int(1.2 * s))
    d.arc(bot_box_hi, start=99.0, end=108.0, fill=(198, 238, 255, 235), width=int(1.2 * s))

    for i in range(4):
        tx = (224 + i * 9) * s
        # Recessed dark slot
        d.polygon([
            (tx + 2.4 * s, 448.8 * s), (tx + 7.6 * s, 448.8 * s),
            (tx + 4.6 * s, 462.2 * s), (tx - 0.6 * s, 462.2 * s),
        ], fill=(4, 5, 6, 235))
        # Lower/right steel facet
        d.polygon([
            (tx + 3 * s, 449.5 * s), (tx + 6.5 * s, 449.5 * s),
            (tx + 3.5 * s, 461.5 * s), (tx, 461.5 * s),
        ], fill=(142, 148, 154, 255))
        # Bright upper-left metallic bevel facet
        d.polygon([
            (tx + 3 * s, 449.5 * s), (tx + 5.0 * s, 449.5 * s),
            (tx + 2.0 * s, 461.5 * s), (tx, 461.5 * s),
        ], fill=(242, 246, 250, 255))

    # Sharp 3D Metallic Faceted Side Pointers at y=192 seated in recessed dark pockets on lateral flanks
    # Left pointer (x=22..37)
    d.polygon([(21 * s, 187.5 * s), (38.5 * s, 192 * s), (21 * s, 196.5 * s)], fill=(4, 5, 6, 235))
    d.polygon([(22 * s, 192 * s), (37 * s, 192 * s), (22 * s, 195.2 * s)], fill=(120, 126, 132, 255))
    d.polygon([(22 * s, 188.8 * s), (37 * s, 192 * s), (22 * s, 192 * s)], fill=(242, 246, 250, 255))
    # Right pointer (x=458..443)
    d.polygon([(459 * s, 187.5 * s), (441.5 * s, 192 * s), (459 * s, 196.5 * s)], fill=(4, 5, 6, 235))
    d.polygon([(458 * s, 192 * s), (443 * s, 192 * s), (458 * s, 195.2 * s)], fill=(120, 126, 132, 255))
    d.polygon([(458 * s, 188.8 * s), (443 * s, 192 * s), (458 * s, 192 * s)], fill=(242, 246, 250, 255))

    # 5. Baked LCD Ink Elements (dividers, heart, BPM) rendered on a separate layer so they get realistic LCD shadow!
    ink_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    di = ImageDraw.Draw(ink_layer)

    # Date header lines & horizontal divider inside Main Clock
    di.line([(74 * s, 195 * s), (132 * s, 195 * s)], fill=LCD_INK + (255,), width=2 * s)
    di.line([(348 * s, 195 * s), (406 * s, 195 * s)], fill=LCD_INK + (255,), width=2 * s)
    di.line([(50 * s, 213 * s), (430 * s, 213 * s)], fill=LCD_INK + (255,), width=2 * s)

    # Vertical dividers inside 4-Slot Biometric Panel (centers [104, 194, 286, 376])
    for vx in (148, 240, 332):
        di.line([(vx * s, 324 * s), (vx * s, 370 * s)], fill=LCD_INK + (255,), width=2 * s)

    # Bottom Compact Pill is kept clean in bg.png so icon + value + unit are dynamically customizable!

    ink_layer = add_lcd_ink_shadow(ink_layer, dx_px=1.2, dy_px=1.7, shadow_alpha=0.22, blur_px=0.55, s=s)
    im.alpha_composite(ink_layer)

    bg_final = apply_circle_mask(im.resize((480, 480), Image.Resampling.LANCZOS))
    bg_final.save(os.path.join(ASSETS_DIR, "bg.png"))
    return bg_final


def generate_editor_assets(bg_img):
    """Generate clean in-place watchface editor assets for 4 slots, horizontal bar, circular ring, and bottom pill."""
    edir = os.path.join(ASSETS_DIR, "editor")
    ensure_dir(edir)

    mask = bg_img.copy()
    mask.alpha_composite(Image.open(os.path.join(ASSETS_DIR, "bar_labels", "steps.png")).convert("RGBA"), (60, 140))
    mask.alpha_composite(Image.open(os.path.join(ASSETS_DIR, "batt_bar", "4.png")).convert("RGBA"), (132, 140))
    dim_overlay = Image.new("RGBA", (480, 480), (0, 0, 0, 140))
    mask = apply_circle_mask(Image.alpha_composite(mask, dim_overlay))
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

    # Circular selection borders for Upper-Right Ring (118x118 at x=281, y=53)
    rw_ring, rh_ring = 118, 118
    for prefix, border_col, bw in [
        ("select_ring", (134, 192, 230, 255), 3),
        ("unselect_ring", (140, 146, 134, 180), 2),
    ]:
        im = Image.new("RGBA", (rw_ring, rh_ring), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse([2, 2, rw_ring - 3, rh_ring - 3], outline=border_col, width=bw)
        im.save(os.path.join(edir, f"{prefix}.png"))

    # Pill-shaped selection borders for Bottom Metric Pill (168x52 at x=156, y=385)
    pw_pill, ph_pill = 168, 52
    for prefix, border_col, bw in [
        ("select_pill", (134, 192, 230, 255), 3),
        ("unselect_pill", (140, 146, 134, 180), 2),
    ]:
        im = Image.new("RGBA", (pw_pill, ph_pill), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle([1, 1, pw_pill - 2, ph_pill - 2], radius=25, outline=border_col, width=bw)
        im.save(os.path.join(edir, f"{prefix}.png"))

    tips = Image.new("RGBA", (156, 30), (0, 0, 0, 0))
    ImageDraw.Draw(tips).rounded_rectangle([0, 0, 155, 29], radius=10, fill=(236, 240, 228, 248),
                                           outline=ICE_BLUE + (255,), width=2)
    tips.save(os.path.join(edir, "tips.png"))

    f_lbl = load_bold_font(15)
    f_lbl_sm = load_bold_font(13)
    f_val = load_bold_font(25)
    for f_key, f_label, _fsc, _ftc, f_sample in DATA_FIELDS:
        im = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([2, 2, fw - 3, fh - 3], radius=8, fill=LCD_TOP + (255,), outline=LCD_INK + (255,), width=2)
        d.text((fw // 2, 17), f_label, font=f_lbl_sm if len(f_label) >= 5 else f_lbl, fill=LCD_INK_SOFT + (255,), anchor="mm")
        d.text((fw // 2, 42), f_sample, font=f_val, fill=LCD_INK + (255,), anchor="mm")
        im.save(os.path.join(edir, f"field_{f_key}.png"))

    f_blbl = load_bold_font(14)
    for b_key, b_label, _bsc, _btc in BAR_FIELDS:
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

    # Circular Ring edit previews (118x118)
    ring_base_10 = Image.open(os.path.join(ASSETS_DIR, "batt_ring", "10.png")).convert("RGBA")
    ring_base_9 = Image.open(os.path.join(ASSETS_DIR, "batt_ring", "9.png")).convert("RGBA")
    f_r_lbl = load_bold_font(11)
    f_r_val_lg = load_bold_font(22)
    f_r_val_sm = load_bold_font(18)
    for r_key, _r_title, r_short, _rsc, _rtc, r_sample in RING_FIELDS:
        im = (ring_base_10 if r_key == "batt" else ring_base_9).copy()
        d = ImageDraw.Draw(im)
        if r_key == "batt":
            d.text((59, 59), r_sample, font=f_r_val_lg, fill=LCD_TOP + (255,), anchor="mm")
        else:
            d.text((59, 44), r_short, font=f_r_lbl, fill=LCD_TOP + (255,), anchor="mm")
            f_use = f_r_val_sm if len(r_sample) >= 4 else f_r_val_lg
            d.text((59, 64), r_sample, font=f_use, fill=LCD_TOP + (255,), anchor="mm")
        im.save(os.path.join(edir, f"ring_{r_key}.png"))

    # Bottom Metric Pill edit previews (168x52)
    f_p_val_lg = load_bold_font(28)
    f_p_val_sm = load_bold_font(22)
    for p_key, _p_title, _p_unit, _psc, _ptc, p_sample in PILL_FIELDS:
        im = Image.new("RGBA", (pw_pill, ph_pill), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([4, 4, pw_pill - 5, ph_pill - 5], radius=22, fill=LCD_TOP + (255,),
                            outline=LCD_INK + (255,), width=2)
        p_icon = Image.open(os.path.join(ASSETS_DIR, "pill_icons", f"{p_key}.png")).convert("RGBA")
        im.alpha_composite(p_icon, (13, 12))
        p_unit_im = Image.open(os.path.join(ASSETS_DIR, "pill_units", f"{p_key}.png")).convert("RGBA")
        im.alpha_composite(p_unit_im, (106, 14))
        f_use = f_p_val_sm if len(p_sample) >= 4 else f_p_val_lg
        d.text((75, 26), p_sample, font=f_use, fill=LCD_INK + (255,), anchor="mm")
        im.save(os.path.join(edir, f"pill_{p_key}.png"))


def write_glyphs_js(clock_metrics, sprite_metrics):
    all_metrics = {
        "normal": clock_metrics["normal"],
        "aod": clock_metrics["aod"],
        "lcd": sprite_metrics["lcd"],
        "lcd_sm": sprite_metrics["lcd_sm"],
        "hr": sprite_metrics["hr"],
        "batt": sprite_metrics["batt"],
        "batt_sm": sprite_metrics["batt_sm"],
        "date_norm": sprite_metrics["date_norm"],
        "date_aod": sprite_metrics["date_aod"],
        "temp_h": sprite_metrics["temp_h"],
        "hr_h": sprite_metrics["hr_h"],
        "batt_sm_h": sprite_metrics["batt_sm_h"],
    }
    js_lines = [
        "// Auto-generated by scripts/generate_assets.py",
        f"export const GLYPH_METRICS = {json.dumps(all_metrics, indent=2)}",
        "export const DATA_FIELDS = " + json.dumps(
            [{"key": k, "label": l, "labelSc": sc, "labelTc": tc, "sample": s} for k, l, sc, tc, s in DATA_FIELDS],
            indent=2,
        ),
        "export const BAR_FIELDS = " + json.dumps(
            [{"key": k, "label": l, "labelSc": sc, "labelTc": tc} for k, l, sc, tc in BAR_FIELDS],
            indent=2,
        ),
        "export const RING_FIELDS = " + json.dumps(
            [{"key": k, "label": l, "short": sh, "labelSc": sc, "labelTc": tc, "sample": s} for k, l, sh, sc, tc, s in RING_FIELDS],
            indent=2,
        ),
        "export const PILL_FIELDS = " + json.dumps(
            [{"key": k, "label": l, "unit": u, "labelSc": sc, "labelTc": tc, "sample": s} for k, l, u, sc, tc, s in PILL_FIELDS],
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
    """Compose pixel-accurate 480x480 Normal + AOD previews (MON 30 NOV, 24°C CLEAR, 82%, 08:39, HRV 38 / RHR 52 / ENERGY 60 / PAI 215, 64 BPM)."""
    norm = bg_img.copy()

    # Weather capsule: 24°C dead-centered vertically on left (cy=98) + icon & CLEAR stacked on right (cx=232)
    t2 = Image.open(os.path.join(ASSETS_DIR, "data", "temp", "2.png")).convert("RGBA")
    t4 = Image.open(os.path.join(ASSETS_DIR, "data", "temp", "4.png")).convert("RGBA")
    td = Image.open(os.path.join(ASSETS_DIR, "data", "temp", "degc.png")).convert("RGBA")
    ty = round(98 - sprite_metrics["temp_h"] / 2.0)
    total_tw = t2.width + t4.width + td.width + 2
    tx = round(160 - total_tw / 2.0)
    for tim in (t2, t4, td):
        norm.alpha_composite(tim, (tx, ty))
        tx += tim.width + 1
    w_im = Image.open(os.path.join(ASSETS_DIR, "icons", "weather", "3.png")).convert("RGBA")
    norm.alpha_composite(w_im, (214, 75))
    dn = ImageDraw.Draw(norm)
    f_cond = load_bold_font(12)
    dn.text((232, 112), "CLEAR", font=f_cond, fill=LCD_INK_SOFT + (255,), anchor="mm")

    # Progress bar (STEPS 0/7) & Circular Battery ring (10/12 + 82% dead-centered at cy=112)
    blbl = Image.open(os.path.join(ASSETS_DIR, "bar_labels", "steps.png")).convert("RGBA")
    norm.alpha_composite(blbl, (60, 140))
    bbar = Image.open(os.path.join(ASSETS_DIR, "batt_bar", "0.png")).convert("RGBA")
    norm.alpha_composite(bbar, (132, 140))
    bring = Image.open(os.path.join(ASSETS_DIR, "batt_ring", "10.png")).convert("RGBA")
    norm.alpha_composite(bring, (281, 53))

    batt_items = [
        (os.path.join(ASSETS_DIR, "data", "batt", "8.png"), sprite_metrics["batt"]["8"]["w"]),
        (os.path.join(ASSETS_DIR, "data", "batt", "2.png"), sprite_metrics["batt"]["2"]["w"]),
        (os.path.join(ASSETS_DIR, "data", "batt", "pct.png"), sprite_metrics["batt"]["pct"]["w"]),
    ]
    by = round(112 - sprite_metrics["batt"]["8"]["h"] / 2.0)
    for im, px, py in compose_sprite_row(batt_items, 340, by, 1, lambda p: Image.open(p).convert("RGBA")):
        norm.alpha_composite(im, (px, py))

    # Spanish Date (LUN 30 NOV) centered at x=240, y=183
    dm = sprite_metrics["date_norm"]
    date_parts = [
        (os.path.join(ASSETS_DIR, "date_norm", "wd_1.png"), dm["wd"]["1"]["w"], 8),
        (os.path.join(ASSETS_DIR, "date_norm", "d_3.png"), dm["d"]["3"]["w"], 1),
        (os.path.join(ASSETS_DIR, "date_norm", "d_0.png"), dm["d"]["0"]["w"], 8),
        (os.path.join(ASSETS_DIR, "date_norm", "m_11.png"), dm["m"]["11"]["w"], 0),
    ]
    total_dw = sum(w + g for _, w, g in date_parts)
    dx = round(240 - total_dw / 2.0)
    for p, w, g in date_parts:
        norm.alpha_composite(Image.open(p).convert("RGBA"), (dx, 183))
        dx += w + g

    # Main 7-seg 10:09 optically centered at y=220 (Zepp Store official preview time)
    chars = ["1", "0", ":", "0", "9"]
    gap_d, gap_c = 10, 10
    total_w = sum(clock_metrics["normal"][c]["w"] for c in chars) + gap_d * 2 + gap_c * 2
    cx = round((480 - total_w) / 2)
    for i, c in enumerate(chars):
        fn = "colon.png" if c == ":" else f"{c}.png"
        gim = Image.open(os.path.join(ASSETS_DIR, "clock", fn)).convert("RGBA")
        norm.alpha_composite(gim, (cx, 220))
        cx += gim.width + (gap_c if i in (1, 2) else gap_d)

    # 4 Biometric slots (HRV 38, RHR 52, BIO 60, PAI 215)
    slot_centers = [104, 194, 286, 376]
    sample_vals = [("hrv", "38"), ("rhr", "52"), ("bio", "60"), ("pai", "215")]
    for scx, (fkey, val) in zip(slot_centers, sample_vals):
        lbl_im = Image.open(os.path.join(ASSETS_DIR, "labels", f"{fkey}.png")).convert("RGBA")
        norm.alpha_composite(lbl_im, (scx - 38, 322))
        v_items = [
            (os.path.join(ASSETS_DIR, "data", "lcd", f"{ch}.png"), sprite_metrics["lcd"][ch]["w"])
            for ch in val
        ]
        for im, px, py in compose_sprite_row(v_items, scx, 342, 1, lambda p: Image.open(p).convert("RGBA")):
            norm.alpha_composite(im, (px, py))

    # Compact Bottom HR Pill (dynamic icon + 64 + BPM dead-centered at cy=411)
    norm.alpha_composite(Image.open(os.path.join(ASSETS_DIR, "pill_icons", "hr.png")).convert("RGBA"), (169, 397))
    norm.alpha_composite(Image.open(os.path.join(ASSETS_DIR, "pill_units", "hr.png")).convert("RGBA"), (261, 399))
    hr_items = [
        (os.path.join(ASSETS_DIR, "data", "hr", f"{ch}.png"), sprite_metrics["hr"][ch]["w"])
        for ch in "64"
    ]
    hy = round(411 - sprite_metrics["hr_h"] / 2.0)
    for im, px, py in compose_sprite_row(hr_items, 230, hy, 1, lambda p: Image.open(p).convert("RGBA")):
        norm.alpha_composite(im, (px, py))

    cmask = Image.new("L", (480, 480), 0)
    ImageDraw.Draw(cmask).ellipse([0, 0, 479, 479], fill=255)
    norm_circ = Image.new("RGBA", (480, 480), (0, 0, 0, 0))
    norm_circ.paste(norm, (0, 0), cmask)
    norm_circ.save(os.path.join(PREVIEW_DIR, "preview_normal.png"))
    norm_circ.resize((324, 324), Image.Resampling.LANCZOS).save(os.path.join(ASSETS_DIR, "icon.png"))

    # AOD Preview (10:09 + MON 30 NOV, scaled symmetrically from Normal center cy=260 for harmonious transition)
    aod = Image.new("RGBA", (480, 480), (0, 0, 0, 255))
    aod_chars = ["1", "0", ":", "0", "9"]
    gap_d, gap_c = 8, 8
    total_w = sum(clock_metrics["aod"][c]["w"] for c in aod_chars) + gap_d * 2 + gap_c * 2
    cx = round((480 - total_w) / 2)
    for i, c in enumerate(aod_chars):
        fn = "colon.png" if c == ":" else f"{c}.png"
        gim = Image.open(os.path.join(ASSETS_DIR, "clock_aod", fn)).convert("RGBA")
        aod.alpha_composite(gim, (cx, 205))
        cx += gim.width + (gap_c if i in (1, 2) else gap_d)

    adm = sprite_metrics["date_aod"]
    aod_date_parts = [
        (os.path.join(ASSETS_DIR, "date_aod", "wd_1.png"), adm["wd"]["1"]["w"], 10),
        (os.path.join(ASSETS_DIR, "date_aod", "d_3.png"), adm["d"]["3"]["w"], 2),
        (os.path.join(ASSETS_DIR, "date_aod", "d_0.png"), adm["d"]["0"]["w"], 10),
        (os.path.join(ASSETS_DIR, "date_aod", "m_11.png"), adm["m"]["11"]["w"], 0),
    ]
    total_adw = sum(w + g for _, w, g in aod_date_parts)
    adx = round(240 - total_adw / 2.0)
    for p, w, g in aod_date_parts:
        aod.alpha_composite(Image.open(p).convert("RGBA"), (adx, 154))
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
    print("Generating World Timer v1.5.0 clock glyphs...")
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
    print("Done! All v1.5.0 assets ready in:", ASSETS_DIR)


if __name__ == "__main__":
    main()
