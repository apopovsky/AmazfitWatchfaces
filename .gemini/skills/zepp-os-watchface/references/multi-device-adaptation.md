# Multi-Device Watchface Adaptation & Packaging Guide (Zepp OS)

A technical reference for adapting single-target Zepp OS watchfaces (e.g. `480×480` T-Rex 3 Pro builds) across the Amazfit smartwatch lineup while preserving pixel-crisp assets, accurate sprite kerning, and graceful sensor fallbacks.

---

## 1. Amazfit Device Matrix by Adaptation Tier

Device specs, CPU platforms, API levels, and `deviceSource` IDs are stored in Zeus CLI's local registry (`~/.zepp/.zeus_devices`). Refresh it anytime with:

```bash
zeus cache update
```

### Tier 1A — Same Hardware Class (`480×480` Round, API `4.4–5.0`, `ZPS` chip, Altimeter = `true`)
**Effort: Minimal (zero layout or asset changes).** Drop-in compatible with `480×480` Zepp OS 3.6+ watchfaces (`BIO_CHARGE`, `HRV`, `Barometer`, `GRADKIENT_POLYLINE`, `WATCHFACE_EDIT_GROUP`):

| Device | Resolution | Max API | Chip | `deviceSource` IDs |
| :--- | :--- | :---: | :--- | :--- |
| **Amazfit T-Rex 3 Pro (48mm)** | `480×480` | `5.0` | `ZPS` | `10551552, 10551553, 10551555` |
| **Amazfit T-Rex 3** | `480×480` | `5.0` | `ZPS` | `8716544, 8716545, 8716547` |
| **Amazfit Balance 2** | `480×480` | `5.0` | `ZPS` | `9568512, 9568513, 9568515` |
| **Amazfit Balance 2 XT** | `480×480` | `5.0` | `ZPS` | `10486016, 10486017, 10486019` |
| **Amazfit Balance 3** | `480×480` | `5.0` | `ZPS` | `11141376, 11141377, 11141379` |
| **Amazfit Balance 3 Ti** | `480×480` | `5.0` | `ZPS` | `11145472, 11145473, 11145475` |
| **Amazfit Balance Ultra** | `480×480` | `5.0` | `ZPS` | `11075840, 11075841, 11092224, 11092225` |
| **Amazfit T-Rex Ultra 2** | `480×480` | `5.0` | `ZPS` | `10879232, 10879233, 10879235` |
| **Amazfit Cheetah 2 Ultra** | `480×480` | `5.0` | `ZPS` | `9978112, 9978113` |
| **Amazfit Active Max** | `480×480` | `4.4` | `ZPS` | `10813697, 10813699` |

### Tier 1B — Older `480×480` Round (`API 3.7`, `NXP` chip, No Native BioCharge / Altimeter = `false`)
**Effort: Low.** Same `480×480` pixel geometry, but `zpm` emits a separate `.zpk` for `NXP` CPUs and `BIO_CHARGE` / `Barometer` fallbacks are required:

| Device | Resolution | Max API | Chip | `deviceSource` IDs |
| :--- | :--- | :---: | :--- | :--- |
| **Amazfit Balance (1st gen)** | `480×480` | `3.7` | `NXP` | `8519936, 8519937, 8519939` |
| **Amazfit Cheetah Pro** | `480×480` | `3.7` | `NXP` | `8126720, 8126721` |
| **Cheetah Pro Kelvin Kiptum** | `480×480` | `3.7` | `NXP` | `8126727` |

### Tier 2 — `466×466` Round (`97.1%` Scale, 7 px Smaller per Side)
**Effort: Low–Medium.** Requires native `466×466` asset generation + scaled coordinates in JS:

| Group | Device | Resolution | Max API | Chip | `deviceSource` IDs |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **Modern `ZPS`** (altimeter = `true`) | **Amazfit T-Rex 3 Pro (44mm)** | `466×466` | `5.0` | `ZPS` | `10682624, 10682625, 10682627` |
| **Modern `ZPS`** (altimeter = `true`) | **Amazfit Active 3 Premium** | `466×466` | `5.0` | `ZPS` | `10944768, 10944769, 10944771, 10948867` |
| **Modern `ZPS`** (altimeter = `true`) | **Amazfit Cheetah 2 Pro** | `466×466` | `5.0` | `ZPS` | `11010304, 11010305, 11010307` |
| **Modern `ZPS`** (altimeter = `true`) | **Amazfit T-Rex Dual Solar** | `466×466` | `5.0` | `ZPS` | `11403520, 11403521` |
| **Modern `ZPS`** (altimeter = `true`) | **Amazfit Active 2 (Round)** | `466×466` | `4.2` | `ZPS` | `8913155, 8913159, 10092803, 10092807, 10617091` |
| **Modern `ZPS`** (altimeter = `true`) | **Amazfit Active 2 NFC (Round)** | `466×466` | `4.2` | `ZPS` | `8913152, 8913153, 10092800, 10092801` |
| **Older `NXP`** (requires `minVersion: "3.5"`) | **Amazfit GTR 4** | `466×466` | `3.5` | `NXP` | `7930112, 7930113` |
| **Older `NXP`** (requires `minVersion: "3.5"`) | **Amazfit GTR 4 Limited Edition** | `466×466` | `3.5` | `NXP` | `7864577` |

