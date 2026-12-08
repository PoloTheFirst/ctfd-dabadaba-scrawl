---
project: ctfd-dabadaba-scrawl
version: 1.0.0
internal_code: 1000000
kind: upgrade
status: completed
date: 2026-12-08
agent: antigravity-planner
depends_on:
  - Prompt 3 (atelier-cockpit skills/package-management 1.0.0)
  - Prompt 4 (atelier-cockpit v1.7.2 PLAN_v1.7.2.md)
visibility: public
---

# Packaging & Distribution Plan — `ctfd-dabadaba-scrawl` `v1.0.0` (`1000000`)

> **Planner Deliverable Only:** No application source code, packaging scripts, installer definitions, CI workflows, release archives, or Git tags were modified or created in producing this plan. Implementation begins only after explicit owner approval.

---

## 1. Upstream Reconciliation, Stack Audit & Pre-Packaging Cleanliness Gate

### 1.1 Upstream Governance & Skills Reconciliation (Prompts 3 & 4)
1. **Prompt 3 (`package-management` `v1.0.0`):** Reconciled against `~/.dsh/skills/package-management/SKILL.md` and references (`linux-native.md`, `windows-inno.md`, `windows-msi.md`, `windows-portable.md`, `release-hygiene.md`), plus the handoff report noting that CachyOS provides `makepkg`, `pacman`, and `paru`, while `nfpm`, `iscc` (Inno Setup), and WiX are absent on Linux.
2. **Prompt 4 (`atelier-cockpit` `v1.7.2` / `1070200`):** Reconciled against Layer-1 `UNIVERSAL_AGENT_RULES.md`, `governance/reference/PACKAGING_AND_RELEASE.md`, and `governance/reference/PROMPT_HYGIENE_AND_ARCHIVE.md`:
   - **Host split is strict:** Native Linux packages (`.pkg.tar.zst`, `.deb`, `.rpm`) build on CachyOS/Linux containers; Windows installers (`.exe`, `.msi`) and Portable builds compile natively on Windows / GitHub Actions `windows-latest` (never under `wine`).
   - **Zero install-time GUI in Linux packages:** `dpkg`, `rpm`, and `pacman` maintainer scripts run as `root` and must remain 100% non-interactive; user onboarding lives in an in-app **First-Run Setup Wizard**.
   - **Single source of truth versioning:** `version.txt` (`1.0.0`) and 7-digit BCM integer code (`1000000`) drive every packaging manifest and PE metadata.
   - **Public repository hygiene lock:** Tracked documentation and package payloads must never contain workstation home paths, private companion repository names, `.env*` secrets, or `docs/prompts/`.

### 1.2 Target Repository Code & Runtime Audit
- **Identity & License:** `ctfd-dabadaba-scrawl` (`PoloTheFirst/ctfd-dabadaba-scrawl`), MIT `LICENSE`, `version.txt = 1.0.0`, `src/ctfd_scrawl/__init__.py` (`__version__ = "1.0.0"`, `__version_code__ = 1000000`, `APP_ID = "online.p2nd.ctfd-dabadaba-scrawl"`, `APP_NAME = "CTFd Dabadaba Scrawl"`).
- **Language, Lockfile & Runtime Stack:**
  - Python `>=3.11`, build backend `hatchling>=1.25` locked via `uv.lock` (Python `3.12` venv tested locally; `85 passed`, `ruff check .` clean).
  - Runtime dependencies (`pyproject.toml`):
    - `PySide6-Essentials>=6.8,<7` (`6.12.1` locked; uses `QtCore`, `QtGui`, `QtWidgets` only — no WebEngine/QML).
    - `httpx>=0.27,<1` (`0.29.0` locked; HTTP/TLS CTFd API v1 client).
    - `keyring>=25,<26` (`25.7.0` locked; pulls `secretstorage`/`jeepney`/`cryptography` on Linux and `pywin32-ctypes` on Windows).
  - Console/GUI script entry point: `ctfd-dabadaba-scrawl = "ctfd_scrawl.__main__:main"` (`--version` prints `CTFd Dabadaba Scrawl v1.0.0 (1000000)`).
