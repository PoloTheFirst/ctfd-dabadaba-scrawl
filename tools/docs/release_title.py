"""Check a proposed stable title, a GitHub release event or an API response."""

import argparse
import json
import os
import re
import sys
from pathlib import Path

STABLE = re.compile(r"v(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")


def require_title(tag, title):
    """Compare the raw strings. Even trailing spaces and newlines are significant."""
    if not isinstance(tag, str) or not STABLE.fullmatch(tag) or title != tag:
        raise ValueError(
            f"Expected a stable vX.Y.Z tag and identical title, got {tag!r} and {title!r}"
        )


def check_payload(data):
    """A draft stable release must already have its final title."""
    if isinstance(data, dict) and "release" in data:
        data = data["release"]
    rows = data if isinstance(data, list) else [data]
    if not rows:
        raise ValueError("No releases supplied")
    for row in rows:
        if not isinstance(row, dict):
            raise TypeError("Expected a GitHub release object")
        if row.get("prerelease") is True:
            continue
        require_title(row.get("tag_name"), row.get("name"))


def check_event():
    if os.environ.get("GITHUB_EVENT_NAME") == "release":
        check_payload(
            json.loads(
                Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8")
            )
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag")
    parser.add_argument("--title")
    parser.add_argument(
        "--json", action="store_true", help="Read GitHub release JSON from stdin"
    )
    args = parser.parse_args()
    try:
        if args.json:
            if args.title is not None or args.tag is not None:
                parser.error("Use either --json or --tag and --title")
            check_payload(json.load(sys.stdin))
        else:
            require_title(args.tag, args.title)
    except (TypeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
