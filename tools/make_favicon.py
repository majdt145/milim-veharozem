#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Favicon set for Google results + browsers, built from the real logo.

Google shows the site icon next to each search result at 16-26 px, cropped to
a CIRCLE. So the icon is the logo's heart + child + arm only (the text and the
trail of falling puzzle pieces turn to mush at that size), centred and scaled
so every coloured pixel sits inside the circle, on the brand cream.

Reads src/assets/logo.png (transparent), writes to src/assets/icons/:
  brand-96.png    96x96   listed first (Google: multiples of 48px)
  brand-192.png  192x192
  brand-180.png  180x180  apple-touch-icon
  brand.ico      16/32/48 (build.py also copies it to /favicon.ico)

Names are new on purpose: /assets/* is cached immutable for a year, so a
changed icon needs a new filename. Run locally and commit the outputs; the
Vercel build stays stdlib-only.
"""
import math
import os

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = os.path.join(ROOT, "src", "assets", "icons")
CREAM = (252, 238, 224)  # --cream, the brand background
FILL = 0.90              # farthest coloured pixel sits at 90% of the circle's radius

logo = Image.open(os.path.join(ROOT, "src", "assets", "logo.png")).convert("RGBA")
rgba = np.asarray(logo).astype(int)
rgb, alpha = rgba[..., :3], rgba[..., 3]

# Coloured strokes only: the pale cream blob behind the heart and the grey
# floor shadows are low-saturation, so they drop out here.
ink = (alpha > 40) & ((rgb.max(2) - rgb.min(2)) > 45)

# Keep what sits inside the heart (the heart itself, the child, the arm and the
# piece it holds); drop the trail of pieces + shoe on the left and the
# lettering below. The heart is the largest shape.
lab, n = ndimage.label(ndimage.binary_dilation(ink, iterations=2))
boxes = ndimage.find_objects(lab)
sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n + 1))
hy, hx = boxes[int(np.argmax(sizes))]
keep_ids = []
for i, (sy, sx) in enumerate(boxes):
    my, mx = (sy.start + sy.stop) / 2, (sx.start + sx.stop) / 2
    if hy.start <= my <= hy.stop and hx.start <= mx <= hx.stop:
        keep_ids.append(i + 1)
print("kept %d of %d shapes" % (len(keep_ids), n))
keep = np.isin(lab, keep_ids)

# Composite: cream canvas, original logo pixels (with their alpha) inside the
# kept region only.
layer = np.zeros_like(rgba)
layer[keep] = rgba[keep]
mark = Image.new("RGBA", logo.size, CREAM + (255,))
mark.alpha_composite(Image.fromarray(layer.astype("uint8"), "RGBA"))

ys, xs = np.where(keep & (alpha > 40))
cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
reach = math.sqrt(((xs - cx) ** 2 + (ys - cy) ** 2).max())  # farthest ink from centre


def icon(px):
    scale = (px / 2 * FILL) / reach
    big = mark.resize((round(logo.width * scale), round(logo.height * scale)), Image.LANCZOS)
    canvas = Image.new("RGB", (px, px), CREAM)
    canvas.paste(big, (round(px / 2 - cx * scale), round(px / 2 - cy * scale)), big)
    return canvas


icon(96).save(os.path.join(ICONS, "brand-96.png"), "PNG", optimize=True)
icon(192).save(os.path.join(ICONS, "brand-192.png"), "PNG", optimize=True)
icon(180).save(os.path.join(ICONS, "brand-180.png"), "PNG", optimize=True)
icon(256).save(os.path.join(ICONS, "brand.ico"), sizes=[(16, 16), (32, 32), (48, 48)])

for f in ("brand-96.png", "brand-192.png", "brand-180.png", "brand.ico"):
    print("%-14s %6.1f KB" % (f, os.path.getsize(os.path.join(ICONS, f)) / 1024))