- **Existing Assets & Desktop Integration:**
  - `branding/source/ctfd-dabadaba-scrawl-logo.png` (`512×512` PNG) and `branding/dist/linux/hicolor/{16,22,24,32,48,64,128,256,512}x.../apps/online.p2nd.ctfd-dabadaba-scrawl.png`.
  - `design/tokens.json` (Atelier Sophie W3C DTCG Parchment & Mahogany tokens).
  - `pyproject.toml` `[tool.hatch.build.targets.wheel.force-include]` embeds `tokens.json` and `ctfd-dabadaba-scrawl-logo.png` under `ctfd_scrawl/assets/`.
  - `packaging/online.p2nd.ctfd-dabadaba-scrawl.desktop` sets `Icon=online.p2nd.ctfd-dabadaba-scrawl` and `StartupWMClass=online.p2nd.ctfd-dabadaba-scrawl`, matching `QGuiApplication.setDesktopFileName(APP_ID)` in `__main__.py`.
- **Implementation Gaps Identified for Packaging Milestone:**
  1. **Asset lookup in frozen/FHS installs (`src/ctfd_scrawl/gui/theme.py`):** `locate_repo_asset()` checks checkout parent, `ctfd_scrawl/assets/`, and `cwd`; it must also check `Path(sys._MEIPASS)` (PyInstaller) and `/usr/share/ctfd-dabadaba-scrawl/` (FHS).
  2. **Runtime mode & config persistence (`__main__.py`, `main_window.py`, new `paths.py`):** No `--portable`, `--no-first-run`, `--config-dir`, `portable.flag` detection, or persisted `config.json` exists yet (`MainWindow` currently defaults `path_input` to `Path.home()` and `_theme_preference` to `"system"`).
  3. **Portable credential guard (`secrets.py`):** Must refuse OS Secret Service / Windows Credential Manager writes whenever running in Portable mode (`--portable` or `portable.flag`).
  4. **Windows branding assets (to generate during implementation):** Multi-resolution `branding/dist/windows/ctfd-dabadaba-scrawl.ico` (`16, 24, 32, 48, 64, 128, 256` px), Inno Setup BMP bitmaps (`164×314` left banner, `55×58` small header), WiX BMP bitmaps (`493×58` top banner, `493×312` dialog background), and `License.rtf` converted cleanly from `LICENSE`.
  5. **Host tools verified on CachyOS:** `makepkg` is installed (`/usr/bin/makepkg`); `namcap` (available in Arch `extra`), `nfpm` (`aur/nfpm-bin` or upstream tarball), and `pyinstaller` (packaging dependency) must be provisioned before Linux package builds. Windows `ISCC.exe`, WiX v4/v5, and Windows PyInstaller run strictly on `windows-latest` CI (or a native Windows host).

### 1.3 Pre-Packaging Cleanliness Gate (Verified Pass)
- `.gitignore` excludes `.env`, `.env.*` (preserving `!.env.example`), `*.pem`, `*.key`, `*.jks`, `*.p12`, `docs/prompts/local/`, `.venv/`, `/dist/`, `/build/`.
- Raw session prompts containing workstation paths were moved cleanly into gitignored `docs/prompts/local/`; tracked `docs/prompts/INDEX.md` and `_superseded/`, `_unassigned/`, `_trash/` placeholders are clean.
- `atelier.yaml` includes Codex, Antigravity, and DSH adapters (`adapters: [codex, antigravity, dsh]`, `public_repo: true`) and explicitly excludes `docs/prompts/local/**` from doc catalogs.
- `atelierctl governance audit --repo .` passes **9/9 checks**, `tools/docs/manage.py check` passes (`35` sources, `0` legacy link exceptions), `tools/version_code.py --check` prints `1.0.0 1000000`, `ruff check .` passes, and `QT_QPA_PLATFORM=offscreen .venv/bin/pytest -q` passes **`85/85` tests**.
- Packaging specs (`hatchling` wheel/sdist, `PKGBUILD`, `nfpm.yaml`, `setup.iss`, `Package.wxs`, Portable zip) will explicitly exclude `docs/`, `tests/`, `.git/`, `.github/`, and `.env*` other than `LICENSE` and `/usr/share/doc/ctfd-dabadaba-scrawl/README.md` / `CHANGELOG.md`.

---

## 2. Linux Non-Interactive Packaging Spec

- **Policy:** Zero interactive prompts, zero `read` calls, zero debconf dialogs, and zero GUI windows inside `dpkg`, `rpm`, or `pacman` maintainer scripts. All first-launch user choices happen in the normal-user in-app First-Run Setup Wizard.

