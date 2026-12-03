# Procedural 3D Realism Pipeline for Zepp OS Watchfaces

Because Zepp OS watchfaces render pre-baked PNG assets (`bg.png` + dynamic sprite sheets), you can achieve a realistic, tactile 3D look at full 60 FPS using **Python + Pillow + NumPy + SciPy** at **4× supersampling** (`s = 4`, downsampled via `LANCZOS`), with zero runtime shader overhead.

---

## 1. Consistent Global Light Source

Define a single directional light vector (typically top-left, slightly forward) and Blinn-Phong half vector used across every procedural element (resin, bevels, screws, sub-dials, and cast shadows):

```python
import numpy as np

_L_RAW = np.array([-0.55, -0.72, 0.42], dtype=np.float32)
LIGHT_DIR = _L_RAW / np.linalg.norm(_L_RAW)
_H_RAW = LIGHT_DIR + np.array([0.0, 0.0, 1.0], dtype=np.float32)
HALF_DIR = _H_RAW / np.linalg.norm(_H_RAW)
```

---

## 2. RGB565-Safe Textured Matte Resin Faceplate

Replacing flat `#000000` with a subtle pebbled polymer texture dramatically increases realism while keeping AMOLED power low:

1. **Multi-scale bump noise**: Combine two Gaussian-filtered random grids (generated at `S // 4` and `S // 2`, bilinearly upscaled to `S`) so the pebble grain stays crisp after 4× Lanczos downsampling.
2. **Micro-normal shading**: Compute `gy, gx = np.gradient(bump)`, build unit normals `(-gx * k, -gy * k, 1)`, and shade with `ndotl` + tight specular `(ndoth ** 18)`.
3. **Neutral grays for RGB565**: Keep `R = G = B` in the dark range (`4..52`) so 16-bit RGB565 quantization on the watch never introduces green/magenta tints.
4. **Physical bezel integration**: On watches with a physical bezel (e.g., Amazfit T-Rex 3 Pro), **omit thick painted outer metallic bezels** to preserve usable LCD area; instead apply a soft outer radial vignette (`r = 0.86..0.99`) so the textured resin blends seamlessly into the watch frame.

---

## 3. SDF-Sculpted 3D Recessed LCD Cavities

When building shaped LCD panels from boolean masks (`scipy.ndimage.distance_transform_edt`), you already have the exact signed distance field `sdf` (negative inside, positive outside):

1. **Surface normals from SDF**: Compute `gy, gx = np.gradient(sdf)` and normalize `(nx, ny)` for directional bevel shading.
2. **Zone stack (from outside in)**:
   - **Outer drop shadow onto resin** (`sdf` in `3.0..9.5 px`): stronger on bottom-right edges (`ndotl_2d < 0`).
   - **Raised metallic/gunmetal outer lip** (`sdf` in `1.5..3.6 px`): domed ridge profile shaded with Blinn-Phong specular (`ndoth ** 12`).
   - **Dark separation trench** (`sdf` in `0.5..1.5 px`).
   - **Recessed inner wall** (`sdf` in `-1.8..0.5 px`): inward normal `(-nx, -ny)` catches subtle light on the bottom-right inner wall.
   - **Sunken olive LCD surface** (`sdf <= -1.8 px`).
3. **Directional inner cast shadow**: Shift the interior cavity mask `(sdf <= -1.8)` down-right along the light direction (`dx ≈ +3.6 px, dy ≈ +4.6 px`), blur with `gaussian_filter(sigma = 2.1 * s)`, and darken the shadowed LCD edge by `~30–35%` plus a tight ambient occlusion rim (`~16%`).
4. **Anti-banding polarizer micro-grain**: Add subtle low-amplitude grain (`±2` luminance) to the LCD gradient to emulate a physical reflective backing and prevent RGB565 color banding.
5. **Optional curved glass specular sheen**: Add a soft diagonal highlight + top-left corner glint on the main LCD cavity, keeping peak opacity moderate (`≤ 0.54`) so date/clock legibility is never impaired.

---

## 4. Authentic LCD Ink Depth & Aligned Ghost Segments

* **LCD backing drop-shadow (`add_lcd_ink_shadow`)**: Real reflective LCDs cast a faint shadow from the liquid crystal layer onto the metallic reflector behind it. Shift every dark LCD glyph/icon/divider alpha channel by `dx ≈ 1.1–1.6 px, dy ≈ 1.5–2.2 px`, blur (`sigma ≈ 0.45–0.65 px`), and composite at `alpha ≈ 0.18–0.24` behind the foreground ink at 4× supersampling.
* **Ghost 7-segment digits (`88:88`)**:
  * **Never bake static `88:88` ghost segments into `bg.png`** if the clock uses dynamic optical kerning (`1` narrower than `8`), as active digits will misalign with the static ghost cells.
  * Instead, render faint inactive segments (`rgba = (24, 32, 18, 16..20)`, ~6–8% opacity) **inside each normal-mode clock digit PNG (`clock/0..9.png`)** using a **uniform full-cell width** (including `1`, with active `b, c` on the right and faint ghost `a, f, g, e, d` on the left).
  * Keep `clock_aod/` completely ghost-free and pure neutral `AOD_WHITE` for low OPR and maximum sunlight/ambient clarity.

---

## 5. 3D Screws, Sub-dials & Iterative Visual Verification

* **Recessed 3D Phillips screws**: Place in open resin corners clear of all panels and touch targets (`r_head ≈ 8–10 px`). Combine a recessed dark circular socket (with bottom-right catch-light), spherical dome metallic normal shading, and a dark `+` cross slot with a subtle bright lip on its bottom-right groove wall.
* **3D circular sub-dials (`batt_ring/0..12.png`)**: Pre-compute the brushed metallic outer bezel dome, inner hub rim, recessed dark core, and directional channel cast shadows once in NumPy, then composite each of the 13 filled wedge states.
* **Clean visual verification loop**: After every asset generation pass, inspect `preview/preview_normal.png` via `read_file` to catch subtle overlaps (e.g., curved accent arcs grazing SDF bevels, screw clearance, ghost segment opacity, and glass sheen contrast) before running `zeus build` / `zeus preview`.
