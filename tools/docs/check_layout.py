"""Check the reader-facing Markdown contract without a network connection."""

import json
import re
from pathlib import Path

SECTIONS = ["Added", "Changed", "Fixed", "Removed", "Tests", "Verified", "Known limitations"]
GUIDES = ("README.md", "STATUS.md", "VERSIONS.md", "FILE_INDEX.md")


def verify(root: Path) -> None:
    def read(path: str) -> str:
        return (root / path).read_text(encoding="utf-8")

    version = json.loads(read("docs/_meta/versions.json"))["current"]
    home = read("README.md")
    rows = re.findall(r"<tr>(.*?)</tr>", home.partition("</table>")[0], re.S)
    if (
        home.count('<h1 align="center">') != 1
        or '<p align="center"><strong>' not in home
        or home.count("img.shields.io/badge/") != 3
        or version.replace("-", "--") not in home
        or len(rows) != 2
        or any(row.count('<td width="50%"') != 2 for row in rows)
        or "docs/README.md" not in home
        or "CHANGELOG.md" not in home
    ):
        raise ValueError("README.md needs a title, purpose, three badges, two paired rows and guide links")

    release = re.search(r"https://github\.com/[\w.-]+/[\w.-]+/releases/tag/[\w.-]+", home)
    if release is None:
        raise ValueError("Link to the published release or handout from README.md")
    for file in GUIDES:
        page = read("docs/" + file)
        header = page.split("\n\n", 3)
        url = release.group()
        tag = url.rsplit("/", 1)[-1]
        label = "Index" if tag.startswith("handouts-") else "Source"
        expected = f"[GitHub Latest · {tag}]({url}) · [{label} {version}](../README.md)"
        if (
            not page.startswith('<h1 align="center">')
            or '<p align="center"><a href="../README.md">Home</a>' not in page
            or any(f'href="{name}"' not in page for name in GUIDES if name != file)
            or len(header) < 3
            or header[2] != expected
        ):
            raise ValueError(f"Check navigation, version and release link in docs/{file}")
    if "| Task | Guide |" not in read("docs/README.md"):
        raise ValueError("Provide a task table in docs/README.md")
    notes = read("CHANGELOG.md")
    if (
        not notes.startswith(f"## v{version} (")
        or not re.search(r"\n[^\n]+\n---+\n\n### Added\n", notes)
        or re.findall(r"^### (.+)$", notes, re.M) != SECTIONS
    ):
        raise ValueError("Check the current version, outcome heading and seven changelog sections")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parents[2])