### 2.1 Artifact & Distro Strategy Comparison

Because Debian 12 (Bookworm), Ubuntu 22.04 LTS, and RHEL/Rocky 9 do **not** ship uniform `pyside6` system packages in default repositories (and Ubuntu 24.04 splits `python3-pyside6.qt*` under different package names than Fedora), **two packaging strategies** apply natively:

1. **Arch / CachyOS (`packaging/arch/PKGBUILD` → `ctfd-dabadaba-scrawl-1.0.0-1-x86_64.pkg.tar.zst`):**
   - Native PEP 517 Python wheel build (`python -m build --wheel --no-isolation`) installed cleanly into `/usr/lib/python3.*/site-packages/` with wrapper `/usr/bin/ctfd-dabadaba-scrawl`.
   - Zero duplicated Python interpreter or Qt6 libraries: official Arch `extra` / CachyOS packages supply exact dependencies.
2. **Debian / Ubuntu (`.deb`) & Fedora / RHEL / Rocky (`.rpm`) (`packaging/linux/nfpm.yaml`):**
   - **Recommended:** Ship a self-contained PyInstaller `--onedir` payload under `/usr/lib/ctfd-dabadaba-scrawl/` with a symlink/launcher at `/usr/bin/ctfd-dabadaba-scrawl`, plus FHS desktop/icon/license files.
   - **Critical glibc constraint:** Do **not** compile the `.deb`/`.rpm` PyInstaller binary directly against CachyOS's bleeding-edge `glibc` if targeting older Debian/Ubuntu/Rocky releases. Build the `nFPM` PyInstaller staging tree inside an LTS Linux container (`debian:bookworm` / `rockylinux:9` or `ubuntu:22.04`) so the ELF binaries link an older symbol baseline cleanly while packaging runs via `nfpm package -f packaging/linux/nfpm.yaml -p deb|rpm`.

| Target Family | Artifact Filename | Build Tooling | Runtime Dependencies | Maintainer Scripts |
| :--- | :--- | :--- | :--- | :--- |
| **Arch / CachyOS** | `ctfd-dabadaba-scrawl-1.0.0-1-any.pkg.tar.zst` | `makepkg` + `packaging/arch/PKGBUILD` | `pyside6`, `python-httpx`, `python-keyring`, `qt6-wayland`, `desktop-file-utils`, `hicolor-icon-theme` (`optdepends`: `kwallet`, `gnome-keyring`) | Arch pacman libalpm hooks handle desktop/icon caches automatically; zero custom interactive `.install` prompts |
| **Debian / Ubuntu** | `ctfd-dabadaba-scrawl-1.0.0-linux-amd64.deb` | `nFPM` (`packaging/linux/nfpm.yaml`, `section: utils`, `priority: optional`) | `libegl1`, `libgl1`, `libfontconfig1`, `libglib2.0-0`, `libxkbcommon0`, `libdbus-1-3`, `xdg-utils`, `desktop-file-utils` | Guarded non-interactive `postinstall.sh` / `preremove.sh` (`command -v update-desktop-database`, `gtk-update-icon-cache` with `|| true`) |
| **Fedora / RHEL / Rocky** | `ctfd-dabadaba-scrawl-1.0.0-linux-x86_64.rpm` | Shared `nFPM` spec with `overrides.rpm` | `mesa-libEGL`, `mesa-libGL`, `fontconfig`, `glib2`, `libxkbcommon`, `dbus-libs`, `xdg-utils`, `desktop-file-utils` | Same guarded non-interactive scriptlets (`set -e`, zero stdin reads) |

### 2.2 FHS Installation Tree

| Installed Content | Target FHS Path | Mode |
| :--- | :--- | :---: |
| Executable / launcher | `/usr/bin/ctfd-dabadaba-scrawl` | `0755` |
| Private bundled runtime (`.deb`/`.rpm` only) | `/usr/lib/ctfd-dabadaba-scrawl/...` | `0755` / `0644` |
| Arch Python wheel package (`PKGBUILD` only) | `/usr/lib/python3.<minor>/site-packages/ctfd_scrawl/` | `0644` |
| Desktop entry | `/usr/share/applications/online.p2nd.ctfd-dabadaba-scrawl.desktop` | `0644` |
| Hicolor icons (`16×16` through `512×512`) | `/usr/share/icons/hicolor/<N>x<N>/apps/online.p2nd.ctfd-dabadaba-scrawl.png` | `0644` |
| License & Qt LGPL notices | `/usr/share/licenses/ctfd-dabadaba-scrawl/LICENSE` (+ third-party notices) | `0644` |
| Minimal docs | `/usr/share/doc/ctfd-dabadaba-scrawl/{README.md,CHANGELOG.md}` | `0644` |

