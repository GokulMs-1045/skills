#!/usr/bin/env python3
"""Embed every local image referenced in Markdown files as a base64 data URI.

Usage: python3 embed_images.py file1.md [file2.md ...]

- Finds image references like ![alt](path) and [![alt](path)](path) whose path
  is a local file (relative to the .md file), and replaces them with a plain
  ![alt](data:image/png;base64,...).
  The click-through link wrapper is dropped, because a data URI link opens nothing useful.
- Optimises PNGs first (max 1200 px wide, 256-colour palette), which keeps text
  sharp and makes the file 3-5x smaller.
- Prints the size of each file and exits with an error if an image is missing.
"""
import base64, io, os, re, sys
from PIL import Image

MAX_W = 1200

def to_data_uri(path):
    im = Image.open(path).convert("RGB")
    if im.width > MAX_W:
        im = im.resize((MAX_W, round(im.height * MAX_W / im.width)), Image.LANCZOS)
    im = im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

LINKED = re.compile(r'\[!\[([^\]]*)\]\(([^)\s]+)\)\]\([^)\s]+\)')
PLAIN = re.compile(r'!\[([^\]]*)\]\(((?!data:)[^)\s]+)\)')

def embed(md_path):
    base = os.path.dirname(os.path.abspath(md_path))
    s = open(md_path, encoding="utf-8").read()
    def repl(m):
        alt, src = m.group(1), m.group(2)
        if src.startswith(("data:", "http://", "https://")):
            return f"![{alt}]({src})"
        p = os.path.join(base, src)
        if not os.path.exists(p):
            sys.exit(f"ERROR: image not found for {md_path}: {src}")
        return f"![{alt}]({to_data_uri(p)})"
    s = LINKED.sub(repl, s)
    s = PLAIN.sub(repl, s)
    open(md_path, "w", encoding="utf-8").write(s)
    print(f"{os.path.basename(md_path)}: {os.path.getsize(md_path)/1024:.0f} KB")

for f in sys.argv[1:]:
    embed(f)
