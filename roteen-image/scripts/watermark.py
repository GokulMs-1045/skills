#!/usr/bin/env python3
"""Add the Roteen logo as a watermark in the bottom-right corner of a PNG.

Usage: python3 watermark.py image.png [more.png ...]

- The logo (../assets/roteen-logo.png) is scaled to 8.75% of the image width
  (70 units in an 800-wide viewBox) with a margin of 2% of the width (16 units).
- Before pasting, the script checks that the corner area is empty (white).
  If any text or drawing is there, it stops with an error and changes nothing,
  so the watermark can never cover content. Move that content and re-render.
- Running it twice on the same file is safe: an already-watermarked image is skipped.
"""
import os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = os.path.join(HERE, "..", "assets", "roteen-logo.png")
SIZE = 0.0875     # logo diameter as a share of image width (70 units of 800)
MARGIN = 0.02     # gap from the right and bottom edges (16 units of 800)
PAD = 0.012       # extra empty space checked around the logo
OPACITY = 0.85    # logo opacity (1 = solid)
MARK_KEY = "roteen-watermark"

def watermark(path):
    im = Image.open(path)
    if im.info.get(MARK_KEY) == "1":
        print(f"{os.path.basename(path)}: already watermarked, skipped"); return
    im = im.convert("RGB"); W, H = im.size
    s = round(W * SIZE); m = round(W * MARGIN); p = round(W * PAD)
    x0, y0 = W - m - s, H - m - s
    # corner check: the logo's square plus a small padding must be (near) white
    region = im.crop((max(0, x0 - p), max(0, y0 - p), W, H)).convert("L")
    dark = sum(1 for v in region.tobytes() if v < 235)
    if dark > 0:
        sys.exit(f"ERROR: {os.path.basename(path)}: {dark} non-white pixels in the bottom-right "
                 f"watermark corner. Keep that corner empty (see SKILL.md section 9) and re-render.")
    logo = Image.open(LOGO).convert("RGBA").resize((s, s), Image.LANCZOS)
    a = logo.getchannel("A").point(lambda v: round(v * OPACITY)); logo.putalpha(a)
    base = im.convert("RGBA"); base.alpha_composite(logo, (x0, y0))
    from PIL.PngImagePlugin import PngInfo
    meta = PngInfo(); meta.add_text(MARK_KEY, "1")
    base.convert("RGB").save(path, pnginfo=meta)
    print(f"{os.path.basename(path)}: watermark added ({s}px at {x0},{y0})")

for f in sys.argv[1:]:
    watermark(f)