---

## 3. Windows Detailed GUI Wizard Wireframes

All Windows installers and portable builds are compiled natively on **Windows / `windows-latest`** with the generated `ctfd-dabadaba-scrawl.ico` and PySide6 `--onedir` payload.

### 3.1 Windows Setup Installer (`.exe` — Inno Setup 7)
- **Artifact:** `ctfd-dabadaba-scrawl-1.0.0-win-x64-setup.exe`
- **Spec:** `packaging/windows/inno/setup.iss`
- **Identity & Safety Headers:**
  - Stable generated `AppId` GUID (fixed across all `1.x` releases), `AppName = CTFd Dabadaba Scrawl`, `AppVersion = 1.0.0` (injected), `AppPublisher = PoloTheFirst`, `AppMutex = OnlineP2ndCtfdScrawlMutex`.
  - `CloseApplications = yes`, `RestartApplications = no`, `PrivilegesRequired = lowest`, `PrivilegesRequiredOverridesAllowed = dialog`.
  - `ArchitecturesAllowed = x64compatible` and `ArchitecturesInstallIn64BitMode = x64compatible`, `UninstallDisplayIcon = {app}\ctfd-dabadaba-scrawl.exe`.
- **8-Page GUI Wizard Specification:**
  1. **Welcome (`wpWelcome`):** Branded `164×314` left panel bitmap, displays **`CTFd Dabadaba Scrawl v1.0.0 (1000000)`** and brief purpose.
  2. **License Agreement (`wpLicense`):** Renders `LICENSE` (MIT) with mandatory *I accept the agreement* radio toggle.
  3. **Install Scope (Custom scope dialog / Inno admin toggle):** Explains cleanly:
     - *Install for me only (Recommended, no UAC)* → `{localappdata}\Programs\ctfd-dabadaba-scrawl`
     - *Install for all users (Requires Administrator UAC)* → `{autopf}\ctfd-dabadaba-scrawl`
  4. **Destination Directory (`wpSelectDir`):** Defaults from selected scope, browseable folder picker + free disk-space calculation.
  5. **Components & Tasks (`wpSelectComponents` / `wpSelectTasks`) + Default Archive Storage Page (`CreateInputDirPage`):**
     - Tasks: *Core Application (required)*, *Create Start Menu folder* (checked by default), *Create Desktop shortcut* (unchecked by default), *Add CLI to PATH* (unchecked by default; `ChangesEnvironment=yes`).
     - Custom Pascal directory page (`Default Archive Storage Folder`, pre-populated with `%USERPROFILE%\CTFd-Archives`, writable directory check) writes pre-seeded `%APPDATA%\ctfd-dabadaba-scrawl\config.json` (`first_run_completed: true`, `default_archive_dir`, `reversible_transliteration: true`) so installed users skip the redundant in-app first-run dialog.
  6. **Ready to Install (`wpReady`):** Summarizes scope, destination directory, selected tasks, and chosen Default Archive Storage folder.
  7. **Installing (`wpInstalling`):** File extraction progress bar + cancel support.
  8. **Finish (`wpFinished`):** Optional unchecked/checked checkboxes for *Launch CTFd Dabadaba Scrawl* (`postinstall`, `skipifsilent`) and *View Release Notes* (`CHANGELOG.md`).
- **Silent Mode & Uninstaller:**
  - Silent CLI: `ctfd-dabadaba-scrawl-1.0.0-win-x64-setup.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /DIR="C:\Tools\ctfd-scrawl" /ARCHIVEDIR="D:\CTFd"` (custom `[Code]` parameter `/ARCHIVEDIR=`).
  - `[UninstallRun]` / `CurUninstallStepChanged`: removes binaries, shortcuts, `PATH` entry, and ARP registration cleanly; displays an interactive Yes/No prompt (suppressed in `/VERYSILENT`, defaulting to **No / Keep**) asking whether to remove `%APPDATA%\ctfd-dabadaba-scrawl\config.json`. Never touches archived CTF challenge directories.

