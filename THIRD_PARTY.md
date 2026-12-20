# Third-party components

- PyMuPDF 1.26.5 and MuPDF: AGPL-3.0 / commercial dual license. Build uses their public AGPL distribution. See [PyMuPDF upstream](https://github.com/pymupdf/PyMuPDF/tree/1.26.5) and the [PyMuPDF 1.26.5 package](https://pypi.org/project/PyMuPDF/1.26.5/). Before distributing a bundle, provide the exact corresponding source for its MuPDF build as well as PyMuPDF, along with applicable build scripts and notices; do not assume the project-source ZIP covers them.
- Pillow 11.3.0: [MIT-CMU license](https://github.com/python-pillow/Pillow/blob/11.3.0/LICENSE).
- NumPy 2.0.2: [BSD-3-Clause and bundled notices](https://github.com/numpy/numpy/blob/v2.0.2/LICENSE.txt).
- PyInstaller 6.16.0: [license and bootloader exception](https://github.com/pyinstaller/pyinstaller/blob/v6.16.0/COPYING.txt).
- CPython and any bundled runtime/library notices must also accompany the public binaries.

This project does not incorporate Augraphy or scan-simulator code or example scans.

The optional Scan Optics style uses [OpenCV](https://github.com/opencv/opencv/blob/4.12.0/LICENSE) through the `opencv-python-headless` 4.12.0.88 wheel. The upstream OpenCV license and any bundled notices are separate from the license of this repository. The image-processing logic was adapted from the contributed Style 2 prototype; it uses this project's PyMuPDF PDF handler rather than the prototype's PDFium export path.
