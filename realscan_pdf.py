"""Reference-guided paper/ink appearance for a separate PDF viewing copy."""
import argparse
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
import pymupdf

__version__ = "0.1.2"
MODES = ("tone", "ink", "edge")
PRESETS = ("directional-200", "scan-optics")


def tone_profile(refs, preset=None):
    profiles = []
    for path in refs:
        # Input is a local image; these normalized regions suit a centered-title
        # reference. Read neither signature nor stamp patches.
        rgb = np.asarray(Image.open(path).convert("RGB"))
        h, w = rgb.shape[:2]
        ink = rgb[int(.16*h):int(.22*h), int(.18*w):int(.80*w)]
        dark = (ink.max(axis=2) < 145) & (ink.max(axis=2).astype("int16") - ink.min(axis=2) < 32)
        inside = np.asarray(Image.fromarray((dark*255).astype("uint8")).filter(ImageFilter.MinFilter(3))) > 0
        pixels = ink[inside]
        if len(pixels) < 30:
            raise ValueError("Reference title region has too little neutral dark ink for calibration")
        sub = rgb[int(.011*h):int(.041*h), int(.94*w):int(.98*w)]
        white = sub[sub.min(axis=2) > 224]
        if len(white) < 50:
            raise ValueError("Reference edge region has too little clean paper for calibration")
        color = np.median(pixels, axis=0)
        spread = float((np.percentile(pixels[:,1],75)-np.percentile(pixels[:,1],25)) / 2)
        paper = np.percentile(white, 20, axis=0)
        profiles.append(dict(ink=color.tolist(), ink_spread=spread, edge_delta=(255-paper).tolist()))
    if not profiles and preset == "directional-200":
        return dict(ink=[86.5, 97.0, 91.5], ink_spread=7.5, edge_delta=[.5, .5, 2.5])
    if not profiles:
        return dict(ink=[88.,98.,93.], ink_spread=8., edge_delta=[2.,3.,8.])
    return {k: np.median([p[k] for p in profiles], axis=0).tolist() for k in profiles[0]}


def rectangles(raw):
    result = {}
    for item in raw:
        n, coords = item.split(":", 1)
        x0,y0,x1,y1 = (float(t) for t in coords.split(","))
        if not (int(n)>0 and 0<=x0<x1<=1 and 0<=y0<y1<=1):
            raise ValueError("Protected rectangles are N:X0,Y0,X1,Y1, with normalized coordinates")
        result.setdefault(int(n),[]).append((x0,y0,x1,y1))
    return result