### 3.2 Windows Enterprise Installer (`.msi` — WiX Toolset v4/v5)
- **Artifact:** `ctfd-dabadaba-scrawl-1.0.0-win-x64.msi`
- **Spec:** `packaging/windows/wix/Package.wxs` (+ `Dialogs.wxs` extending standard WiX UI)
- **Identity & ARP Properties:**
  - Fixed lifetime `UpgradeCode` GUID, automatic per-build `ProductCode="*"`, `Version="1.0.0.0"`, `Manufacturer="PoloTheFirst"`.
  - `<MajorUpgrade Schedule="afterInstallInitialize" DowngradeErrorMessage="..." />`.
  - `ARPPRODUCTICON` bound to `ctfd-dabadaba-scrawl.ico`, `ARPURLINFOABOUT`, `ARPHELPLINK`, `ARPNOREPAIR="yes"`.
  - Scope defaults to per-user (`ALLUSERS="2"` and `MSIINSTALLPERUSER="1"`) unless overridden via Install Scope UI or `msiexec /i ... ALLUSERS=1` for GPO per-machine deployment.
- **Multi-Page Wizard Sequence (Functional Parity with Inno `.exe`):**
  1. **WelcomeDlg** (branded `493×312` dialog bitmap).
  2. **LicenseAgreementDlg** (`License.rtf`).
  3. **InstallScopeDlg** (sets `WixAppFolder=WixPerUserFolder` vs `WixPerMachineFolder`, toggles `ALLUSERS` / `MSIINSTALLPERUSER`).
  4. **CustomizeDlg** (`WixUI_FeatureTree` extended: `CoreAppFeature` [Required], `StartMenuFeature` [Default On], `DesktopShortcutFeature` [Optional], `PathEnvFeature` [Optional]) + **InstallDir** browse control.
  5. **ArchiveFolderDlg** (custom MSI dialog setting `DEFAULT_ARCHIVE_DIR` property, defaulting to `[PersonalFolder]CTFd-Archives`, persisted via per-user custom helper / deferred config writer or first-launch registry/file handoff — note MSI per-machine GPO installs avoid per-user `%APPDATA%` writes cleanly by storing an optional system default hint or letting each user complete the 1-step in-app wizard).
  6. **VerifyReadyDlg → ProgressDlg → ExitDlg** (*Launch CTFd Dabadaba Scrawl* checkbox, skipped on `/qn`).
- **Silent Enterprise CLI & Validation:**
  - Per-machine unattended install/uninstall:
    - `msiexec /i ctfd-dabadaba-scrawl-1.0.0-win-x64.msi /qn /norestart ALLUSERS=1 DEFAULT_ARCHIVE_DIR="C:\CTFd-Archives"`
    - `msiexec /x ctfd-dabadaba-scrawl-1.0.0-win-x64.msi /qn /norestart`
  - Built using OSS WiX v4/v5 `WixToolset.UI.wixext` (MS-RL / .NET Foundation — free for OSS and commercial distribution, zero paid FireGiant extensions). Validate ICE checks during CI build.

---

## 4. Windows Portable Architecture & Config Isolation Plan

### 4.1 Single-File `.exe` vs. `--onedir` Portable Archive Trade-Off
- **Why `--onefile` `.exe` is NOT recommended as primary PySide6 Portable build:**
  - Bundling Python 3.12 + PySide6/Qt6 DLLs into a single self-extracting executable totals ~70–95 MB and unpacks thousands of files into `%TEMP%\_MEIxxxxxx` on every start, causing slow startup, violating zero-writes-outside-folder unless explicitly redirected to `./temp/`, leaving orphaned temp folders on crash, and triggering frequent Windows Defender / SmartScreen false positives on custom unpackers.
