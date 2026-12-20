# realscan-pdf

[English](README.md)

**模拟一张干净的 PDF 如何变成扫描件，而不是让它看起来像旧纸。**

## 1200%：先看本项目的实际转换效果

[![realscan-pdf 实际输出：英文数字弧线与汉字笔画转角，两种风格 1200% 对照](examples/realscan-1200.png)](examples/realscan-1200.png)

上下分别是英文数字弧线和汉字转角，左右分别是风格一、二。四格都来自程序实际输出，不是示意图。按同一 300 dpi 基准最近邻放大 12 倍，点击看原尺寸。[与矢量原稿对照：英文](examples/edge-1200-en.png) · [中文](examples/edge-1200-zh.png)。

受激光打印和扫描采样启发的本地 PDF 成像工具。整页看，纸底依然干净；放大看，变化发生在墨迹里：有方向的细墨纹、略深的笔画内沿，以及曲线和斜线边缘的柔和采样台阶。不把页面染黄，也不靠全页模糊。

[设计原理、已实现效果与扩展路线](docs/ROADMAP.md)

## 输入 / 输出对照

![中文样张：矢量原稿、方向墨纹、扫描光学](examples/compare-zh.png)

| 公开虚构样本 | 转换前 | 01 方向墨纹 | 02 扫描光学 |
|---|---|---|---|
| 中文 | [矢量原 PDF](examples/input-zh.pdf) | [转换后 PDF](examples/style-1-zh.pdf) | [转换后 PDF](examples/style-2-zh.pdf) |
| English | [矢量原 PDF](examples/input-en.pdf) | [转换后 PDF](examples/style-1-en.pdf) | [转换后 PDF](examples/style-2-en.pdf) |

[查看英文并排对照](examples/compare-en.png)。全部为数字模拟结果，不是真实扫描件；样张正文中的命令是虚构材料，不是软件用法。

**适用场景：** 矢量 PDF 转扫描风格、图纸合册外观匹配、印前预览、OCR 测试和文档图像增强。[智能体调用说明](AGENTS.md)。

```sh
python -m pip install -r requirements.txt
python realscan_pdf.py 原稿.pdf 输出.pdf --preset directional-200
```

下载免安装命令行包后，Apple Silicon 用 `./realscan-pdf`，Windows x64 在 PowerShell 用 `.\realscan-pdf.exe`，参数相同。

- 默认 `ink`：温和细墨纹；`--mode tone`：只调色调；`--mode edge`：手动边缘风格。
- `--preset directional-200`：另选的方向墨纹风格。短竖向墨纹替代大块云纹，只在合适的笔画边缘局部模拟 200 ppi 采样台阶。默认整页仍为 300 dpi，不做全页模糊，不需要扫描样本。

- `--preset scan-optics`：较明显的纸纹、竖向墨纹、光学采样与锐化、顶边阴影。默认 200 dpi，保持页面不倾斜。
- `--protect 页码:X0,Y0,X1,Y1`：保留指定矩形已渲染的像素，页码从 1 开始，坐标以左上角归一化到 0–1。
- `--reference 图片`：仅用于具备固定标题和纸边位置的样本，提取色调统计，不复制参考内容；不适合任意版式自动校准。

输出是数字处理的副本，不是真实扫描件。它不保留矢量编辑、文字搜索、链接、表单或 PDF 数字签名。请保留原件供存档和正式交付。

## 其他开源工具实跑对照

[![同一份汉字和数字原稿，两个开源工具的实跑局部，1200%](examples/oss-1200.png)](examples/oss-1200.png)

从同一组矢量样张实际运行 [scan-simulator](https://github.com/s1mb1o/scan-simulator) 的 `scan-clean`（只关闭旋转，以对齐裁切）和 [Augraphy](https://github.com/sparkfish/augraphy) 的 `InkBleed`。这只展示具体预设和算子的输出，不代表两款工具调到最佳后的效果。[复现参数](examples/README.md#open-source-reference-runs--开源对照复现)。

### 桌面版

支持 1200% 可调局部预览、整册导出耗时估算和逐页进度。见[桌面版使用说明](docs/DESKTOP.md)。

桌面版默认「快速」200 DPI 直出彩色 JPEG；「精细」保留无损。