def field(w,h,cell,rng,cell_y=None):
    # A small seed grid interpolated to avoid independent salt-and-pepper.
    dy=cell if cell_y is None else cell_y
    grid=rng.normal(128,27,(max(2,(h+dy-1)//dy),max(2,(w+cell-1)//cell)))
    sampled=Image.fromarray(np.clip(grid,0,255).astype("uint8")).resize((w,h),Image.Resampling.BILINEAR)
    return np.asarray(sampled)


def style(image, profile, mode, seed, protected=(), dpi=300, edge_dpi=200):
    orig=np.asarray(image.convert("RGB"))
    h,w=orig.shape[:2]
    rng=np.random.default_rng(seed)
    hi,lo=orig.max(axis=2),orig.min(axis=2)
    colored=(hi-lo)>20
    color_guard=np.asarray(Image.fromarray((colored*255).astype("uint8")).filter(ImageFilter.MaxFilter(5))) != 0
    coverage=np.where(color_guard,0,255-hi).astype("uint8")
    cov_image=Image.fromarray(coverage)
    # A narrow erosion/dilation pair marks only sufficiently thick strokes.
    thick=np.asarray(cov_image.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(9))) / np.float32(255)
    local=np.asarray(cov_image.filter(ImageFilter.MinFilter(3))) / np.float32(255) if mode!="tone" else None
    if mode=="edge":
        outer=np.asarray(cov_image.filter(ImageFilter.MaxFilter(3)))
        inner=np.asarray(cov_image.filter(ImageFilter.MinFilter(3)))
    else:
        outer=inner=None
    fine=field(w,h,2 if mode=="edge" else 3,rng) if mode!="tone" else None
    coarse=field(w,h,18,rng) if mode=="edge" else None
    # Narrow marks extending mostly along Y: left/right neighbors vary more
    # than up/down neighbors. Mix with fine variation, not repeating bands.
    directional=field(w,h,2,rng,7) if mode=="edge" else None
    sampled_square=sampled_soft=None
    if mode=="edge" and edge_dpi and dpi>edge_dpi:
        reduced=cov_image.resize((round(w*edge_dpi/dpi),round(h*edge_dpi/dpi)),Image.Resampling.BOX)
        sampled_square=np.asarray(reduced.resize((w,h),Image.Resampling.NEAREST))
        sampled_soft=np.asarray(reduced.resize((w,h),Image.Resampling.BILINEAR))
    ink=np.array(profile["ink"],dtype="float32")
    spread=np.clip(profile["ink_spread"],3,13)
    out=orig.copy()
    for y in range(0,h,160):
        ys=slice(y,min(y+160,h))
        strength=thick[ys]
        alpha=coverage[ys].astype("float32")/255
        base=orig[ys].astype("float32")
        if fine is not None:
            fluct=np.clip((fine[ys].astype("float32")-128)/28,-2,2)
        if outer is not None:
            f=np.clip((coarse[ys].astype("float32")-128)/36,-1,1)
            maxa=outer[ys]/np.float32(255)
            mina=inner[ys]/np.float32(255)
            # Never erase geometry: small coverage change, no blanket blur.
            alpha2=alpha+.16*strength*(np.maximum(f,0)*(maxa-alpha)+np.minimum(f,0)*(alpha-mina))
            base-=((alpha2-alpha)*255)[...,None]
            alpha=alpha2
        tint=(alpha*(.40+.60*strength))[...,None]*ink[None,None,:]
        base+=tint
        if fine is not None:
            if directional is not None:
                stripe=np.clip((directional[ys].astype("float32")-128)/24,-2,2)
                fluct=1.08*fluct+.72*stripe
            base+=((1.95 if mode=="edge" else 1.0)*spread*fluct*local[ys]*strength)[...,None]
        if mode=="edge":
            # A subtle darker inside rim and slightly mottled fill, never a blur.
            rim=np.clip(strength-local[ys],0,1)*alpha
            base-=(32*rim)[...,None]
            if sampled_square is not None:
                # Emulate the observed 200 ppi edge only. At 300 ppi the mix
                # leaves discernible small steps without square-only blocks.
                sampled=.63*sampled_square[ys]+.37*sampled_soft[ys]
                boundary=np.clip((outer[ys].astype("float32")-inner[ys])/180,0,1)
                shift=.68*(sampled-coverage[ys])*boundary*strength
                base-=shift[...,None]
        # Paper edge shading is deliberately weak and only affects light areas.
        if mode=="edge":
            x=np.arange(w,dtype="float32")/max(w-1,1)
            yy=np.arange(ys.start,ys.stop,dtype="float32")/max(h-1,1)
            amount=(.65*np.exp(-x[::-1]/.025)[None,:]+.35*np.exp(-yy/.028)[:,None])
            mod=np.clip((coarse[ys].astype("float32")-128)/90+.85,.50,1.15)
            delta=np.minimum(np.array(profile["edge_delta"],dtype="float32"),[4,5,12])
            base-=(amount*mod*(1-alpha)**3)[...,None]*delta[None,None,:]
        result=np.clip(np.rint(base),0,255).astype("uint8")
        result[color_guard[ys]]=orig[ys][color_guard[ys]]
        out[ys]=result
    for x0,y0,x1,y1 in protected:
        sl=(slice(int(y0*h),int(np.ceil(y1*h))),slice(int(x0*w),int(np.ceil(x1*w))))
        out[sl]=orig[sl]
    return Image.fromarray(out)


def convert(src,dst,dpi,mode,seed,refs,protect,edge_dpi=200, preset=None, *, progress=None, jpeg_quality=None):
    if jpeg_quality is not None and not 1 <= jpeg_quality <= 100:
        raise ValueError("JPEG quality must be between 1 and 100")
    if mode == "scan-optics" and refs:
        raise ValueError("Reference calibration is not available for scan-optics")
    if mode == "scan-optics":
        try:
            from scan_optics import process_page
        except ImportError as exc:
            raise ValueError("scan-optics requires requirements.txt dependencies") from exc
    references = (dict(ink=[89., 100., 94.], effective_scale=.72)
                  if mode == "scan-optics" else tone_profile(refs,preset))
    if src.resolve()==dst.resolve() or dst.exists():
        raise ValueError("Choose a new output PDF; input and existing outputs are never overwritten")
    if not 120<=dpi<=450:
        raise ValueError("DPI must be between 120 and 450")
    if edge_dpi and not 120<=edge_dpi<=450:
        raise ValueError("Edge DPI must be 0 (disabled) or between 120 and 450")
    with pymupdf.open(src) as original,pymupdf.open() as output:
        if not original.is_pdf or original.needs_pass or len(original)==0:
            raise ValueError("Use a readable, nonempty PDF")
        total = len(original)
        for i,page in enumerate(original,1):
            if page.rect.width*page.rect.height*(dpi/72)**2>45_000_000:
                raise ValueError("Page exceeds the raster pixel limit; lower DPI")
            if mode == "scan-optics" and page.rect.width * page.rect.height * (dpi/72)**2 > 12_000_000:
                raise ValueError("scan-optics is limited to 12 megapixels per page; lower DPI")
            pix=page.get_pixmap(dpi=dpi,colorspace=pymupdf.csRGB,alpha=False,annots=True)
            raw=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
            protected = protect.get(i,())
            if mode == "scan-optics":
                rgb = np.asarray(raw)
                # Keep scan-optics aligned to the original page by default, and
                # preserve localized color and protected regions after resampling.
                result = process_page(rgb, np.random.default_rng(seed+i), max_skew_deg=0)
                colored = (rgb.max(axis=2) - rgb.min(axis=2)) > 20
                guard = np.asarray(Image.fromarray((colored*255).astype("uint8")).filter(ImageFilter.MaxFilter(5))) != 0
                result[guard] = rgb[guard]
                for x0,y0,x1,y1 in protected:
                    sl=(slice(int(y0*pix.height),int(np.ceil(y1*pix.height))),
                        slice(int(x0*pix.width),int(np.ceil(x1*pix.width))))
                    result[sl]=rgb[sl]
                processed=Image.fromarray(result)
            else:
                processed=style(raw,references,mode,seed+i,protected,dpi,edge_dpi)
            image=BytesIO()
            if jpeg_quality is None:
                processed.save(image,format="PNG",compress_level=5)
            else:
                processed.save(image,format="JPEG",quality=jpeg_quality,subsampling=0,
                               optimize=True,dpi=(dpi,dpi))
            result=output.new_page(width=page.rect.width,height=page.rect.height)
            result.insert_image(result.rect,stream=image.getvalue(),keep_proportion=False)
            if progress is not None:
                progress(i,total)
        output.set_metadata({"title":"Appearance-matched viewing copy","producer":f"realscan-pdf {__version__}","subject":"Digitally processed PDF; not a physical scan"})
        output.save(dst,deflate=True)
    return references


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--dpi",type=int,help="Output dpi (default: 200 for scan-optics; 300 otherwise)")
    p.add_argument("--jpeg-quality",type=int,help="Embed one RGB 4:4:4 JPEG per page; omit for lossless output")
    p.add_argument("--version",action="version",version=f"realscan-pdf {__version__}")
    style_group=p.add_mutually_exclusive_group()
    style_group.add_argument("--mode",choices=MODES,help="Manual style (default: ink)")
    style_group.add_argument("--preset",choices=PRESETS,help="Use a tuned style without a reference image")
    p.add_argument("--seed",type=int,default=41)
    p.add_argument("--edge-dpi",type=int,default=200,help="Edge mode sampling grid; 0 disables it (default: 200)")
    p.add_argument("--reference",type=Path,action="append",default=[],help="Local reference RGB image; repeat for more")
    p.add_argument("--protect",action="append",default=[],help="N:X0,Y0,X1,Y1 from top-left, all coordinates 0..1")
    a=p.parse_args()
    try:
        mode = "scan-optics" if a.preset == "scan-optics" else ("edge" if a.preset else a.mode or "ink")
        dpi = a.dpi if a.dpi is not None else (200 if mode == "scan-optics" else 300)
        report=convert(a.input,a.output,dpi,mode,a.seed,a.reference,rectangles(a.protect),a.edge_dpi,a.preset,jpeg_quality=a.jpeg_quality)
    except (OSError,ValueError,RuntimeError) as e:
        p.exit(2,f"realscan-pdf: {e}\n")
    print(json.dumps({"preset":a.preset,"mode":mode,"dpi":dpi,"edge_dpi":a.edge_dpi if mode == "edge" else None,"calibration":report,"jpeg_quality":a.jpeg_quality},ensure_ascii=False))


if __name__=="__main__":
    main()