- **Recommended Default (`ctfd-dabadaba-scrawl-1.0.0-windows-x64-portable.zip`):**
  - Extract-and-run PyInstaller `--onedir` directory containing:
    - `ctfd-dabadaba-scrawl.exe` (PE `VERSIONINFO` `1.0.0.0`, GUI subsystem, embedded `.ico`)
    - `_internal/` (Python runtime, PySide6 Qt6 DLLs, `ctfd_scrawl/assets/`)
    - `portable.flag` (empty marker file)
    - `LICENSE`, `NOTICE.txt` (Qt LGPL attribution), `README.txt`, and optional `reset.cmd` (deletes `./config/`, `./logs/` after confirmation; keeps `./archives/`).
  - Delivers instant launch, zero temp-dir extraction, zero Registry/AppData writes, and matches the `windows-portable.md` naming contract (`<app>-<ver>-windows-x64-portable.zip`). If a secondary standalone `--onefile` `.exe` is ever added later, document its `%TEMP%` extraction trade-off explicitly.

### 4.2 Portable Detection & Strict Isolation Contract
Before creating any directory, log file, or keyring handle (`src/ctfd_scrawl/paths.py`):
1. Check CLI `--portable`, then check `(exe_dir / "portable.flag").is_file()`, else use installed-mode OS paths.
2. In Portable mode:
   - Configuration reads/writes `<exe-dir>/config/config.json`.
   - Logs (if enabled) write `<exe-dir>/logs/`.
   - Default Archive Output Folder defaults to `<exe-dir>/archives/` (user may override to another folder).
   - **OS Keyring disabled cleanly:** `KeyringStore` forces memory-only mode in Portable mode so **zero** Windows Credential Locker / Registry (`HKCU`/`HKLM`) writes happen even if checked.
   - **Read-only drive protection:** If `<exe-dir>` is non-writable (e.g. read-only USB/DVD), fail with a crisp modal/banner notice refusing silent fallback into `%APPDATA%`.

---

## 5. Shared In-App First-Run Setup Wizard Design

- **Module:** `src/ctfd_scrawl/gui/first_run.py` (`FirstRunDialog(QDialog)`), integrated into `MainWindow` startup (`__main__.py` passes `no_first_run` and resolved `RuntimePaths`).
- **Trigger & Skip Rules:**
  - Launches once when `config.json` does not exist or lacks `first_run_completed: true`.
  - Automatically **skipped** when:
    - `--no-first-run` CLI flag is passed (used in CI, managed deploys, and GUI tests).
    - `config.json` was pre-seeded by Inno Setup / MSI installer.
  - **Skippable & Resumable:** *Skip for Now* closes the dialog without blocking app use (`first_run_completed: false` or defaults kept cleanly); users can re-open via a subtle *Setup Preferences…* button later.
- **3 Compact Wizard Steps:**
  1. **Step 1 — Default Archive Storage Folder:** Directory line edit + *Browse…* (`QFileDialog.getExistingDirectory`) + live writability check.
  2. **Step 2 — Filename Sanitization & Sync Defaults:** Confirms lossless reversible Linux/Windows/Discord transliteration (`encode_bijective` / `safe_path_component`, enabled cleanly by default and documented as mandatory for NTFS/ext4/Discord fidelity) plus default theme choice (`System`, `Parchment`, `Mahogany`).
  3. **Step 3 — Summary & Finish:** Shows destination `config.json` path; *Finish & Save* writes `config.json` atomically (`os.replace`) and pre-fills `MainWindow.path_input` + `theme_combo`.
- **Cross-Platform Config Locations:**
  - **Linux native install:** `$XDG_CONFIG_HOME/ctfd-dabadaba-scrawl/config.json` (default `~/.config/ctfd-dabadaba-scrawl/config.json`)
  - **Windows installed (`.exe` / `.msi`):** `%APPDATA%\ctfd-dabadaba-scrawl\config.json`
  - **Windows Portable:** `<exe-dir>/config/config.json`

---

## 6. `packaging/` Directory Layout & Local CachyOS + Windows CI Build Matrix

