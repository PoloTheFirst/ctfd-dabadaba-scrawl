# CTFd Dabadaba Scrawl — Art Resources & Platform Identity

This document records the application logo, Atelier Sophie token mapping, exported icon set, and OS taskbar/application-menu identity for **CTFd Dabadaba Scrawl** (`ctfd-dabadaba-scrawl`).

## 1. Visual Identity & Logo

- **Design system:** Atelier Unified Design System (`atelier-design-system`)
- **Themes:** Sophie **Parchment** (light) and **Mahogany** (dark), WCAG 2.1 AA (`>= 4.5:1`) verified
- **Typography:** Outfit (UI), Georgia / Noto Serif (headings), JetBrains Mono (paths, version codes, hashes, logs)
- The [editable SVG](source/ctfd-dabadaba-scrawl-logo.svg) shows a manuscript with a downward export arrow.
- The [512 × 512 PNG](source/ctfd-dabadaba-scrawl-logo.png) supplies the window, header and Windows artwork. Linux uses nine PNGs rendered with `rsvg-convert` and a [scalable copy of the master](dist/linux/hicolor/scalable/apps/online.p2nd.ctfd-dabadaba-scrawl.svg) for fractional scaling.

## 2. Platform Identity Registry

| Platform | Identity Value | Integration Target |
| :--- | :--- | :--- |
| **Linux Desktop** | `online.p2nd.ctfd-dabadaba-scrawl` | `.desktop` (`Icon=` + `StartupWMClass=`), Wayland `QGuiApplication.setDesktopFileName`, `hicolor` PNG icons (`16×16`–`512×512`) and scalable SVG |

## 3. Exported Asset Inventory

The SVG and PNG source digests, all exported icon sizes (`16, 22, 24, 32, 48, 64, 128, 256, 512`) and `.desktop` digests are tracked in `branding/manifest.json` and installed via `scripts/install-desktop.py`.

Verify palette contrast:

```sh
python3 ~/.agents/skills/atelier-design-system/scripts/check_palette_contrast.py \
  --tokens design/tokens.json
```

- **Last verified:** `2026-12-07`
