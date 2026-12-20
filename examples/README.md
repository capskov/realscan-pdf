# Reproducible examples · 可复现样例

Two original, fictional single-page vector PDFs supplied for public demonstration. No real engineering file or genuine scan is included. Each pair of simulated results was generated from the same original.

两份供公开演示的单页虚构矢量 PDF。此处不包含真实工程原图或真实扫描件。每种输出都由同一份矢量原稿转换。

```sh
python realscan_pdf.py examples/input-zh.pdf style-1-zh.pdf --preset directional-200
python realscan_pdf.py examples/input-zh.pdf style-2-zh.pdf --preset scan-optics
```

For English replace `zh` with `en`. The contact sheets compare the same PDF-coordinate crop using nearest-neighbor enlargement; browser layout may rescale the displayed image. They are not presented as a 1200% full-page screenshot.
