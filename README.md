# realscan-pdf

[简体中文](README.zh-CN.md)

**Simulate how a clean PDF becomes a scan, not how a page grows old.**

A local image-processing engine inspired by laser printing and optical sampling. At page scale the paper stays clean. Zoom in and the differences are in the ink: directional fine grain, a slightly darker inner rim, and soft sampling steps along curved and diagonal strokes. No sepia wash or blanket blur.

## 1200%: the edge, not the whole page

[![Original and both converted styles at 12×](examples/edge-1200-en.png)](examples/edge-1200-en.png)

Same title-region coordinates, rendered on the same 300 dpi grid and enlarged 12× without smoothing. Click the image for the full-resolution crop. [Chinese glyph crop](examples/edge-1200-zh.png).

[Design, supported effects, and roadmap](docs/ROADMAP.md)

## Before / after

![English sample: vector source, directional ink, and scan optics](examples/compare-en.png)

| Public synthetic sample | Original | 01 Directional ink | 02 Scan optics |
|---|---|---|---|
| English | [Vector PDF](examples/input-en.pdf) | [Processed PDF](examples/style-1-en.pdf) | [Processed PDF](examples/style-2-en.pdf) |
| 中文 | [Vector PDF](examples/input-zh.pdf) | [Processed PDF](examples/style-1-zh.pdf) | [Processed PDF](examples/style-2-zh.pdf) |

[Open Chinese side-by-side preview](examples/compare-zh.png). These are digital simulations, not actual scans. CLI parameters printed inside the fixtures belong to the fictitious brief; use this README for actual commands.

**Use cases:** PDF scan simulation, print-and-scan preview, scan-style PDF conversion, and document-image augmentation for OCR benchmarking. [Agent CLI quick start](AGENTS.md).

## Quick start

```sh
python -m pip install -r requirements.txt
python realscan_pdf.py input.pdf output.pdf --preset directional-200
```

A release binary can be used in place of `python realscan_pdf.py`: `./realscan-pdf` on Apple silicon or `.\realscan-pdf.exe` in Windows PowerShell. The CLI does not need a GPU and makes no network requests during conversion.

| Style | Effect |
| --- | --- |
| Default / `--mode ink` | Neutral ink with subtle fine variation |
| `--mode tone` | Tone matching without added ink variation |
| `--mode edge` | Manual edge styling with the general built-in palette |
| `--preset directional-200` | Short directional ink grain and a 200 ppi sampling grid applied only around eligible stroke edges; the page still renders at 300 dpi by default |

| `--preset scan-optics` | Optional, more noticeable paper texture, longer vertical grain, optical sampling, sharpening and an upper-edge shadow. Defaults to 200 dpi. |

Use `--dpi` (120–450) to set the output resolution, `--edge-dpi 0` to disable edge resampling, and `--seed` for repeatable texture. `--protect PAGE:X0,Y0,X1,Y1` keeps the rendered pixels of a region unchanged (1-based page number and coordinates normalized from the top-left). For the manual and directional styles, `--reference IMAGE` calibrates only tone statistics from fixed patches on a centered-title reference. It does not transfer image content; the preset does not require a reference file.

## Output limits

Originals and existing output paths are not overwritten. The result does not retain vector editability, searchable text, links, forms or cryptographic signatures. Preserve the original PDF for archival and official delivery. Do not present a processed copy as a physical scan. Use public, synthetic examples when sharing bug reports.

## Build

```sh
python -m pip install -r requirements-build.txt
python -m unittest discover -v
python -m PyInstaller --clean --noconfirm --onefile --name realscan-pdf realscan_pdf.py
```

The Actions workflow builds and smoke-tests Apple silicon and Windows x64 packages on their respective operating systems. First-release builds are not notarized or Windows publisher-signed.