### 6.1 Proposed Repository Layout
```text
packaging/
├── online.p2nd.ctfd-dabadaba-scrawl.desktop   # (existing)
├── arch/
│   └── PKGBUILD                               # Native Arch/CachyOS PEP 517 build + hicolor + license
├── linux/
│   ├── nfpm.yaml                              # Shared nFPM config for .deb and .rpm
│   ├── postinstall.sh                         # Headless guarded desktop/icon cache refresh
│   └── preremove.sh                           # Guarded removal cleanup (preserves user ~/.config)
├── windows/
│   ├── ctfd-scrawl.spec                       # Shared PyInstaller --onedir build + PE VERSIONINFO
│   ├── inno/
│   │   ├── setup.iss                          # Inno Setup 7 8-page GUI wizard + silent flags
│   │   └── assets/                            # Generated .ico, 164x314 / 55x58 BMPs
│   └── wix/
│       ├── Package.wxs                        # WiX v4/v5 FeatureTree MSI + MajorUpgrade
│       ├── Dialogs.wxs                        # Scope & Default Archive Folder custom dialogs
│       ├── License.rtf                        # RTF-converted MIT LICENSE
│       └── assets/                            # 493x58 & 493x312 BMPs
└── scripts/
    ├── render_version.py                      # Injects version.txt (1.0.0) & 1000000 across specs
    ├── generate_win_branding.py               # Builds .ico and wizard BMPs from 512px PNG logo
    └── build-linux.sh                         # CachyOS local build (.pkg.tar.zst) + container .deb/.rpm
```

### 6.2 Build Matrix & Unified Release Pipeline (`.github/workflows/release.yml`)
- **Single-Source Version Injection:** `packaging/scripts/render_version.py` reads `version.txt` (`1.0.0`), verifies `tools/version_code.py --check` (`1000000`), converts MIT `LICENSE` to `License.rtf`, generates Windows branding bitmaps/`.ico` from `branding/source/ctfd-dabadaba-scrawl-logo.png`, and stamps `1.0.0` / `1000000` / `1.0.0.0` before running packagers.
- **Linux Job / Local CachyOS Build (`build-linux`):**
  - CachyOS host (or Arch container): runs `makepkg -fc` in `packaging/arch/` → `ctfd-dabadaba-scrawl-1.0.0-1-x86_64.pkg.tar.zst` + `namcap` checks.
  - Debian LTS container (`debian:bookworm` / `ubuntu-22.04`) builds PyInstaller `--onedir` stage + runs `nfpm package -f packaging/linux/nfpm.yaml -p deb|rpm` → `ctfd-dabadaba-scrawl-1.0.0-linux-amd64.deb` and `ctfd-dabadaba-scrawl-1.0.0-linux-x86_64.rpm`.
- **Windows CI Job (`.github/workflows/release.yml`, `runs-on: windows-latest`):**
  - `uv sync --locked --dev`, installs PyInstaller, runs `pyinstaller packaging/windows/ctfd-scrawl.spec`, builds:
    1. `ctfd-dabadaba-scrawl-1.0.0-win-x64-setup.exe` (`ISCC.exe /DAppVersion=1.0.0 packaging/windows/inno/setup.iss`)
    2. `ctfd-dabadaba-scrawl-1.0.0-win-x64.msi` (`wix build ...`)
    3. `ctfd-dabadaba-scrawl-1.0.0-windows-x64-portable.zip` (with `portable.flag`, `reset.cmd`, `LICENSE`, `NOTICE.txt`)
- **Unified Manifest & Release Hygiene:**
  - Final CI `publish-release` job collects all 6 artifacts + wheel/sdist, generates one `SHA256SUMS`, verifies `sha256sum -c SHA256SUMS`, and creates a **draft** GitHub Release with `CHANGELOG.md` notes verbatim + explicit **unsigned Windows SmartScreen** disclosure + license attribution (`MIT` app, `Inno Setup` license, `WiX MS-RL`, `Qt6 LGPL-3.0`).

---

## 7. Verification & Clean-VM Test Matrix

