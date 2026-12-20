# Design & roadmap · 设计与路线

## Positioning · 定位

**Simulate how a clean PDF becomes a scan, not how a page grows old.**

**模拟一张干净的 PDF 如何变成扫描件，而不是让它看起来像旧纸。**

realscan-pdf is a local PDF imaging simulator inspired by laser printing, paper transport and scanner sampling. The first release uses a calibrated approximation, not a device-specific physical model. Its main use is to make a digital insert visually consistent with companion scans; it is also useful for print previews and for testing OCR, denoising and layout analysis. Outputs are labeled as digitally processed. Do not use the tool to create or alter official documents, signatures or seals. Preserve originals.

realscan-pdf 的设计从激光落粉、走纸和光学采样得到启发。首版是经样张对照调校的成像近似，不是对某台设备的物理复刻。除了统一合册时的页面观感，也可用于印前预览，以及 OCR、文档去噪和版面分析测试。输出为标明经数字处理的副本，不用于伪造或篡改正式文件、签名及印章；请保留原件。

## What is implemented · 已实现

| Layer · 层 | Current behavior · 当前行为 |
|---|---|
| Paper · 纸底 | Near-neutral white, with subtle local edge tint in the edge style. No general yellowing or dirt overlay. 保持中性白，边缘风格仅加极轻的局部偏色，不全页泛黄、不叠污渍。 |
| Toner interior · 墨芯 | Fine tonal variation plus short, predominantly vertical texture in the directional preset. The samples showed directionality; its exact hardware origin was not established. 方向预设在较粗笔画内加入短竖向纹理。样张观测到方向性，尚未证实来自哪种硬件。 |
| Stroke rim · 笔画内沿 | Morphological masks darken the inside rim and vary a small amount of coverage near the boundary. This is not a full Kanungo model or a fiber–toner light-transport solver. 用形态学遮罩压深内沿，轻微调整边缘覆盖率；未实现完整 Kanungo 或纸纤维与碳粉的物理光学求解。 |
| Sampling · 采样 | The directional preset mixes box sampling with nearest/bilinear reconstruction on eligible stroke boundaries; it does not blur or lower the DPI of the entire page. 只在合适笔画边缘混合面积采样与近邻、双线性重建，不做全页模糊或全页降分辨率。 |

**Alternate Scan Optics style.** The second preset adds two-scale directional texture, distance-based ink-edge modulation, whole-image effective optical sampling with a mild unsharp step, and explicit lid/side shading. These are tunable approximations rather than measured scanner hardware parameters. The integrated preset does not rotate the sheet or add JPEG artifacts; it preserves size and uses lossless embedded raster output.

**风格二：扫描光学。** 独立选项加入较长方向纹、按距离调制的笔画边缘、全图有效采样和轻锐化，并带顶边和侧缘阴影。这些是成像近似，不是已实测的扫描仪硬件参数。集成版不旋转页面，也不额外模拟 JPEG 压缩，仍按原纸张尺寸写入无损栅格。

## What to build next · 扩展顺序

1. **Build a calibration target before adding more effects.** Print and scan a non-identifying page with blank areas, gradients, CJK strokes, numerals, fine rules and colored marks. Use identical crops at 100% and 1200% viewer zoom. Measure background balance, horizontal/vertical differences within stroke interiors, and preserved thin lines. Change one parameter at a time.
   **先做标定页。** 用同一份无敏感信息的靶标打印和扫描，包括白底、灰阶、汉字、数字、细线和彩色标记。同位置比 100% 和 1200%，测白底、墨芯横纵差和细线保留率，一次只改一个参数。
2. **Separate paper, ink and capture profiles.** Let users choose independently versioned presets and optionally calibrate from local crops. Keep the accepted preset and seed stable. Only introduce real paper texture or paper–ink coupling when paired samples support it.
   **拆开纸、墨和采集配置。** 独立管理预设版本，允许本地选区标定，保证已验收预设和种子兼容。有配对实测再引入真实纸纹与纸墨耦合。
3. **Add capture artifacts only as optional, measured effects.** Profile device-specific edge illumination, lid shadow, slight skew, sensor response or compression separately. They are not features of the base directional preset; default off when unnecessary.
   **把设备缺陷单独做成可选项。** 顶边盖板阴影、侧边光照、微斜、传感器响应与压缩应分别标定，不把它们描述成首版方向预设已具备的功能。
4. **Expand reproducibility and usability.** Publish preset manifests, paired original/output fixtures and crop coordinates. Then expose a batch preview with adjustable parameters, and test on more printers and scanners before claiming device-level fidelity.
   **先可复现，再做易用性。** 随仓发布输入、输出、裁切坐标和预设参数；随后再加批量预览、多设备验证和参数界面。
