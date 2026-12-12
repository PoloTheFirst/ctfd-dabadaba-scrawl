"""Cross-platform configuration, XDG, Windows AppData, and Portable path resolution."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path

from . import APP_ID

CONFIG_FILENAME = "config.json"
PORTABLE_FLAG_NAME = "portable.flag"


@dataclass(frozen=True, slots=True)
class RuntimePaths:
    """Resolved mode and directories for configuration and default archives."""

    portable: bool
    root_dir: Path
    config_dir: Path
    config_file: Path
    logs_dir: Path
    default_archive_dir: Path


@dataclass(frozen=True, slots=True)
class AppPreferences:
    """Non-secret desktop preferences persisted to config.json (never stores API keys)."""

    first_run_completed: bool = False
    default_archive_dir: str = ""
    reversible_transliteration: bool = True
    theme: str = "system"

    @classmethod
    def from_dict(cls, raw: Mapping[str, object]) -> AppPreferences:
        theme = str(raw.get("theme", "system")).strip().lower()
        if theme not in ("system", "parchment", "mahogany"):
            theme = "system"
        archive_raw = raw.get("default_archive_dir", "")
        archive_dir = str(archive_raw).strip() if isinstance(archive_raw, str) else ""
        return cls(
            first_run_completed=bool(raw.get("first_run_completed", False)),
            default_archive_dir=archive_dir,
            reversible_transliteration=bool(raw.get("reversible_transliteration", True)),
            theme=theme,
        )


def detect_app_dir(executable_path: Path | None = None) -> Path:
    """Return the application directory checked for adjacent portable.flag markers."""
    if executable_path is not None:
        return executable_path.resolve().parent
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(sys.argv[0]).resolve().parent if sys.argv and sys.argv[0] else Path.cwd()


def resolve_runtime_paths(
    *,
    force_portable: bool = False,
    config_dir_override: Path | None = None,
    app_dir: Path | None = None,
    platform: str | None = None,
    env: Mapping[str, str] | None = None,
    home_dir: Path | None = None,
) -> RuntimePaths:
    """Resolve paths strictly checking --portable / portable.flag before OS dirs."""
    active_env = os.environ if env is None else env
    active_platform = sys.platform if platform is None else platform
    active_home = Path.home() if home_dir is None else home_dir
    base_dir = app_dir.resolve() if app_dir is not None else detect_app_dir()

    is_portable = bool(force_portable or (base_dir / PORTABLE_FLAG_NAME).is_file())
    if is_portable:
        config_dir = (
            config_dir_override.expanduser().resolve() if config_dir_override else (base_dir / "config")
        )
        logs_dir = base_dir / "logs"
        archive_dir = base_dir / "archives"
        return RuntimePaths(
            portable=True,
            root_dir=base_dir,
            config_dir=config_dir,
            config_file=config_dir / CONFIG_FILENAME,
            logs_dir=logs_dir,
            default_archive_dir=archive_dir,
        )

    if config_dir_override is not None:
        config_dir = config_dir_override.expanduser().resolve()
        logs_dir = config_dir / "logs"
    elif active_platform == "win32":
        appdata_raw = active_env.get("APPDATA", "").strip()
        appdata = Path(appdata_raw) if appdata_raw else (active_home / "AppData" / "Roaming")
        config_dir = appdata / "ctfd-dabadaba-scrawl"
        local_raw = active_env.get("LOCALAPPDATA", "").strip()
        local_app = Path(local_raw) if local_raw else (active_home / "AppData" / "Local")
        logs_dir = local_app / "ctfd-dabadaba-scrawl" / "logs"
    else:
        xdg_cfg = active_env.get("XDG_CONFIG_HOME", "").strip()
        cfg_base = Path(xdg_cfg).expanduser() if xdg_cfg else (active_home / ".config")
        config_dir = cfg_base / "ctfd-dabadaba-scrawl"
        xdg_state = active_env.get("XDG_STATE_HOME", "").strip()
        state_base = Path(xdg_state).expanduser() if xdg_state else (active_home / ".local" / "share")
        logs_dir = state_base / "ctfd-dabadaba-scrawl" / "logs"

    return RuntimePaths(
        portable=False,
        root_dir=config_dir,
        config_dir=config_dir,
        config_file=config_dir / CONFIG_FILENAME,
        logs_dir=logs_dir,
        default_archive_dir=active_home / "CTFd-Archives",
    )


def ensure_writable_config_dir(paths: RuntimePaths) -> None:
    """Create and verify write access to config_dir without silent fallback."""
    try:
        paths.config_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w",
            dir=paths.config_dir,
            prefix=".write-check-",
            delete=True,
            encoding="utf-8",
        ) as probe:
            probe.write("")
            probe.flush()
    except OSError as exc:
        mode = "Portable directory" if paths.portable else "Configuration directory"
        raise RuntimeError(
            f"{mode} '{paths.config_dir}' is not writable ({exc}). "
            "Move the portable folder to a writable drive or specify --config-dir."
        ) from exc


def load_preferences(paths: RuntimePaths) -> AppPreferences:
    """Load preferences from config.json cleanly if present."""
    if not paths.config_file.is_file():
        return AppPreferences()
    try:
        raw = json.loads(paths.config_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return AppPreferences()
    if not isinstance(raw, dict):
        return AppPreferences()
    return AppPreferences.from_dict(raw)


def save_preferences(paths: RuntimePaths, prefs: AppPreferences) -> Path:
    """Atomically persist non-secret preferences to config.json."""
    ensure_writable_config_dir(paths)
    payload = asdict(prefs)
    payload["app_id"] = APP_ID
    encoded = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            dir=paths.config_dir,
            prefix=".config-",
            suffix=".tmp",
            delete=False,
            encoding="utf-8",
        ) as stream:
            tmp_path = Path(stream.name)
            stream.write(encoded)
            stream.flush()
        # Close stream before os.replace so Windows never raises WinError 32.
        os.replace(tmp_path, paths.config_file)
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
    return paths.config_file
