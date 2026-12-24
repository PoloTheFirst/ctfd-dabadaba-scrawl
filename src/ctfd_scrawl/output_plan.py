"""Read-only destination checks shared with the desktop exporter."""

from pathlib import Path

from .archiver import ensure_not_symlink
from .transliteration import safe_path_component


def validate_output_root(stored_path: Path, folder_name: str) -> tuple[Path, str]:
    clean_folder = folder_name.strip()
    if not clean_folder:
        raise ValueError("Folder Name is required.")
    parent = stored_path.expanduser()
    if parent.is_symlink():
        raise ValueError("Select the actual directory.")
    parent = parent.resolve()
    if not parent.exists():
        raise ValueError(f"Stored Path does not exist: {parent}")
    if not parent.is_dir():
        raise ValueError(f"Stored Path is not a directory: {parent}")

    safe_root_name = safe_path_component(clean_folder).name
    output_root = parent / safe_root_name
    if output_root.parent != parent or safe_root_name in ("", ".", ".."):
        raise ValueError("Select a child folder.")
    ensure_not_symlink(output_root)
    if output_root.exists() and not output_root.is_dir():
        raise ValueError("The selected folder name belongs to a file.")
    index = output_root / "README.md"
    ensure_not_symlink(index)
    if index.exists() and not index.is_file():
        raise ValueError("The output index must be a regular file.")
    return output_root, safe_root_name


def preview_output(parent: Path, folder: str) -> dict[str, object]:
    """Report relative paths only. Existing destinations always need review."""
    receipt = {"preview_version": 1, "target": "archive", "transport": "offline", "sent": False}
    try:
        root, name = validate_output_root(parent, folder)
        index = root / "README.md"
        conflicts: list[str] = []
        if root.exists():
            conflicts.append(name)
            if root.is_dir() and (index.is_symlink() or index.exists()):
                conflicts.append(f"{name}/README.md")
    except (OSError, ValueError, RuntimeError):
        return {
            **receipt,
            "ok": False,
            "code": "invalid_destination",
            "written": False,
            "next": "Choose an existing local directory and a non-empty folder name.",
        }
    return {
        **receipt,
        "ok": not conflicts,
        "code": "destination_exists" if conflicts else "ready",
        "folder": name,
        "index": f"{name}/README.md",
        "conflicts": conflicts,
        "written": False,
        "next": "Choose a fresh folder or back up this one." if conflicts else "Review the folder in Scrawl.",
    }
