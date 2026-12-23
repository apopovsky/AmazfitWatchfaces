#!/usr/bin/env python3
"""
Extract ZPS & NXP .zpk packages from compiled .zab bundles, patch
device.zip/app.json packageInfo.mode -> "preview" (required by Zepp App v10.8+),
generate permanent zpkd1:// QR PNGs, and render docs/index.html for GitHub Pages.
"""

from __future__ import annotations

import glob
import html
import io
import json
import os
import shutil
import zipfile
from pathlib import Path

import qrcode

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
PKG_DIR = DOCS / "packages"
QR_DIR = DOCS / "qr"
PAGES_HOST = "apopovsky.github.io/AmazfitWatchfaces"

WATCHFACES = [
    {
        "slug": "world-timer",
        "folder": "wf-world-timer",
        "name": "TR3X World Timer",
        "preview": "world_timer_preview.png",
        "legacy_qr": "world_timer_qr.png",
        "tagline": "Retro olive-LCD tactical dashboard with 3D resin bezel, 7 customizable widgets, weather capsule & white 7-segment AOD.",
        "awf": [
            ("T-Rex 3 Pro 48mm", "https://amazfitwatchfaces.com/t-rex/view/20296"),
            ("T-Rex 3", "https://amazfitwatchfaces.com/t-rex/view/20297"),
        ],
    },
    {
        "slug": "tag-carrera",
        "folder": "wf-tag-carrera",
        "name": "Tag Carrera",
        "preview": "tag_carrera_preview.png",
        "legacy_qr": "tag_carrera_qr.png",
        "tagline": "Analog Glassbox chronograph with 10 dial colorways, faceted metallic hands, 2 customizable biometric subdials & 2.5% OPR AOD.",
        "awf": [
            ("T-Rex 3 Pro 48mm", "https://amazfitwatchfaces.com/t-rex/view/20290"),
            ("T-Rex 3", "https://amazfitwatchfaces.com/t-rex/view/20291"),
        ],
    },
    {
        "slug": "tactical",
        "folder": "wf-tactical-amber",
        "name": "TR3X Tactical",
        "preview": "tactical_preview.png",
        "legacy_qr": "tactical_qr.png",
        "tagline": "60-tick bezel ring, 10-segment battery arc, chamfered boxes, 7-zone editor, weather & live HR sparkline. Also in Zepp Store.",
        "awf": [
            ("T-Rex 3 Pro 48mm", "https://amazfitwatchfaces.com/t-rex/view/20292"),
            ("T-Rex 3", "https://amazfitwatchfaces.com/t-rex/view/20293"),
        ],
    },
    {
        "slug": "lavender",
        "folder": "wf-dual-lavender",
        "name": "TR3X Lavender",
        "preview": "lavender_preview.png",
        "legacy_qr": "lavender_qr.png",
        "tagline": "Thin side arcs for steps & calories, weather with night status, 3 customizable color zones, 4 biometric slots & Solid/Outline clock.",
        "awf": [
            ("T-Rex 3 Pro 48mm", "https://amazfitwatchfaces.com/t-rex/view/20294"),
            ("T-Rex 3", "https://amazfitwatchfaces.com/t-rex/view/20295"),
        ],
    },
    {
        "slug": "illuminator",
        "folder": "wf-illuminator",
        "name": "TR3X Illuminator",
        "preview": "illuminator_preview.png",
        "legacy_qr": "illuminator_qr.png",
        "tagline": "Ribbed dark faceplate, weather trapezoid, 2x2 customizable biometric LCD grid, 12-segment battery radar dial & curved 7-segment clock.",
        "awf": [],
    },
    {
        "slug": "alpine",
        "folder": "wf-alpine",
        "name": "TR3X Alpine",
        "preview": "alpine_preview.png",
        "legacy_qr": "alpine_qr.png",
        "tagline": "High-contrast outdoor expedition layout with low/current/high temperature strip, 6 accent colors, 3 metric columns & 2.8% OPR AOD.",
        "awf": [],
    },
    {
        "slug": "minimal",
        "folder": "wf-minimal-grid",
        "name": "TR3X Minimal",
        "preview": "minimal_preview.png",
        "legacy_qr": "minimal_qr.png",
        "tagline": "Clean perimeter, rounded battery capsule, geometric digits, customizable color zones & open 2x2 biometric grid.",
        "awf": [],
    },
]


