"""Render the reader-facing pages from the catalog and verified release metadata."""

import json
import re
from pathlib import Path

from release_title import check_event, require_title


def details(label, text):
    return f"<details>\n<summary>{label}</summary>\n\n{text.strip()}\n\n</details>"


def render_pages(outputs, root):
    check_event()
    data = json.loads((Path(root) / "docs/_meta/reader.json").read_text(encoding="utf-8"))
    tag = data["tag"]
    require_title(tag, data["title"])
    base = data["repository"]
    release = f"{base}/releases/tag/{tag}"
    if release not in (Path(root) / "README.md").read_text(encoding="utf-8"):
        raise ValueError("Link the verified stable release in README.md")
    readme = (Path(root) / "README.md").read_text(encoding="utf-8")
    if readme.count('<h1 align="center">') != 1 or readme.count('<td width="50%"') < 4:
        raise ValueError("Keep one centered title and two or more side-by-side feature rows")
    version = next(
        (Path(root) / p).read_text(encoding="utf-8").strip()
        for p in ("version.txt", "gradle/android-version.txt")
        if (Path(root) / p).is_file()
    )
    registry = json.loads((Path(root) / "docs/_meta/versions.json").read_text(encoding="utf-8"))
    code = next(v["versionCode"] for v in registry["versions"] if v["id"] == version)
    project = data["project"]
    commit = data["commit"]
    source = f"[Source {version}](../README.md)"
    latest = f"[GitHub Latest · {tag}]({release})"
    nav = {
        "README": "Guides",
        "STATUS": "Release guide",
        "VERSIONS": "Versions",
        "FILE_INDEX": "Files",
    }

    def page(key, body):
        links = " · ".join(f'<a href="{k}.md">{v}</a>' for k, v in nav.items() if k != key)
        outputs[f"docs/{key}.md"] = (
            f'<h1 align="center">{project} · {nav[key]}</h1>\n\n'
            f'<p align="center"><a href="../README.md">Home</a> · {links}</p>\n\n'
            f"{latest} · {source}\n\n{body.strip()}\n"
        )

    targets = ["| Task | Guide |", "| --- | --- |"]
    for task, label, path in data["guides"]:
        targets.append(f"| {task} | [{label}]({path}) |")
    targets.extend(
        [
            "| Compare releases | [Version map](VERSIONS.md) |",
            "| Find a file | [File index](FILE_INDEX.md) |",
        ]
    )
    directory = ["## Start here", "\n".join(targets), "## Reference"]
    groups = re.split(r"^## (.+)$", outputs["docs/README.md"], flags=re.MULTILINE)
    for heading, group in zip(groups[1::2], groups[2::2], strict=True):
        if group.strip():
            label = heading.strip().replace("-", " ").capitalize()
            directory.append(details(label, group))
    directory += [
        "## Maintain the guides",
        (
            "Update the release record in `docs/_meta/reader.json` after verifying GitHub Latest. "
            "Run `python3 tools/docs/manage.py refresh` and then `python3 tools/docs/manage.py check`. "
            "The catalog tracks files in Git. Stage new guides before refreshing it."
        ),
        (
            "Use the stable tag alone as the release title. Put the project name and summary in the body. "
            "Check a proposed title first, then check the actual GitHub record after publication."
        ),
        (
            "```sh\n"
            f"python3 tools/docs/release_title.py --tag {tag} --title {tag}\n"
            "gh api repos/{owner}/{repo}/releases/latest | python3 tools/docs/release_title.py --json\n"
            "```"
        ),
    ]
    page("README", "\n\n".join(directory))
    status = outputs["docs/STATUS.md"].split("\n", 1)[1].strip()
    status = re.sub(r"^Generated[^\n]*\n+", "", status).strip()
    status = re.sub(r"^## ", "### ", status, flags=re.MULTILINE)
    if data.get("history_link"):
        status = (
            "The [original status records](_meta/status.json) cover earlier builds, "
            "signing checks, website changes and open work. See the "
            "[installation guide](guides/INSTALL.md) for current upgrade instructions."
        )
    actions = [
        f"## {tag}",
        data["summary"],
        (
            f"[Release notes and downloads]({release}) · [Tagged files]({base}/tree/{tag}) · "
            f"[History]({base}/commits/{commit}/)"
        ),
        "## Getting started",
        "\n".join(f"{i}. {step}" for i, step in enumerate(data["steps"], 1)),
        data["recovery"],
    ]
    actions.append(f"Source **{version}** · Build **{code}**")
    if data.get("preview") == version:
        actions.append(f"Source **{version}** is a preview. For stable installation, use {tag}.")
    elif f"v{version}" != tag:
        actions.append(
            f"Unreleased source changes are tracked separately from GitHub Latest. Use the tagged files above to reproduce {tag}."
        )
    if data["downloads"]:
        sized = all("size" in item for item in data["downloads"])
        files = ["| Attached file | Bytes |", "| --- | ---: |"] if sized else []
        for item in data["downloads"]:
            url = f"{base}/releases/download/{tag}/{item['name']}"
            link = f"[`{item['name']}`]({url})"
            files.append(f"| {link} | {item['size']:,} |" if sized else f"- {link}")
        actions += ["## Downloads", "\n".join(files)]
    else:
        actions.append("This release has no attached packages. Use the tagged files for a source checkout.")
    actions += [
        "## Project records",
        "[Working notes](../CHANGELOG.md) · [Version history](VERSIONS.md)",
        details("Earlier reviews, test scope and outstanding work", status),
    ]
    page("STATUS", "\n\n".join(actions))
    for key in ("VERSIONS", "FILE_INDEX"):
        text = outputs[f"docs/{key}.md"]
        start = re.search(r"^\|", text, re.MULTILINE)
        if not start:
            raise ValueError(f"Expected a table in {key}")
        table = re.sub(r"\|\n\n+(?=\|)", "|\n", text[start.start() :])
        lead = (
            "Compare source versions, build codes and their supporting records."
            if key == "VERSIONS"
            else "Find a document by path. The [catalog](_meta/catalog.json) records its exact size and SHA-256."
        )
        page(key, lead + "\n\n" + table)
    return outputs
