#!/bin/bash
# Render an SVG to PNG with correct Tamil text shaping, then add the Roteen watermark.
# Usage: bash render.sh input.svg output.png [width_px] [--no-watermark]
# Works in a claude.ai chat (Linux) and on a Mac (Claude Code).
# The watermark (watermark.py) refuses to cover content: keep the bottom-right corner empty.
set -e
IN="$1"; OUT="$2"; W="${3:-1600}"
if [ -z "$IN" ] || [ -z "$OUT" ]; then
  echo "Usage: bash render.sh input.svg output.png [width_px] [--no-watermark]"; exit 1
fi
FONT_URL=https://raw.githubusercontent.com/notofonts/notofonts.github.io/main/fonts/NotoSansTamil/hinted/ttf/NotoSansTamil-Regular.ttf

if [ "$(uname)" = "Darwin" ]; then
  # --- macOS ---
  if ! command -v rsvg-convert >/dev/null 2>&1; then
    echo "ERROR: rsvg-convert is missing. Run roteen-setup.sh (it installs librsvg with Homebrew)."; exit 2
  fi
  if [ ! -f ~/Library/Fonts/NotoSansTamil.ttf ]; then
    echo "Installing Noto Sans Tamil font..."
    mkdir -p ~/Library/Fonts
    curl -sfL -o ~/Library/Fonts/NotoSansTamil.ttf "$FONT_URL" \
      || { echo "ERROR: could not download Noto Sans Tamil font"; exit 3; }
    command -v fc-cache >/dev/null 2>&1 && fc-cache -f >/dev/null 2>&1 || true
  fi
  PY="$HOME/roteen-venv/bin/python"; [ -x "$PY" ] || PY=python3
else
  # --- Linux (claude.ai chat) ---
  if ! command -v rsvg-convert >/dev/null 2>&1; then
    echo "Installing rsvg-convert..."
    (apt-get update -qq && apt-get install -y -qq librsvg2-bin) >/dev/null 2>&1 \
      || { echo "ERROR: could not install rsvg-convert"; exit 2; }
  fi
  if ! fc-list | grep -qi "Noto Sans Tamil"; then
    echo "Installing Noto Sans Tamil font..."
    mkdir -p ~/.fonts
    curl -sfL -o ~/.fonts/NotoSansTamil.ttf "$FONT_URL" && fc-cache -f >/dev/null \
      || { echo "ERROR: could not install Noto Sans Tamil font"; exit 3; }
  fi
  PY=python3
fi

# Render (librsvg shapes Tamil text correctly; cairosvg does not)
rsvg-convert -w "$W" -b white "$IN" -o "$OUT"
echo "Rendered $OUT"

# Roteen logo watermark (bottom-right). Fails if the corner is not empty.
if [ "$4" != "--no-watermark" ]; then
  "$PY" "$(dirname "$0")/watermark.py" "$OUT" || { echo "ERROR: watermark corner not empty in $OUT"; exit 4; }
fi