### Tier 3 — Smaller Round (`454×454`, `416×416`, `360×360`)
**Effort: Medium.** Requires native asset generation per width + sensor/widget fallbacks:

| Device | Resolution | Scale vs 480 | Max API | Chip | `deviceSource` IDs |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **Amazfit T-Rex Ultra** | `454×454` | `94.6%` | `3.7` | `NXP` | `6553856, 6553857` |
| **Amazfit Cheetah (Round)** | `454×454` | `94.6%` | `3.7` | `NXP` | `8192256, 8192257` |
| **Amazfit Falcon** | `416×416` | `86.7%` | `3.7` | `NXP` | `414, 415` |
| **Amazfit Active Edge** | `360×360` | `75.0%` | `3.6` | `APOLLO` | `8388864, 8388865` |

> [!WARNING]
> On `360×360` (`75.0%`), dense micro-LCD labels and 7-segment sub-slots can become illegible if merely scaled down proportionally. Verify typography legibility in the simulator before shipping `360×360`.

### Tier 4 — Square / Rectangular (Requires Dedicated Layout Redesign)
**Effort: High.** Circular 60-tick bezels, lateral progress arcs, and sculpted round 3D cases do not fit rectangular screens; build a dedicated square layout module and `assets/s390` (or `assets/s432`) asset set:

| Device | Resolution | Max API | Chip | `deviceSource` IDs |
| :--- | :--- | :---: | :--- | :--- |
| **Amazfit Bip Max** | `432×514` | `4.4` | `ZPS` | `11206915` |
| **Amazfit Bip 6** | `390×450` | `4.2` | `ZPS` | `9765120, 9765121, 10158337` |
| **Amazfit Active 2 (Square)** | `390×450` | `4.2` | `ZPS` | `10223875` |
| **Amazfit Active 2 NFC (Square)** | `390×450` | `4.2` | `ZPS` | `10223872, 10223873` |
| **Amazfit Cheetah (Square)** | `390×450` | `3.7` | `NXP` | `8257793` |
| **Amazfit Active** | `390×450` | `3.6` | `APOLLO` | `8323328, 8323329` |
| **Amazfit GTS 4** | `390×450` | `3.5` | `NXP` | `7995648, 7995649` |
| **Amazfit Bip 5 Unity** | `320×380` | `3.0` | `APOLLO` | `8782081, 8782088` |
| **Amazfit Bip 5 Core** | `320×380` | `3.0` | `APOLLO` | `8782089` |

### Excluded Legacy Tier (API `1.0–2.1`)
Do **not** target with modern `@zos/ui` / `WATCHFACE_EDIT_GROUP` / `HRV` / `BIO_CHARGE` codebases unless rewriting for legacy `hmUI` 1.0/2.0:
- `480×480` (`API 1.0`): GTR 3 Pro, GTR 3 Pro Limited Edition, GTR 4 new
- `454×454` (`API 1.0–2.1`): GTR 3, T-Rex 2
- `416×416` (`API 2.0`): GTR Mini
- `390×450` (`API 1.0`): GTS 3, GTS 4 mini new
- `336×384` (`API 1.0`): GTS 4 Mini
- `320×380` (`API 2.1`): Bip 5
- `194×368` (`API 1.0`): Band 7

---

## 2. Multi-Target `app.json` (v3) & `.zab` Packaging Internals

When building a `configVersion: "v3"` project, `@zeppos/zpm` groups all declared targets by `(targetKey, cpuPlatform, screenResolution)` (e.g. `r480-ZPS-480x480`, `r480-NXP-480x480`, `r466-ZPS-466x466`) and packs one `.zpk` per group into a single `.zab` archive with a unified `manifest.json`.
* **Zepp Store**: Upload that single `.zab` in Zepp Console; the portal automatically registers every included device, while watches only download their matching `.zpk`.
* **Asset & code mapping**: Each `<targetKey>` under `targets` resolves its images from `assets/<targetKey>/` and can optionally point `module.watchface.path` to a shape-specific entry point (e.g. `watchface/square/index` for Tier 4).

