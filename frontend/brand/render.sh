#!/usr/bin/env bash
# Renders the site's icon and share image from the HTML/SVG sources in this folder into
# frontend/public. Uses the Chrome already installed on the machine (headless) and macOS
# `sips`, so the project needs no image library. Run from anywhere:
#   frontend/brand/render.sh
set -euo pipefail

brand_dir="$(cd "$(dirname "$0")" && pwd)"
public_dir="$brand_dir/../public"
chrome="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
work_dir="$(mktemp -d)"
trap 'rm -rf "$work_dir"' EXIT

screenshot() { # <source html> <output png> <width> <height>
  "$chrome" --headless --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
    --virtual-time-budget=5000 --window-size="$3,$4" --screenshot="$2" "file://$1" 2>/dev/null
}

# Share image (Open Graph): 1200x630 is the size every major platform crops to.
screenshot "$brand_dir/og-image.html" "$public_dir/og-image.png" 1200 630

# The icons are rendered large and scaled down: headless Chrome has a minimum window
# size, and a smaller window would crop the icon instead of shrinking it.
screenshot "$brand_dir/icon-square.html" "$work_dir/icon-600.png" 600 600

# Home-screen icon for iOS: 180x180, square (the system rounds the corners).
sips -z 180 180 "$work_dir/icon-600.png" --out "$public_dir/apple-touch-icon.png" >/dev/null

# favicon.ico for clients that ask for /favicon.ico without reading the page's <link>s.
sips -z 32 32 "$work_dir/icon-600.png" --out "$work_dir/icon-32.png" >/dev/null
sips -s format ico "$work_dir/icon-32.png" --out "$public_dir/favicon.ico" >/dev/null

echo "Rendered og-image.png, apple-touch-icon.png and favicon.ico into $public_dir"
