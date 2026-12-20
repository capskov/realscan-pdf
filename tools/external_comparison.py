"""Regenerate the supplemental comparison using optional upstream OSS packages."""
from math import floor
from pathlib import Path
import random

from augraphy import InkBleed
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pymupdf
from scan_simulator import ScanSimulator

ROOT = Path(__file__).resolve().parents[1] / "examples"
scale = 300 / 72
canvas = Image.new("RGB", (2182, 1328), "#eef1f5")
draw = ImageDraw.Draw(canvas)
header = ImageFont.load_default(29)
sub = ImageFont.load_default(23)
draw.text((26, 18), "1200%  /  OPEN-SOURCE REFERENCE RUNS", font=header, fill="#1a2b40")
labels = ("Original vector PDF", "scan-simulator / scan-clean", "Augraphy 8.2.6 / InkBleed")

for row, lang in enumerate(("en", "zh")):
    with pymupdf.open(ROOT / f"input-{lang}.pdf") as doc:
        page = doc[0]
        glyph = page.search_for("2026" if lang == "en" else "东环路雨污")[0]
        x = floor((glyph.x0 + 1) * scale)
        y = floor((glyph.y0 + glyph.height * (.02 if lang == "en" else .37)) * scale)
        pix = page.get_pixmap(dpi=300, alpha=False, colorspace=pymupdf.csRGB)
        src = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 3)
    bgr = cv2.cvtColor(src, cv2.COLOR_RGB2BGR)
    sim = ScanSimulator.from_preset("scan-clean", seed=42)
    for transform in sim.config.transforms:
        if transform.name == "Rotation":
            transform.p = 0
    ref1, _ = sim(bgr.copy())
    random.seed(42)
    np.random.seed(42)
    ref2 = InkBleed()(bgr.copy(), force=True)
    ybase = 100 + row * 615
    draw.text((26,ybase-34), "ENGLISH / NUMERAL EDGE" if lang=="en" else "CHINESE / STROKE CORNER", font=sub, fill="#324c68")
    crop = np.s_[y:y+45,x:x+58]
    assert all(z.shape == bgr.shape and np.any(z[crop] != bgr[crop]) for z in (ref1,ref2)), lang
    for i,(label,result) in enumerate(zip(labels,(bgr,ref1,ref2))):
        px=26+i*716
        draw.text((px,ybase+3),label,font=sub,fill="#1a2b40")
        cropped=Image.fromarray(cv2.cvtColor(result[crop],cv2.COLOR_BGR2RGB))
        canvas.paste(cropped.resize((58*12,45*12),Image.Resampling.NEAREST),(px,ybase+31))
        draw.rectangle((px-1,ybase+30,px+696,ybase+571),outline="#cdd8e4",width=2)
canvas.save(ROOT/"oss-1200.png",optimize=True)
