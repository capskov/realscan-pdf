from __future__ import annotations
"""Desktop preview adapters. Conversion stays in the existing CLI engine."""
from dataclasses import dataclass
import errno
import os
from pathlib import Path
import random
import shutil
from time import perf_counter
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image
import pymupdf

from realscan_pdf import convert

PROFILES = {"directional-200": ("edge", 300), "scan-optics": ("scan-optics", 200)}
ZOOM = 12
QUICK_JPEG_QUALITY = 85


def output_profile(preset, quality):
    mode, native_dpi = PROFILES[preset]
    if quality == "quick":
        return mode, 200, QUICK_JPEG_QUALITY
    if quality == "fine":
        return mode, native_dpi, None
    raise ValueError("Unknown export quality")


@dataclass
class Preview:
    before: Image.Image
    after: Image.Image
    page_count: int
    default_point: tuple | None
    page_seconds: float = 0.0
    page_weights: tuple = ()

    @property
    def export_seconds(self):
        return self.page_seconds * sum(self.page_weights) if self.page_weights else 0.0


def _dark_edges(gray, bounds):
    """Find dark raster pixels that neighbor light paper, excluding crop borders."""
    x,y,r,b = bounds
    tile = gray[y:b,x:r]
    if min(tile.shape,default=0)<5:
        return []
    mid = tile[2:-2,2:-2]
    light = np.maximum.reduce((tile[2:-2,:-4],tile[2:-2,4:],
                              tile[:-4,2:-2],tile[4:,2:-2]))
    yy,xx=np.nonzero((mid<=142)&(light>=202))
    return [(int(px)+x+2,int(py)+y+2) for py,px in zip(yy,xx)]


def random_point(image, words=(), rng=None):
    """Draw a random actual dark/white edge; prefer text bounding boxes."""
    rng=rng or random.SystemRandom()
    gray=np.asarray(image.convert("L"))
    h,w=gray.shape
    for i in rng.sample(range(len(words)),min(len(words),50)):
        x,y,r,b=words[i]
        hit=_dark_edges(gray,(max(0,int(x*w)-2),max(0,int(y*h)-2),
                              min(w,int(r*w)+3),min(h,int(b*h)+3)))
        if hit:
            px,py=rng.choice(hit)
            return px/max(w-1,1),py/max(h-1,1)
    # Scan a downscaled image for candidate tiles, then check the actual raster.
    thumb=image.convert("L")
    thumb.thumbnail((300,300),Image.Resampling.BOX)
    tw,th=thumb.size
    low=np.asarray(thumb)
    hits=_dark_edges(low,(0,0,tw,th))
    for i in rng.sample(range(len(hits)),min(len(hits),80)):
        x,y=hits[i]
        ax,ay=round(x*w/tw),round(y*h/th)
        hit=_dark_edges(gray,(max(0,ax-18),max(0,ay-18),min(w,ax+19),min(h,ay+19)))
        if hit:
            px,py=rng.choice(hit)
            return px/max(w-1,1),py/max(h-1,1)
    # Sparse, very thin ink can disappear in the reduced image.
    for y in range(0,h,256):
        hit=_dark_edges(gray,(0,max(0,y-2),w,min(h,y+258)))
        if hit:
            px,py=rng.choice(hit)
            return px/max(w-1,1),py/max(h-1,1)
    return None


def render_preview(path, page_index, preset, quality="quick"):
    mode, dpi, jpeg = output_profile(preset,quality)
    with TemporaryDirectory(prefix="realscan-preview-") as work:
        one, result = (Path(work)/n for n in ("input.pdf", "output.pdf"))
        with pymupdf.open(path) as src, pymupdf.open() as page_doc:
            if not src.is_pdf or src.needs_pass or not 0 <= page_index < len(src):
                raise ValueError("无法预览此 PDF / PDF is empty, encrypted, or unreadable")
            page_count = len(src)
            page = src[page_index]
            sample_area = page.rect.width * page.rect.height
            weights = tuple((p.rect.width * p.rect.height)/sample_area for p in src)
            words = []
            for a,b,c,d,*_ in page.get_text("words"):
                rect = (pymupdf.Rect(a,b,c,d)*page.rotation_matrix) & page.rect
                if not rect.is_empty and (rect.width*rect.height)>6:
                    words.append((rect.x0/page.rect.width,rect.y0/page.rect.height,
                                  rect.x1/page.rect.width,rect.y1/page.rect.height))
            page_doc.insert_pdf(src, from_page=page_index, to_page=page_index)
            page_doc.save(one)
        # CLI uses seed + 1-based page number. Compensate for the single-page copy.
        start=perf_counter()
        convert(one, result, dpi, mode, 41+page_index, [], {}, 200, preset,jpeg_quality=jpeg)
        seconds=perf_counter()-start
        with pymupdf.open(one) as doc, pymupdf.open(result) as output:
            p = doc[0].get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB, alpha=False, annots=True)
            q = pymupdf.Pixmap(output, output[0].get_images()[0][0])
            before = Image.frombytes("RGB",(p.width,p.height),p.samples)
            after = Image.frombytes("RGB",(q.width,q.height),q.samples)
    if before.size != after.size:
        raise ValueError("Source and processed raster dimensions differ")
    return Preview(before,after,page_count,random_point(before,words),seconds,weights)


def crop_box(size, point, pixels):
    width,height=size
    w,h=min(width,pixels[0]),min(height,pixels[1])
    x,y=round(point[0]*(width-1)),round(point[1]*(height-1))
    a=max(0,min(width-w,x-w//2))
    b=max(0,min(height-h,y-h//2))
    return a,b,a+w,b+h


def detail_images(preview, point, pixels=(17, 14), zoom=ZOOM):
    if not 1 <= zoom <= 30:
        raise ValueError("Zoom outside the supported range")
    rect=crop_box(preview.before.size,point,pixels)
    shape=((rect[2]-rect[0])*zoom,(rect[3]-rect[1])*zoom)
    return [im.crop(rect).resize(shape,Image.Resampling.NEAREST)
            for im in (preview.before,preview.after)]


def export_pdf(path,target,preset,progress=None,quality="quick"):
    """Publish a complete result to a new path; never replace an existing file."""
    target=Path(target)
    if target.exists() or target.resolve()==Path(path).resolve():
        raise FileExistsError("请选择一个新文件名 / Choose a new output filename")
    mode,dpi,jpeg=output_profile(preset,quality)
    with TemporaryDirectory(prefix=".realscan-export-",dir=target.parent) as temp:
        candidate=Path(temp)/"result.pdf"
        convert(path,candidate,dpi,mode,41,[],{},200,preset,progress=progress,jpeg_quality=jpeg)
        try:
            os.link(candidate,target)
        except OSError as exc:
            if exc.errno not in (errno.EXDEV,errno.EPERM,errno.ENOSYS,errno.ENOTSUP):
                raise
            with target.open("xb") as dst:
                try:
                    with candidate.open("rb") as src:
                        shutil.copyfileobj(src,dst)
                except Exception:
                    dst.close()
                    target.unlink(missing_ok=True)
                    raise
    return target
