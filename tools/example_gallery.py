"""Regenerate the README contact sheets from the published PDF examples."""
from pathlib import Path

import pymupdf
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1] / "examples"
LABELS = ("Original vector PDF", "01  Directional-200", "02  Scan optics")


def image(doc, page_dpi, clip=None):
    p = doc[0].get_pixmap(dpi=page_dpi, clip=clip, alpha=False, colorspace=pymupdf.csRGB)
    return Image.frombytes("RGB", (p.width, p.height), p.samples)


hero_rows = []

for lang, target in (("en", "Physical Print"), ("zh", "东环路雨污")):
    files = [ROOT / f"input-{lang}.pdf"] + [ROOT / f"style-{n}-{lang}.pdf" for n in (1, 2)]
    with pymupdf.open(files[0]) as a:
        area = a[0].search_for(target)[0]
        x, y = area.x0, area.y0
        clip = pymupdf.Rect(x - 2, y - 2, x + 45, y + 26)
        clip &= a[0].rect
    canvas = Image.new("RGB", (1200, 870), "#edf1f5")
    pen = ImageDraw.Draw(canvas)
    try:
        title = ImageFont.load_default(25)
        ui = ImageFont.load_default(17)
    except TypeError:
        title = ui = ImageFont.load_default()
    pen.text((26, 21), f"REALSCAN PDF   /   {lang.upper()} SYNTHETIC DEMO", font=title, fill="#1a2b40")
    for idx, (path, label) in enumerate(zip(files, LABELS)):
        bx = 25 + idx * 390
        pen.rounded_rectangle((bx, 68, bx + 370, 843), 12, fill="white", outline="#cdd8e4")
        pen.text((bx + 15, 85), label, font=ui, fill="#1a2b40")
        with pymupdf.open(path) as doc:
            page = image(doc, 125)
            page.thumbnail((345, 507), Image.Resampling.LANCZOS)
            px = bx + (370 - page.width)//2
            canvas.paste(page, (px, 119))
            pen.rectangle((px,119,px+page.width,119+page.height),outline="#cdd8e4")
            detail = image(doc, 300, clip)
            detail.thumbnail((350,200))
            detail = detail.resize((detail.width * 2, detail.height * 2), Image.Resampling.NEAREST)
            detail.thumbnail((350, 180), Image.Resampling.NEAREST)
            pen.text((bx + 15, 635), "Same title crop / nearest-neighbor zoom", font=ui, fill="#324c68")
            px = bx + (370-detail.width)//2
            canvas.paste(detail, (px, 658))
    canvas.save(ROOT / f"compare-{lang}.png", optimize=True)

    # The zoom comparison uses identical PDF coordinates and the same base render
    # grid in all three columns. No post-zoom interpolation or retouching.
    from math import floor
    fit = 300 / 72
    letter = {"en": "2026", "zh": "东环路雨污"}[lang]
    with pymupdf.open(files[0]) as doc:
        matches = doc[0].search_for(letter)
        target = matches[0]
        sx = floor((target.x0 + (1 if lang == "en" else 1)) * fit)
        sy = floor((target.y0 + target.height * (.02 if lang == "en" else .37)) * fit)
    rect = pymupdf.Rect(sx/fit, sy/fit, (sx+58)/fit, (sy+45)/fit)
    panels = Image.new("RGB", (2208, 680), "#edf1f5")
    dd = ImageDraw.Draw(panels)
    header = ImageFont.load_default(29)
    sub = ImageFont.load_default(23)
    dd.text((24, 14), "1200% EDGE DETAIL  /  SAME PDF COORDINATES", font=header, fill="#1a2b40")
    outputs = []
    for i, (path, label) in enumerate(zip(files, LABELS)):
        pos = 24 + i * 730
        dd.text((pos, 60), label, font=sub, fill="#324c68")
        with pymupdf.open(path) as d:
            z = image(d, 300, rect)
        panel = z.resize((z.width * 12, z.height * 12), Image.Resampling.NEAREST)
        if i:
            outputs.append(panel)
        panels.paste(panel, (pos, 100))
        dd.rectangle((pos-1,99,pos+panel.width,100+panel.height),outline="#cdd8e4",width=2)
    panels.save(ROOT / f"edge-1200-{lang}.png", optimize=True)

    hero_rows.append((lang, outputs))

hero = Image.new("RGB", (1465, 1328), "#edf1f5")
draw = ImageDraw.Draw(hero)
draw.text((26, 18), "REALSCAN-PDF  /  ACTUAL OUTPUT AT 1200%", font=header, fill="#1a2b40")
for row, (lang, outputs) in enumerate(hero_rows):
    y = 100 + row * 615
    draw.text((26, y-34), "ENGLISH / NUMERAL EDGE" if lang == "en" else "CHINESE / STROKE CORNER", font=sub, fill="#324c68")
    for col, panel in enumerate(outputs):
        x = 26 + col * 716
        draw.text((x, y+3), LABELS[col+1], font=sub, fill="#1a2b40")
        hero.paste(panel, (x, y+31))
        draw.rectangle((x-1, y+30, x+panel.width, y+31+panel.height), outline="#cdd8e4", width=2)
hero.save(ROOT / "realscan-1200.png", optimize=True)
