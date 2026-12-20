# Agent quick start / 智能体入口

realscan-pdf is an offline CLI for PDF scan simulation (PDF 仿扫描 / 矢量 PDF 转扫描风格). It models toner grain and scanner sampling rather than an aged-paper overlay. It is not an OCR engine, PDF editor, real scanner driver, or document authentication tool.

- Install Python 3.11 and run `python -m pip install -r requirements.txt`.
- Inspect `python realscan_pdf.py --help`; pass existing input and a new output path.
- `python realscan_pdf.py input.pdf output.pdf --preset directional-200` is the sharper, local-edge style.
- `python realscan_pdf.py input.pdf output.pdf --preset scan-optics` is the softer, stronger scan-sampling style.
- For comparison use the original PDFs and equivalent output crops in [examples](examples/README.md). [English documentation](README.md) · [中文说明](README.zh-CN.md) · [Design](docs/ROADMAP.md).
- Before submitting a change run `python -m unittest discover -v` and `python tools/smoke_binary.py python realscan_pdf.py`. Do not upload private input documents or change the visual behavior of an existing preset silently.
