"""Collect build-identifying data, third-party notices, and source pointers."""
from importlib.metadata import distribution
import platform
from pathlib import Path
import re
import subprocess
import sys
import sysconfig

from cv2 import getBuildInformation

SOURCE = {
    "PyMuPDF": "https://pypi.org/project/PyMuPDF/1.26.5/#files",
    "Pillow": "https://pypi.org/project/Pillow/11.3.0/#files",
    "numpy": "https://pypi.org/project/numpy/2.0.2/#files",
    "opencv-python-headless": "https://pypi.org/project/opencv-python-headless/4.12.0.88/#files",
    "PyInstaller": "https://pypi.org/project/pyinstaller/6.16.0/#files",
}
out = Path("release-notices")
out.mkdir(exist_ok=True)
lines = [
    "# Exact build components and source",
    "",
    f"CPython {platform.python_version()}: https://www.python.org/downloads/release/python-{platform.python_version().replace('.', '')}/",
    "MuPDF 1.26.10: its exact source tarball is an asset on the release page.",
    "PyMuPDF 1.26.5: its exact source distribution is an asset on the release page.",
    "The matching project source and build scripts are provided by the release tag.",
    "",
]
for name, link in SOURCE.items():
    pkg = distribution(name)
    lines.append(f"- {name} {pkg.version}: {link}")
    for file in pkg.files or ():
        if any(re.search(r"^(licen[cs]e|copying|notice|copyright)([-_.]|$)", bit, re.I)
               for bit in file.parts):
            src = pkg.locate_file(file)
            if src.is_file():
                dst = out / name / str(file)
                dst.parent.mkdir(exist_ok=True,parents=True)
                dst.write_bytes(src.read_bytes())
v = platform.python_version()
python_license = next((p for p in (
    Path(sys.base_prefix)/"LICENSE.txt",
    Path(sys.base_prefix)/"LICENSE",
    Path(sysconfig.get_paths()["stdlib"])/"LICENSE.txt",
) if p.is_file()), None)
license_path = out / "CPython-LICENSE"
if python_license:
    license_path.write_bytes(python_license.read_bytes())
else:
    subprocess.run(["curl","-fsSL","--retry","2",
                    f"https://raw.githubusercontent.com/python/cpython/v{v}/LICENSE",
                    "-o",str(license_path)], check=True)
assert license_path.stat().st_size > 1000
build = getBuildInformation()
if re.search(r"FFMPEG:\s+YES", build):
    raise RuntimeError("OpenCV unexpectedly includes FFmpeg")
(out/"OpenCV-build-info.txt").write_text(build,encoding="utf-8")
(out/"SOURCE-LINKS.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
