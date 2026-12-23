# Amazfit Watchfaces – TR3X series

Custom Zepp OS watchfaces for **480×480 round Amazfit smartwatches** (Zepp OS 3.6+: T-Rex 3 Pro 48mm, T-Rex Ultra 2, T-Rex 3, Balance / 2 / 2 XT / 3 / 3 Ti / Ultra, Cheetah Pro / Kelvin Kiptum / 2 Ultra, Active Max), written in JavaScript (`@zos/ui`, `@zos/sensor`) with assets generated in Python/Pillow.

| Watchface | Folder | Version | Permanent QR |
|---|---|---|---|
| [TR3X Tactical](#tr3x-tactical) | [`wf-tactical-amber`](wf-tactical-amber) | 2.0.0 | [Install](https://apopovsky.github.io/AmazfitWatchfaces/#tactical) |
| [TR3X Minimal](#tr3x-minimal) | [`wf-minimal-grid`](wf-minimal-grid) | 2.0.0 | [Install](https://apopovsky.github.io/AmazfitWatchfaces/#minimal) |
| [TR3X Lavender](#tr3x-lavender) | [`wf-dual-lavender`](wf-dual-lavender) | 2.0.2 | [Install](https://apopovsky.github.io/AmazfitWatchfaces/#lavender) |
| [TR3X World Timer](#tr3x-world-timer) | [`wf-world-timer`](wf-world-timer) | 1.5.4 | [Install](https://apopovsky.github.io/AmazfitWatchfaces/#world-timer) |
| [TR3X Illuminator](#tr3x-illuminator) | [`wf-illuminator`](wf-illuminator) | 1.0.4 | [Install](https://apopovsky.github.io/AmazfitWatchfaces/#illuminator) |
| [TR3X Alpine](#tr3x-alpine) | [`wf-alpine`](wf-alpine) | 1.0.1 | [Install](https://apopovsky.github.io/AmazfitWatchfaces/#alpine) |
| [Tag Carrera](#tag-carrera) | [`wf-tag-carrera`](wf-tag-carrera) | 1.1.0 | [Install](https://apopovsky.github.io/AmazfitWatchfaces/#tag-carrera) |

## How to install (Permanent QR)

> [!TIP]
> **Use the interactive installer page (never expires):** **[apopovsky.github.io/AmazfitWatchfaces](https://apopovsky.github.io/AmazfitWatchfaces/)**
> It lets you pick your watch chip group (**ZPS**: T-Rex 3 / T-Rex 3 Pro 48mm / T-Rex Ultra 2 / Balance 2+ / Cheetah 2 Ultra / Active Max, or **NXP**: Balance 1 / Cheetah Pro) and scan a permanent `zpkd1://` QR code.

1. In the **Zepp app**, enable Developer Mode: *Profile → Settings → About* and tap the Zepp logo 7 times.
2. Go to *Profile → your Amazfit watch → Developer Mode → Scan*.
3. Scan the QR of the watchface you want (the QR codes embedded below target **ZPS** watches; for **NXP** watches like Balance 1 / Cheetah Pro, use the [GitHub Pages installer](https://apopovsky.github.io/AmazfitWatchfaces/)).
4. **iOS users:** Scan the QR live from another screen with your camera instead of importing a screenshot from Photos.

---

## TR3X Tactical

**Available in the Zepp Watch Face Store.** In the Zepp app, go to **Profile → your paired watch → Watch Faces**, select **TR3X Tactical**, and sync it to your watch. Developer Mode isn't needed for the store version; the QR below is an optional developer preview.

Tactical bezel dashboard: 60-tick ring, 10-segment battery arc, HRV / RHR / BioCharge / PAI in two beveled boxes, weather, live heart rate with sparkline.
**Customizable on the watch:** accent color (bezel, battery, boxes, labels) and minutes color.

<img src="docs/tactical_preview.png" width="320" alt="TR3X Tactical preview"> <img src="docs/tactical_qr.png" width="260" alt="TR3X Tactical install QR">

## TR3X Minimal

Clean perimeter, rounded battery capsule, geometric rounded digits and an open 2×2 grid (HRV, RHR, BioCharge, PAI).
**Customizable on the watch:** grid label color and minutes color.

<img src="docs/minimal_preview.png" width="320" alt="TR3X Minimal preview"> <img src="docs/minimal_qr.png" width="260" alt="TR3X Minimal install QR">

## TR3X Lavender

Thin side arcs for steps (left) and calories (right), battery capsule, date, weather with condition text & night status, and two rounded pills. The left pill (HRV | RHR) uses the theme color and the right pill (ENERGY | PAI) uses the minutes color.
**Customizable on the watch:** theme + left pill color, minutes + right pill color, clock solid/outline styles, and 4 biometric data slots.

<img src="docs/lavender_preview.png" width="320" alt="TR3X Lavender preview"> <img src="docs/lavender_qr.png" width="260" alt="TR3X Lavender install QR">

## TR3X World Timer

Retro olive-LCD dashboard with a 3-tier sculpted pebbled resin bezel, machined 3D Phillips screws, dual-lit metallic SDF cavity rims, curved 3D metallic title, weather capsule with condition text & night status, 12-segment circular ring gauge, 7-segment progress bar, 4 biometric slots (`HRV | RHR | ENERGY | PAI`), compact bottom metric pill, and low-OPR white 7-segment AOD.
- **Supported devices (`480×480` round, Zepp OS 3.6+):** Amazfit T-Rex 3 Pro (48mm), T-Rex Ultra 2, T-Rex 3, Balance, Balance 2, Balance 2 XT, Balance 3, Balance 3 Ti, Balance Ultra, Cheetah Pro, Cheetah Pro Kelvin Kiptum, Cheetah 2 Ultra, Active Max.
- **Permanent QR & downloads:** [GitHub Pages](https://apopovsky.github.io/AmazfitWatchfaces/#world-timer) · [AmazfitWatchfaces (T-Rex 3 Pro 48mm)](https://amazfitwatchfaces.com/t-rex/view/20296) · [AmazfitWatchfaces (T-Rex 3)](https://amazfitwatchfaces.com/t-rex/view/20297)
- **Customizable on the watch (7 widgets):**
  - 12-segment circular ring gauge (`BATT`, `ENERGY`, `STEPS`, `KCAL`, `PAI`, `DIST`, `SPO2`, `HR`)
  - 7-segment progress bar (`STEPS`, `KCAL`, `PAI`, `DIST`, `SPO2`, `BATT`)
  - 4 biometric data slots (`HRV`, `RHR`, `ENERGY`, `PAI`, `STEPS`, `KCAL`, `KM`, `SPO2`, `ALT`, `BATT`)
  - Bottom metric pill with dynamic icon, unit & tap shortcut (`HR`, `STEPS`, `KCAL`, `DIST`, `PAI`, `ENERGY`, `HRV`, `RHR`, `SPO2`, `ALT`, `BATT`)

<img src="docs/world_timer_preview.png" width="460" alt="TR3X World Timer preview"> <img src="docs/world_timer_qr.png" width="240" alt="TR3X World Timer install QR">

## TR3X Illuminator

Classic retro digital round layout with ribbed dark faceplate, upper-left weather trapezoid (icon + temperature + night badge + condition text), 2×2 customizable biometric LCD grid, circular 12-segment battery radar dial, sweeping curved lower LCD with 7-segment clock, live heart rate, bold date (`SAT | 28 NOV`), and low-OPR white 7-segment AOD.
**Customizable on the watch:** 4 biometric data slots in the 2×2 grid (`HRV`, `RHR`, `ENERGY`, `PAI`, `STEPS`, `KCAL`, `KM`, `SPO2`, `ALT`, `BATT`).

<img src="docs/illuminator_preview.png" width="460" alt="TR3X Illuminator preview"> <img src="docs/illuminator_qr.png" width="240" alt="TR3X Illuminator install QR">

## TR3X Alpine

High-contrast outdoor expedition digital layout with pure black AMOLED canvas, localized date with accent day highlight (`MON 20 OCT`), low / current / high temperature strip (`°C`/`°F` auto), squarish-rounded **Bai Jamjuree** hero digits with subtle silver sheen, 3 customizable metric columns (default **Sunrise · Altitude · Sunset**), horizontal battery indicator, and ultra-low OPR outlined AOD (`2.8%` on `10:09`, `3.6%` max on `88:88`).
- **Supported devices (`480×480` round, Zepp OS 3.6+):** Amazfit T-Rex 3 Pro (48mm), T-Rex Ultra 2, T-Rex 3, Balance, Balance 2, Balance 2 XT, Balance 3, Balance 3 Ti, Balance Ultra, Cheetah Pro, Cheetah Pro Kelvin Kiptum, Cheetah 2 Ultra, Active Max.
- **Permanent QR:** [GitHub Pages](https://apopovsky.github.io/AmazfitWatchfaces/#alpine)
- **Customizable on the watch:**
  - **Accent color:** Alpine Red (`#E02204`), Signal Orange, Summit Amber, Glacier Cyan, Trail Lime, Pure White.
  - **3 bottom metric slots:** `Sunrise`, `Altitude`, `Sunset`, `Heart Rate`, `Steps`, `Calories`, `Distance`, `HRV`, `Resting HR`, `Energy`, `PAI`, `SpO2`, `Pressure`.

<img src="docs/alpine_preview.png" width="320" alt="TR3X Alpine preview"> <img src="docs/alpine_qr.png" width="260" alt="TR3X Alpine install QR">

## Tag Carrera

Analog Glassbox chronograph watchface rendered at 4× supersampling with radial sunburst dial, domed outer tachymeter flange, 1/5th-second chronograph track, 12 faceted applied metallic indices, full-color shield logo, faceted metallic hands, 3 recessed concentric-azurage subdials, and minimal AOD (pure black + 12 perimeter 5-minute lines + outlined hour/minute hands, `2.50%` OPR).
- **Supported devices (`480×480` round, Zepp OS 3.6+):** Amazfit T-Rex 3 Pro (48mm), T-Rex Ultra 2, T-Rex 3, Balance series, Cheetah Pro / 2 Ultra, Active Max.
- **Customizable on the watch:**
  - **10 Dial Colorways:** `Signature Blue`, `Black Motorsport`, `Teal Green`, `Silver Panda`, `Smoky Purple`, `18K Gold`, `Skipper Regatta`, `Glacier Ice`, `Taupe Sand`, `Porsche Orange`.
  - **2 Configurable Subdials (9h & 3h, defaults `HRV` & `Resting HR`):** `HRV`, `Resting HR`, `Heart Rate`, `BioCharge`, `PAI`, `Steps`, `Calories`, `Distance`, `SpO2`, `Altitude` (with tap-to-open native app shortcuts).
  - **Bottom Battery Subdial (6h):** 21-step metallic chronograph needle + digital `%` readout + tap shortcut.

<img src="docs/tag_carrera_preview.png" width="320" alt="Tag Carrera preview"> <img src="docs/tag_carrera_qr.png" width="260" alt="Tag Carrera install QR">

<img src="docs/tag_carrera_themes.png" width="760" alt="Tag Carrera 10 dial colorways">

---

## Build from source

Requirements: Node.js 18+, [`@zeppos/zeus-cli`](https://docs.zepp.com/docs/guides/tools/cli/), Python 3 + Pillow.

```bash
npm i -g @zeppos/zeus-cli
cd wf-tactical-amber
python scripts/generate_assets.py        # regenerates PNG assets (+ preview in ./preview)
zeus login
zeus build   --target "Amazfit T-Rex 3 Pro (48mm)"
zeus preview --target "Amazfit T-Rex 3 Pro (48mm)"   # prints a fresh install QR
```

> [!TIP]
> If you build under your own Zepp developer account, change `appId` in `app.json` to an ID registered to you.

## Editing on the watch

Long-press the watchface → **Edit**. Each color selector has a caption that tells you which zone it changes.

## Credits & Acknowledgments

Special thanks to the author of [**BSF Dash**](https://www.reddit.com/r/amazfit/comments/1xqjy5j/bsf_dash/) (`u/Ariquitaun`).

While no source code was directly reused (BSF Dash was distributed as compiled QuickJS bytecode binary), analyzing its binary package served as a valuable technical reverse-engineering reference for deciphering undocumented Zepp OS 3.6+ / T-Rex 3 Pro hardware specifications:

### What was learned / referenced from BSF Dash:
* **Target and Manifest specifications (`app.json`)**: Exact device target IDs for the T-Rex 3 / Rocky platform (`10551552`, `10551553`, `10551555`) and the required health data permissions (`data:user.hd.pai`, `calorie`, `step`, etc.).
* **Undocumented Zepp OS APIs & Sensor constants**: IDs for metrics such as `ui.data_type.BIO_CHARGE`, `ui.data_type.HRV`, and `ui.data_type.PAI_WEEKLY`; structure for the undocumented `GRADKIENT_POLYLINE` widget for heart rate sparklines; and valid ranges for `WATCHFACE_EDIT_GROUP` (`type >= 100000`).
* **Outer Arc Geometry**: Clockwise radial sweep angles (`222°..318°` steps, `138°..42°` calories, `-54°..54°` battery) across the 224–226 px radius.
* **Standard iconography mappings**: The 29-state weather mapping for `IMG_LEVEL`.

### What was developed from scratch for the TR3X series:
* **100% of the JavaScript codebase (`watchface/index.js`)**: Clean modular JavaScript built on `@zos/ui` and `@zos/sensor` with full reactive lifecycle handling (`applyLayoutAndColors`, `syncEditOptions`, `WIDGET_DELEGATE.resume_call`) to enable instant hot-switching of styles and color themes without reload bugs.
* **Custom Typography & High-Visibility Digits**: Vector-crafted block digits (108 px tall) with dedicated high-visibility solid dimmed AOD numbers (avoiding unreadable thin hollow outlines), generated via Python/Pillow.
* **Sub-pixel Optical Centering**: Custom dynamic layout engine calculating glyph widths in real-time to center `HH:MM` perfectly regardless of narrow numerals (e.g., `1`).
* **True Neutral AMOLED Colorimetry**: Pure neutral gray palettes (`R === G === B`) designed from scratch to prevent AMOLED blue-tint quantization artifacts.
* **Heart Rate Sparkline Engine**: Custom temporal rolling window parser with moving average smoothing and widget-relative coordinate mapping.

In short, BSF Dash provided the foundational hardware compatibility and API map for the T-Rex 3 Pro, while the visual styling, typography, assets, and runtime JavaScript code were completely designed and implemented from scratch.

## Development & Skill Guide

For detailed technical rules, firmware quirks, lifecycle management (`WIDGET_DELEGATE`), sensor exceptions (RHR), and optical centering learned on this project:
- See the [Technical Development Guide](docs/DEVELOPMENT_GUIDE.md).
- Antigravity / Gemini CLI workspace skill: [zepp-os-watchface](.gemini/skills/zepp-os-watchface/SKILL.md).

## Support

If you find this project useful, consider buying me a coffee!

[![Ko-fi](https://img.shields.io/badge/Ko--fi-Support%20me-FF5E5B?style=for-the-badge&logo=ko-fi&logoColor=white)](https://ko-fi.com/apopovsky)
[![Cafecito](https://img.shields.io/badge/Cafecito-Argentina-00A8E8?style=for-the-badge&logo=buymeacoffee&logoColor=white)](https://cafecito.app/apopovsky)