def patch_zpk_to_preview(zpk_bytes: bytes) -> bytes:
    """Repack a .zpk with device.zip/app.json packageInfo.mode patched to 'preview'."""
    out_zpk_buf = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(zpk_bytes), "r") as zin, zipfile.ZipFile(
        out_zpk_buf, "w", compression=zipfile.ZIP_DEFLATED
    ) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "device.zip":
                dev_out_buf = io.BytesIO()
                with zipfile.ZipFile(io.BytesIO(data), "r") as din, zipfile.ZipFile(
                    dev_out_buf, "w", compression=zipfile.ZIP_DEFLATED
                ) as dout:
                    for ditem in din.infolist():
                        ddata = din.read(ditem.filename)
                        if ditem.filename == "app.json":
                            aj = json.loads(ddata.decode("utf-8"))
                            pkg_info = aj.setdefault("packageInfo", {})
                            pkg_info["mode"] = "preview"
                            ddata = json.dumps(aj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                        dout.writestr(ditem, ddata)
                data = dev_out_buf.getvalue()
            zout.writestr(item, data)
    return out_zpk_buf.getvalue()


def make_qr_png(payload: str, out_path: Path) -> None:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=4,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    img.save(out_path, format="PNG", optimize=True)


def build_packages() -> list[dict]:
    PKG_DIR.mkdir(parents=True, exist_ok=True)
    QR_DIR.mkdir(parents=True, exist_ok=True)

    results = []
    for wf in WATCHFACES:
        folder = ROOT / wf["folder"]
        with open(folder / "app.json", encoding="utf-8") as fp:
            app_json = json.load(fp)
        version = app_json["app"]["version"]["name"]

        zabs = sorted(glob.glob(str(folder / "dist" / "*.zab")))
        if not zabs:
            raise FileNotFoundError(f"No .zab found in {folder / 'dist'}")
        zab_path = Path(zabs[-1])

        with zipfile.ZipFile(zab_path, "r") as zf:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            zpks = manifest.get("zpks", [])
            if not zpks:
                raise ValueError(f"No zpks in {zab_path}")

            # Sort by platform count descending: ZPS has ~29 platforms, NXP has ~5-6
            zpks_sorted = sorted(zpks, key=lambda x: len(x.get("platforms", [])), reverse=True)
            zps_entry = zpks_sorted[0]
            nxp_entry = zpks_sorted[1] if len(zpks_sorted) > 1 else None

            zps_patched = patch_zpk_to_preview(zf.read(zps_entry["name"]))
            zps_file = PKG_DIR / f"{wf['slug']}-zps.zpk"
            zps_file.write_bytes(zps_patched)

            zps_url = f"zpkd1://{PAGES_HOST}/packages/{wf['slug']}-zps.zpk"
            zps_qr_path = QR_DIR / f"{wf['slug']}-zps.png"
            make_qr_png(zps_url, zps_qr_path)

            # Keep legacy docs/<slug>_qr.png updated with permanent ZPS QR
            if wf.get("legacy_qr"):
                shutil.copy2(zps_qr_path, DOCS / wf["legacy_qr"])

            nxp_url = None
            nxp_qr_rel = None
            if nxp_entry:
                nxp_patched = patch_zpk_to_preview(zf.read(nxp_entry["name"]))
                nxp_file = PKG_DIR / f"{wf['slug']}-nxp.zpk"
                nxp_file.write_bytes(nxp_patched)
                nxp_url = f"zpkd1://{PAGES_HOST}/packages/{wf['slug']}-nxp.zpk"
                nxp_qr_path = QR_DIR / f"{wf['slug']}-nxp.png"
                make_qr_png(nxp_url, nxp_qr_path)
                nxp_qr_rel = f"qr/{wf['slug']}-nxp.png"

        print(
            f"[OK] {wf['name']} v{version}: "
            f"ZPS ({len(zps_entry.get('platforms', []))} plats, {zps_file.stat().st_size // 1024} KB)"
            + (
                f", NXP ({len(nxp_entry.get('platforms', []))} plats, {nxp_file.stat().st_size // 1024} KB)"
                if nxp_entry
                else ""
            )
        )

        results.append(
            {
                **wf,
                "version": version,
                "zps_url": zps_url,
                "zps_qr": f"qr/{wf['slug']}-zps.png",
                "zps_https": f"packages/{wf['slug']}-zps.zpk",
                "nxp_url": nxp_url,
                "nxp_qr": nxp_qr_rel,
                "nxp_https": f"packages/{wf['slug']}-nxp.zpk" if nxp_entry else None,
            }
        )
    return results


def render_html(items: list[dict]) -> str:
    cards_html = []
    for item in items:
        slug = html.escape(item["slug"])
        name = html.escape(item["name"])
        ver = html.escape(item["version"])
        tagline = html.escape(item["tagline"])
        preview = html.escape(item["preview"])
        zps_qr = html.escape(item["zps_qr"])
        nxp_qr = html.escape(item["nxp_qr"] or item["zps_qr"])
        zps_url = html.escape(item["zps_url"])
        nxp_url = html.escape(item["nxp_url"] or item["zps_url"])
        zps_dl = html.escape(item["zps_https"])
        nxp_dl = html.escape(item["nxp_https"] or item["zps_https"])
        folder_url = f"https://github.com/apopovsky/AmazfitWatchfaces/tree/main/{html.escape(item['folder'])}"

        awf_links = ""
        if item["awf"]:
            links = " · ".join(
                f'<a href="{html.escape(u)}" target="_blank" rel="noopener">{html.escape(lbl)}</a>'
                for lbl, u in item["awf"]
            )
            awf_links = f'<p class="meta-links">AmazfitWatchfaces: {links}</p>'

        cards_html.append(
            f"""      <article class="card" id="{slug}">
        <div class="card-head">
          <h2><a href="#{slug}">{name}</a></h2>
          <span class="badge">v{ver}</span>
        </div>
        <p class="tagline">{tagline}</p>
        <div class="media-row">
          <div class="preview-wrap">
            <img src="{preview}" alt="{name} preview" loading="lazy">
          </div>
          <div class="qr-wrap">
            <img class="qr-img" src="{zps_qr}" data-zps="{zps_qr}" data-nxp="{nxp_qr}" alt="{name} permanent install QR" width="200" height="200" loading="lazy">
            <span class="qr-arch-label">ZPS (T-Rex 3 / Balance 2+)</span>
          </div>
        </div>
        <div class="actions">
          <button type="button" class="btn-copy" data-zps="{zps_url}" data-nxp="{nxp_url}">Copy zpkd1:// link</button>
          <a class="btn-link dl-link" href="{zps_dl}" data-zps="{zps_dl}" data-nxp="{nxp_dl}" download>Download .zpk</a>
          <a class="btn-link" href="{folder_url}" target="_blank" rel="noopener">Source</a>
        </div>
        {awf_links}
      </article>"""
        )

    cards_joined = "\n".join(cards_html)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <title>Amazfit Watchfaces – Permanent QR Installer (TR3X Series)</title>
  <style>
    :root {{
      --bg-light: #f6f7f9;
      --bg-dark: #0e1116;
      --surface-light: #ffffff;
      --surface-dark: #161b22;
      --border-light: #d8dee4;
      --border-dark: #2c3440;
      --text-light: #1b222c;
      --text-dark: #e6edf3;
      --muted-light: #57606a;
      --muted-dark: #8b949e;
      --accent-light: #0969da;
      --accent-dark: #58a6ff;
      --accent-bg-light: #ddf4ff;
      --accent-bg-dark: #132a46;

      --bg: var(--bg-light);
      --surface: var(--surface-light);
      --border: var(--border-light);
      --text: var(--text-light);
      --muted: var(--muted-light);
      --accent: var(--accent-light);
      --accent-bg: var(--accent-bg-light);

      color-scheme: light dark;
    }}
    @media (prefers-color-scheme: dark) {{
      :root {{
        --bg: var(--bg-dark);
        --surface: var(--surface-dark);
        --border: var(--border-dark);
        --text: var(--text-dark);
        --muted: var(--muted-dark);
        --accent: var(--accent-dark);
        --accent-bg: var(--accent-bg-dark);
      }}
    }}
    @supports (color: light-dark(white, black)) {{
      :root {{
        --bg: light-dark(var(--bg-light), var(--bg-dark));
        --surface: light-dark(var(--surface-light), var(--surface-dark));
        --border: light-dark(var(--border-light), var(--border-dark));
        --text: light-dark(var(--text-light), var(--text-dark));
        --muted: light-dark(var(--muted-light), var(--muted-dark));
        --accent: light-dark(var(--accent-light), var(--accent-dark));
        --accent-bg: light-dark(var(--accent-bg-light), var(--accent-bg-dark));
      }}
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    .wrap {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 24px 16px 56px;
    }}
    header {{
      margin-bottom: 24px;
    }}
    h1 {{
      margin: 0 0 8px;
      font-size: clamp(1.6rem, 3vw, 2.2rem);
      letter-spacing: -0.02em;
    }}
    .subtitle {{
      margin: 0;
      color: var(--muted);
      max-width: 760px;
    }}
    .panel {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 18px 20px;
      margin-bottom: 20px;
    }}
    .steps {{
      margin: 8px 0 0;
      padding-left: 20px;
    }}
    .steps li {{ margin: 4px 0; }}
    .tip {{
      margin: 12px 0 0;
      padding: 10px 12px;
      border-radius: 10px;
      background: var(--accent-bg);
      font-size: 0.92rem;
    }}
    .arch-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      margin-top: 12px;
    }}
    .arch-btn {{
      flex: 1 1 260px;
      text-align: left;
      padding: 12px 14px;
      border-radius: 12px;
      border: 2px solid var(--border);
      background: var(--surface);
      color: var(--text);
      cursor: pointer;
      transition: border-color 0.15s ease, background-color 0.15s ease;
    }}
    .arch-btn strong {{ display: block; font-size: 0.98rem; }}
    .arch-btn span {{ display: block; font-size: 0.84rem; color: var(--muted); margin-top: 2px; }}
    .arch-btn[aria-pressed="true"] {{
      border-color: var(--accent);
      background: var(--accent-bg);
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
      gap: 18px;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 18px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      scroll-margin-top: 20px;
    }}
    .card:target {{
      border-color: var(--accent);
      box-shadow: 0 0 0 2px var(--accent);
    }}
    .card-head {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px;
    }}
    .card-head h2 {{
      margin: 0;
      font-size: 1.25rem;
    }}
    .card-head h2 a {{
      color: inherit;
      text-decoration: none;
    }}
    .card-head h2 a:hover {{ text-decoration: underline; }}
    .badge {{
      font-size: 0.8rem;
      font-weight: 600;
      padding: 2px 9px;
      border-radius: 999px;
      border: 1px solid var(--border);
      color: var(--muted);
    }}
    .tagline {{
      margin: 0;
      font-size: 0.92rem;
      color: var(--muted);
    }}
    .media-row {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
      align-items: center;
    }}
    .preview-wrap {{
      display: flex;
      justify-content: center;
      align-items: center;
    }}
    .preview-wrap img {{
      width: 100%;
      max-width: 210px;
      height: auto;
      border-radius: 12px;
      display: block;
    }}
    .qr-wrap {{
      background: #ffffff;
      color: #111111;
      border-radius: 12px;
      padding: 10px;
      text-align: center;
      border: 1px solid #e2e6ea;
    }}
    .qr-wrap img {{
      width: 100%;
      max-width: 190px;
      height: auto;
      display: block;
      margin: 0 auto;
      image-rendering: pixelated;
    }}
    .qr-arch-label {{
      display: block;
      margin-top: 6px;
      font-size: 0.74rem;
      font-weight: 600;
      color: #333333;
    }}
    .actions {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: auto;
    }}
    .btn-copy, .btn-link {{
      font-size: 0.84rem;
      font-weight: 600;
      padding: 7px 11px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: transparent;
      color: var(--text);
      text-decoration: none;
      cursor: pointer;
    }}
    .btn-copy:hover, .btn-link:hover {{
      border-color: var(--accent);
      color: var(--accent);
    }}
    .meta-links {{
      margin: 0;
      font-size: 0.83rem;
      color: var(--muted);
    }}
    .meta-links a {{
      color: var(--accent);
      text-decoration: none;
    }}
    .meta-links a:hover {{ text-decoration: underline; }}
    footer {{
      margin-top: 36px;
      text-align: center;
      color: var(--muted);
      font-size: 0.88rem;
    }}
    footer a {{ color: var(--accent); }}
    @media (max-width: 460px) {{
      .media-row {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>Amazfit Watchfaces – Permanent QR Installer</h1>
      <p class="subtitle">
        Free, open-source Zepp OS 3.6+ watchfaces for <strong>480×480 round Amazfit watches</strong>.
        Self-hosted <code>zpkd1://</code> QR codes that <strong>never expire</strong>.
      </p>
    </header>

    <section class="panel">
      <strong>How to install (Zepp App Developer Mode)</strong>
      <ol class="steps">
        <li>Open the <strong>Zepp App</strong> → <em>Profile → Settings → About</em> and tap the Zepp logo <strong>7 times</strong> to unlock Developer Mode.</li>
        <li>Select your watch model group below so the QR matches your watch chip.</li>
        <li>In Zepp App, go to <em>Profile → your watch → Developer Mode → Scan</em> and scan the QR code below.</li>
      </ol>
      <p class="tip">
        <strong>iOS tip:</strong> Scan the QR code live from another screen with your camera instead of importing a screenshot from Photos (recent Zepp iOS builds can show <em>"Download failed"</em> when picking from the gallery).
      </p>

      <div class="arch-bar" role="group" aria-label="Watch chip architecture">
        <button type="button" class="arch-btn" data-arch="zps" aria-pressed="true">
          <strong>ZPS Watches (Default)</strong>
          <span>T-Rex 3 Pro (48mm), T-Rex 3, T-Rex Ultra 2, Balance 2 / 2 XT / 3 / 3 Ti / Ultra, Cheetah 2 Ultra, Active Max</span>
        </button>
        <button type="button" class="arch-btn" data-arch="nxp" aria-pressed="false">
          <strong>NXP Watches</strong>
          <span>Balance (1st gen), Cheetah Pro, Cheetah Pro Kelvin Kiptum</span>
        </button>
      </div>
    </section>

    <main class="grid">
{cards_joined}
    </main>

    <footer>
      <p>
        Source code &amp; issues: <a href="https://github.com/apopovsky/AmazfitWatchfaces" target="_blank" rel="noopener">github.com/apopovsky/AmazfitWatchfaces</a> ·
        Support: <a href="https://ko-fi.com/apopovsky" target="_blank" rel="noopener">Ko-fi</a> ·
        <a href="https://cafecito.app/apopovsky" target="_blank" rel="noopener">Cafecito</a>
      </p>
    </footer>
  </div>

  <script>
    (function () {{
      const ARCH_LABELS = {{
        zps: "ZPS (T-Rex 3 / Balance 2+)",
        nxp: "NXP (Balance 1 / Cheetah Pro)"
      }};
      const buttons = document.querySelectorAll(".arch-btn");
      function applyArch(arch) {{
        buttons.forEach((btn) => {{
          btn.setAttribute("aria-pressed", String(btn.dataset.arch === arch));
        }});
        document.querySelectorAll(".qr-img").forEach((img) => {{
          img.src = img.dataset[arch] || img.dataset.zps;
        }});
        document.querySelectorAll(".qr-arch-label").forEach((el) => {{
          el.textContent = ARCH_LABELS[arch];
        }});
        document.querySelectorAll(".btn-copy").forEach((btn) => {{
          btn.dataset.activeUrl = btn.dataset[arch] || btn.dataset.zps;
        }});
        document.querySelectorAll(".dl-link").forEach((a) => {{
          a.href = a.dataset[arch] || a.dataset.zps;
        }});
        try {{ localStorage.setItem("tr3x_arch", arch); }} catch (_) {{}}
      }}

      buttons.forEach((btn) => {{
        btn.addEventListener("click", () => applyArch(btn.dataset.arch));
      }});

      document.querySelectorAll(".btn-copy").forEach((btn) => {{
        btn.addEventListener("click", async () => {{
          const url = btn.dataset.activeUrl || btn.dataset.zps;
          try {{
            await navigator.clipboard.writeText(url);
            const old = btn.textContent;
            btn.textContent = "Copied!";
            setTimeout(() => {{ btn.textContent = old; }}, 1500);
          }} catch (_) {{
            prompt("Copy zpkd1:// link:", url);
          }}
        }});
      }});

      let saved = "zps";
      try {{ saved = localStorage.getItem("tr3x_arch") || "zps"; }} catch (_) {{}}
      applyArch(saved === "nxp" ? "nxp" : "zps");
    }})();
  </script>
</body>
</html>
"""


def main() -> None:
    items = build_packages()
    (DOCS / ".nojekyll").write_text("", encoding="utf-8")
    (DOCS / "index.html").write_text(render_html(items), encoding="utf-8")
    print(f"[DONE] Generated {DOCS / 'index.html'} with {len(items)} watchfaces.")


if __name__ == "__main__":
    main()
