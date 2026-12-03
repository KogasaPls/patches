#!/usr/bin/env python3
"""Check relative Markdown links and fragments with Pandoc's GFM reader."""

import os
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.anchors = set()
        self.links = []
        html = subprocess.check_output(
            ["pandoc", "--from=gfm", "--to=html5", str(path)], text=True
        )
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.anchors.add(attrs["id"])
        if tag == "a":
            if "name" in attrs:
                self.anchors.add(attrs["name"])
            if "href" in attrs:
                self.links.append(attrs["href"])


def main():
    files = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", "*.md"],
        cwd=ROOT,
    )
    paths = (ROOT / os.fsdecode(name) for name in files.split(b"\0") if name)
    pages = {path: Page(path) for path in paths}
    errors = []
    for path, page in pages.items():
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = (path.parent / unquote(url.path)).resolve() if url.path else path
            if not target.is_relative_to(ROOT) or not target.is_file():
                errors.append(f"{path.relative_to(ROOT)} -> {link}: missing file")
            elif url.fragment and target in pages:
                if unquote(url.fragment) not in pages[target].anchors:
                    errors.append(f"{path.relative_to(ROOT)} -> {link}: missing anchor")
    if errors:
        sys.exit("\n".join(errors))
    print("Local documentation links resolve.")


if __name__ == "__main__":
    main()