### Strategy A — Screen Qualifiers (`st` / `sr`)
Automatically includes all devices matching the screen shape, width, and `runtime.apiVersion.minVersion` (including newly released devices after `zeus cache update`):

```json
"targets": {
  "r480": {
    "module": {
      "watchface": { "path": "watchface/index", "main": 1, "editable": 1, "lockscreen": 1 }
    },
    "platforms": [{ "st": "r", "sr": "w480" }],
    "designWidth": 480
  },
  "r466": {
    "module": {
      "watchface": { "path": "watchface/index", "main": 1, "editable": 1, "lockscreen": 1 }
    },
    "platforms": [{ "st": "r", "sr": "w466" }],
    "designWidth": 466
  }
}
```

### Strategy B — Explicit `deviceSource` Lists
Use explicit `deviceSource` entries when you need strict control (for example, shipping Tier 1A + Tier 2 `ZPS` models with native `BIO_CHARGE` and altimeter while excluding older `NXP` hardware):

```json
"targets": {
  "r480": {
    "module": {
      "watchface": { "path": "watchface/index", "main": 1, "editable": 1, "lockscreen": 1 }
    },
    "platforms": [
      { "name": "Rocky", "deviceSource": 10551552 },
      { "name": "RockyWN", "deviceSource": 10551553 },
      { "name": "RockyW", "deviceSource": 10551555 },
      { "name": "Matterhorn", "deviceSource": 8716544 },
      { "name": "MatterhornW", "deviceSource": 8716545 },
      { "name": "MatterhornWN", "deviceSource": 8716547 }
    ],
    "designWidth": 480
  }
}
```

### Multi-Target Build & Preview Commands
```bash
# Build a single .zab containing ALL targets declared in app.json (for Zepp Store)
zeus build

# Build for a specific subset of devices
zeus build --select --target "Amazfit T-Rex 3 Pro (48mm),Amazfit T-Rex 3,Amazfit Balance 2"

# Generate a single QR covering multiple selected devices
zeus preview --select --target "Amazfit T-Rex 3 Pro (48mm),Amazfit T-Rex 3 Pro (44mm)"
```

---

## 3. Critical `@zeppos/zpm` Auto-Resize vs `px()` Rounding Trap

> [!CAUTION]
> Relying on `zpm`'s automatic PNG resizing (`designWidth: 480` on a `466` or `454` target) alongside `px()` or pre-computed `GLYPH_METRICS` causes 1–2 px sprite clipping, kerning seams, and blurry 1 px bezels.

How `@zeppos/zpm` behaves internally during compilation:
1. **Image auto-resize (`resizeImgBatch`)**: Only runs for qualifier targets (`st`/`sr`/`cp`/`dw`) when `targetWidth !== designWidth`. It scales every PNG using Sharp (`kernel: 'cubic'`) with **`Math.floor(width * ratio)`** (`ratio = targetWidth / designWidth`).
2. **Compile-time `px()` (`setMetricsValue`)**: Only rewrites **numeric literals** inside `px(123)` calls using **`Math.ceil(val * targetWidth / designWidth)`**. Dynamic variables, expressions, and imported objects like `GLYPH_METRICS` are **not** transformed by `px()`.
3. **Resulting mismatch**: On a `466×466` watch with `designWidth: 480`, a `66 px` digit sprite shrinks to `floor(66 * 466 / 480) = 64 px`, while `px(66)` yields `ceil(...) = 65 px` and unscaled `GLYPH_METRICS` stays `66 px`. Dynamic sprite layout (`layoutSpriteSeq`) then clips or leaves gaps, and cubic resampling softens crisp 1 px LCD lines.

### Recommended Native-Resolution Architecture (for Tier 2 / Tier 3)
1. **Parameterize the Python asset generator (`scripts/generate_assets.py`)**:
   * Accept `--size 480|466|454` (outputting to `assets/r480/`, `assets/r466/`, `assets/r454/`).
   * Keep internal 4× supersampling (`s = 4`) and downsample cleanly to the exact target canvas size (`466×466`, `454×454`, etc.) instead of downsampling to 480 and letting Sharp re-scale afterwards.
   * Export exact measured sprite dimensions per target width in `watchface/glyphs.js` (e.g., `GLYPH_METRICS_BY_WIDTH[466]`).
