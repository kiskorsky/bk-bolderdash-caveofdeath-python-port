#!/usr/bin/env python3
"""Debug helper: dump tiles/levels of your own Cave_Of_Dead.bin as PNG sheets (needs Pillow).
usage: python3 tools/extract.py Cave_Of_Dead.bin [outdir]    -- output is for your own use, do not commit it."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import cave_data
from PIL import Image
PAL = [(0, 0, 0), (40, 60, 255), (40, 220, 60), (240, 50, 40)]
bin_path = sys.argv[1] if len(sys.argv) > 1 else cave_data.find_bin()
out = sys.argv[2] if len(sys.argv) > 2 else '.'
tiles, levels = cave_data.load(bin_path)
def img(rows):
    im = Image.new('RGB', (16, 16))
    for y, r in enumerate(rows):
        for x, c in enumerate(r): im.putpixel((x, y), PAL[int(c)])
    return im
sheet = Image.new('RGB', (len(tiles) * 18, 18), (60, 60, 60))
for i, t in enumerate(tiles): sheet.paste(img(t), (i * 18 + 1, 1))
sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(os.path.join(out, 'tiles.png'))
print('wrote tiles.png;', len(levels), 'levels decoded')
