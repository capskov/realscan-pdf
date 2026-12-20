# RealScan PDF · 桌面版 / Desktop

Windows x64 or Apple silicon macOS with Python 3.11 and Tk. The CLI remains independent. / Windows 和 Mac 可使用，CLI 仍可独立运行。

```sh
python -m pip install -r requirements-gui.txt
python realscan_gui.py
```

- 顶部默认选中「快速」，直接以 200 DPI 计算并将彩色 JPEG（质量 85、4:4:4）逐页嵌进 PDF。「精细」按风格的原生分辨率导出无损图像：方向墨纹 300 DPI，扫描光学 200 DPI。预览和导出走相同的编码。 / Quick renders directly at 200 DPI and embeds a high-quality RGB JPEG per page. Fine keeps lossless output at the style's native DPI (300 for Directional-200; 200 for Scan Optics).
- 打开或拖入 PDF 后，左边是整页定位，右边是大幅的原稿／处理后局部。默认随机选深色笔画边缘，以 1200% 显示；点击整页改变位置，放大倍率可调。 / Open or drop a PDF. The main panel shows the matching source and processed crop at adjustable 1200% default zoom; click the small page to move it.
- 「方向墨纹」是原默认；选「扫描光学」看更明显的竖向辊轴纹。两种都是仿真预设，不代表特定打印机。 / Select Scan Optics for longer vertical streaks; Directional-200 remains the default.
- 预览后按当前页实测和各页面积估算全册导出耗时。这不是倒计时承诺，页内容复杂度、机器负载和最后保存速度都会影响结果。 / The preview gives a rough whole-document estimate based on measured conversion time and page areas.
- 导出底栏逐页推进，每页完成后更新剩余时间。全部页面处理后显示正在保存，直到完整 PDF 写入成功。不会覆盖原稿或已有输出。 / Export updates progress after each completed page and reports final saving separately. Originals and existing results are never overwritten.