2. **Match `designWidth` to native target width**:
   * Set `"designWidth": 480` for `r480`, `"designWidth": 466` for `r466`, `"designWidth": 454` for `r454`.
   * Because `designWidth === targetWidth`, `zpm` skips destructive batch resizing and preserves native pixel crispness.
3. **Scale JS coordinates from runtime screen width**:
   * Read `getDeviceInfo().width` from `@zos/device` (falling back to `480`) and replace all hardcoded `480`, `240`, `SPARK_BOX`, `slotCenters`, and `text_size` constants with a deterministic scale helper `const S = (v) => Math.round((v * SCREEN_W) / 480)` (or per-width layout tables).

---

## 4. Sensor & API Graceful Degradation Checklist

When expanding beyond `T-Rex 3 Pro (48mm)` / `Balance 2` (especially to `API 3.5–3.7` `NXP` models), guard every hardware- or OS-specific capability:

1. **`BIO_CHARGE` and `HRV`**:
   * Always look up via `resolveDataType('BIO_CHARGE')` / `resolveDataType('HRV')`.
   * On older `API 3.5–3.7` watches lacking `BIO_CHARGE` (e.g., Balance 1, Cheetah Pro, GTR 4, T-Rex Ultra), display `--` or fall back to an available metric (`READINESS`, `STEPS`, or `PAI`), and pick a safe default slot index in editable watchfaces when `BIO_CHARGE` is `undefined`.
2. **`Barometer` (`ALT`)**:
   * Instantiate via `safeCreateSensor(sensor.Barometer)` and guard `getAltitude()` / `getAirPressure()` return values with `typeof val === 'number' && Number.isFinite(val)` on watches where `altimeter` is unsupported.
3. **`GRADKIENT_POLYLINE` (HR Sparkline)**:
   * Guard creation with `if (W.GRADKIENT_POLYLINE)` so firmwares without this undocumented widget do not throw in `build()`.
4. **`runtime.apiVersion.minVersion`**:
   * Keep `"minVersion": "3.6"` for modern round targets (`Tier 1A`, `Tier 1B`, `Tier 2 ZPS`, `Tier 3`).
   * Only lower `"minVersion"` to `"3.5"` when explicitly targeting **Amazfit GTR 4 / GTS 4**.

---

## 5. Preview Icon (`icon.png`), Branding & Simulator Verification

* **Generate `icon.png` at `324×324` (or `480×480`)**: `@zeppos/zpm` resizes `app.icon` to each target's `previewSize` (`324×324` on `480×480` watches). Never leave `icon.png` at `100×100`, or `zpm` will upscale it blurrily for the watchface picker.
* **Model-agnostic branding**: Avoid baking model-specific strings (`"TR3X"`, `"T-Rex 3 Pro 48mm"`) into `bg.png` faceplate art or multi-target `app.json` descriptions.
* **Verify unowned resolutions in Zepp OS Simulator**: Test `466×466`, `454×454`, and `390×450` builds in the simulator to verify:
  * Outer bezel / tick-ring margins are not clipped by the circular mask.
  * The top system notification/status zone (`x: center, y: 18..44` scaled) stays unobstructed.
  * On-watch editor tooltips (`tips_x`, `tips_y`, `tips_width`) stay fully inside the screen bounds on smaller widths.

---

## 6. Phased Adaptation Playbook

1. **Phase 1 — Quick Win (Tier 1A `480×480` ZPS, 10 watches, near-zero risk)**:
   * Add the 9 Tier 1A `480×480` devices to `app.json`.
   * Ensure `icon.png` is `324×324` (or `480×480`) and remove model-specific branding from `bg.png` / descriptions.
   * Run `zeus build` to generate a unified multi-device `.zab`.
2. **Phase 2 — Multi-Resolution Round (Tier 2 `466×466` + optional Tier 1B / Tier 3)**:
   * Parameterize `scripts/generate_assets.py` by target width (`--size`) to emit `assets/r480`, `assets/r466`, etc., with exact `GLYPH_METRICS`.
   * Replace hardcoded `480`/`240` coordinates in `watchface/index.js` with scaled helpers (`getDeviceInfo().width`) and add sensor/widget fallbacks (`BIO_CHARGE`, `Barometer`, `GRADKIENT_POLYLINE`).
   * Verify on Zepp OS Simulator and test QR preview (`zeus preview --select --target "..."`).
3. **Phase 3 — Square / Rectangular (Tier 4 `390×450` / `432×514`)**:
   * Only for designs suited to rectangular screens; add a dedicated square layout module (`watchface/square/index.js`) and `assets/s390` generator target.
