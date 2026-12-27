#!/usr/bin/env python3
"""Deterministic checks for tracked files (stdlib only).

- JSON files parse.
- SVG files parse as XML.
- Relative links in Markdown and src/href in HTML point to tracked files.
"""
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import unquote

out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout
files = [f for f in out.decode().split("\0") if f]
tracked = set(files)
dirs = {"."}
for f in files:
    d = os.path.dirname(f)
    while d:
        dirs.add(d)
        d = os.path.dirname(d)

MD_LINK = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
FENCE = re.compile(r"```.*?```", re.S)
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def local_target(ref):
    ref = ref.strip()
    if not ref or ref.startswith(("#", "//")) or SCHEME.match(ref):
        return None
    return unquote(ref.split("#", 1)[0].split("?", 1)[0])


def exists(src, target):
    if target.startswith("/"):
        path = os.path.normpath(target.lstrip("/") or ".")
    else:
        path = os.path.normpath(os.path.join(os.path.dirname(src), target))
    return path in tracked or path in dirs


class Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        self.refs += [v for k, v in attrs if k in ("src", "href") and v]


def check(path):
    low = path.lower()
    refs = []
    if low.endswith(".json"):
        with open(path, encoding="utf-8") as fh:
            json.load(fh)
    elif low.endswith(".svg"):
        ET.parse(path)
    elif low.endswith(".md"):
        with open(path, encoding="utf-8") as fh:
            refs = [m.group(1) for m in MD_LINK.finditer(FENCE.sub("", fh.read()))]
    elif low.endswith((".html", ".htm")):
        parser = Refs()
        with open(path, encoding="utf-8") as fh:
            parser.feed(fh.read())
        parser.close()
        refs = parser.refs
    return [f"{path}: missing link target {r}" for r in refs
            if (t := local_target(r)) is not None and not exists(path, t)]


problems = []
for f in files:
    try:
        problems += check(f)
    except Exception as exc:  # parse or decode error
        problems.append(f"{f}: {exc}")

for p in problems:
    print(p, file=sys.stderr)
print(f"checked {len(files)} tracked files, {len(problems)} problems")
sys.exit(1 if problems else 0)
