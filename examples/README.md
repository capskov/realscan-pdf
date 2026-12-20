# Reproducible examples · 可复现样例

Two original, fictional single-page vector PDFs supplied for public demonstration. No real engineering file or genuine scan is included. Each pair of simulated results was generated from the same original.

两份供公开演示的单页虚构矢量 PDF。此处不包含真实工程原图或真实扫描件。每种输出都由同一份矢量原稿转换。

```sh
python realscan_pdf.py examples/input-zh.pdf style-1-zh.pdf --preset directional-200
python realscan_pdf.py examples/input-zh.pdf style-2-zh.pdf --preset scan-optics
```

For English replace `zh` with `en`. The contact sheets compare the same PDF-coordinate crop using nearest-neighbor enlargement; browser layout may rescale the displayed image. They are not presented as a 1200% full-page screenshot.

## Open-source reference runs · 开源对照复现

[scan-simulator](https://github.com/s1mb1o/scan-simulator/tree/5befedffa2c43cca599887d512785322b4b0f3c6) at commit `5befedf`, preset `scan-clean`, seed 42. Rotation is disabled to keep identical pixel coordinates. [Augraphy](https://github.com/sparkfish/augraphy) 8.2.6, only the `InkBleed` augmentation with default parameters and seeds set to 42. We do not compare whole-tool capability or optimized presets.

两款开源工具都读同一份矢量样本的 300 dpi RGB 栅格。scan-simulator 使用原 `scan-clean` 预设，只关旋转以保持同位置裁切；Augraphy 只运行默认 `InkBleed`。两者都固定种子 42，输出只做裁切和 12 倍最近邻放大，没有额外滤镜。

To reproduce, use a separate Python 3.11 environment with both upstream packages and this project's PDF rendering dependencies, then run `python tools/external_comparison.py`. They are not runtime dependencies of realscan-pdf.