| Target Artifact | Verification Gate | Pass Criteria |
| :--- | :--- | :--- |
| **Arch `.pkg.tar.zst`** | `namcap PKGBUILD`, `namcap *.pkg.tar.zst`, `pacman -Qlp`, `pacman -U --noconfirm` in clean Arch container | Zero `namcap` errors; zero interactive prompts; `--version` & `--no-first-run` exit `0`; `pacman -Rns --noconfirm` leaves zero owned files |
| **Debian `.deb`** | `dpkg-deb -c`, clean `debian:bookworm` / `ubuntu:24.04` `apt-get install -y ./ctfd-*.deb` | Non-interactive headless install; `/usr/bin/ctfd-dabadaba-scrawl --version` prints `1.0.0 (1000000)`; `DEBIAN_FRONTEND=noninteractive apt-get purge -y` cleans package files |
| **Fedora / Rocky `.rpm`** | `rpm -qlp`, clean `fedora:41` / `rockylinux:9` `dnf install -y ./ctfd-*.rpm` | Zero missing shared libraries (`ldd`); desktop entry & hicolor icons present; clean `dnf remove -y` |
| **Windows Inno `.exe`** | Windows 11 clean VM interactive + `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-` | Per-user installs cleanly without UAC; per-machine elevates once; ARP metadata matches; seeded `%APPDATA%\...\config.json` skips First-Run Wizard; uninstall removes shortcuts/ARP and prompts before touching config |
| **Windows WiX `.msi`** | WiX ICE validation + clean Windows VM `msiexec /i ... /qn` & upgrade & `/x ... /qn` | Zero ICE errors; silent install/upgrade/uninstall exit `0`; `UpgradeCode` replaces prior MSI cleanly; ARP metadata populated |
| **Windows Portable `.zip`** | Windows VM Process Monitor + writable folder + read-only drive + moved folder tests | Zero `HKCU`/`HKLM` writes, zero `%APPDATA%`/`%LOCALAPPDATA%` writes; `portable.flag` triggers `./config/` storage; keyring checkbox disabled cleanly; deleting folder removes every trace |
| **Release Checksums** | `sha256sum -c SHA256SUMS` after downloading assets | 100% digest match across Linux & Windows builds |

---

## 8. Pre-Release Execution Checklist & Handoff Notes for Prompt 6

### 8.1 Version Tag Discovery (Owner Decision Required Before Release)
- **Important Git observation:** Tag `v1.0.0` **already exists** on `main` at `f5658f3` (`feat: initial v1.0.0 (1000000) release of ctfd-dabadaba-scrawl`). Adding the First-Run Wizard, `--portable` isolation, packaging recipes, and release workflows will advance `HEAD` beyond `f5658f3`.
- Before cutting GitHub Release assets, confirm whether to:
  - **(A) Advance patch release cleanly to `v1.0.1` (`1000100`)** (recommended if `v1.0.0` was already pushed to remote history), OR
  - **(B) Fast-forward/re-tag `v1.0.0` (`1000000`)** if `v1.0.0` has not yet been distributed publicly.

### 8.2 Phased Implementation Order (After Plan Approval)
1. **Phase A (App Runtime Prep):** Add `paths.py` (`--portable` / `portable.flag` / XDG / `%APPDATA%`), `--no-first-run` CLI flag, `FirstRunDialog` wizard, `locate_repo_asset()` PyInstaller/FHS fallback, portable keyring lock in `secrets.py`, and headless unit/GUI tests covering portable zero-AppData writes and wizard skip/save logic.
2. **Phase B (Branding & Packaging Recipes):** Install `namcap`/`nfpm`/`pyinstaller` tooling, create `generate_win_branding.py` + `render_version.py`, write `packaging/arch/PKGBUILD`, `packaging/linux/nfpm.yaml` + maintainer scripts, `packaging/windows/ctfd-scrawl.spec`, `inno/setup.iss`, `wix/{Package,Dialogs}.wxs`, and `.github/workflows/release.yml`.
3. **Phase C (Verification & Clean-Environment Matrix):** Run local `pytest`, `ruff`, `version_code.py --check`, `manage.py check`, `atelierctl governance audit --repo .`, `makepkg` + `namcap` on CachyOS, container `.deb`/`.rpm` installs, and `windows-latest` CI Inno/WiX/Portable builds + clean Windows VM tests before any public tag or release upload.

### 8.3 Handoff Inventory for Prompt 6 (Master Checker)
Current `ctfd-dabadaba-scrawl/docs/prompts/` state after Wave 2 sanitization and this planner run:
- `docs/prompts/INDEX.md` — tracked public prompt index.
- `docs/prompts/v1.0.0/PLAN_packaging_v1.0.0.md` — this blueprint (`status: active`, `visibility: public`, zero host paths / zero private repo names).
- `docs/prompts/local/01-v100-creation-planner-prompt.md` — gitignored raw `v1.0.0` creation prompt (relocated from `_archive/prompts/`).
- `docs/prompts/local/02-packaging-v1.0.0-planner-prompt.md` — gitignored raw Prompt 5 planner brief.
- `docs/prompts/{_superseded,_unassigned,_trash}/.gitkeep` — standard archive placeholders.
