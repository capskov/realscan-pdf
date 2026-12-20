"""Build, smoke-test and archive a standalone desktop release."""
from hashlib import sha256
from importlib.metadata import distribution
from pathlib import Path
import os
import platform
import re
import shutil
import subprocess
import sys
import tkinter as tk
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gui_brand import logo

platform_id = os.environ["REALSCAN_PLATFORM"]
mac = platform_id == "macos-arm64"
if mac:
    assert sys.platform == "darwin" and platform.machine() == "arm64"
else:
    assert platform_id == "windows-x64" and sys.platform == "win32" and platform.machine().lower() in ("amd64","x86_64")

def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)

run(sys.executable, "-m", "unittest", "discover", "-v")

icon = Path("RealScanPDF.icns" if mac else "RealScanPDF.ico")
logo().save(icon)
bundle_name = "RealScanPDF.app" if mac else "RealScanPDF"
run(sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--onedir",
    "--name", "RealScanPDF", "--collect-all", "tkinterdnd2", "--icon", str(icon), "realscan_gui.py")
bundle = Path("dist", bundle_name)
binary = bundle / ("Contents/MacOS/RealScanPDF" if mac else "RealScanPDF.exe")
assert binary.is_file()
files = {p.name for p in bundle.rglob("*")}
archive_listing = subprocess.check_output(["pyi-archive_viewer", "-l", str(binary)], text=True)
for name in [*files, archive_listing]:
    if re.search(r"videoio_ffmpeg|libavcodec|libavformat|libavutil|libswscale|libswresample", name, re.I):
        raise RuntimeError("Unexpected FFmpeg payload")
assert "init.tcl" in files and "tk.tcl" in files
run(str(binary.resolve()), "--help", timeout=45)
if mac:
    run("codesign", "--verify", "--deep", "--strict", str(bundle))
notices = Path("release-notices")
wrapper = distribution("tkinterdnd2")
for entry in wrapper.files or ():
    if re.search(r"license|copying|copyright", entry.name, re.I):
        src = wrapper.locate_file(entry)
        if src.is_file():
            dst = notices / "tkinterdnd2" / str(entry)
            dst.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(src,dst)
for name, url in {
    "Tcl": "https://raw.githubusercontent.com/tcltk/tcl/core-8-6-branch/license.terms",
    "Tk": "https://raw.githubusercontent.com/tcltk/tk/core-8-6-branch/license.terms",
    "tkdnd": "https://raw.githubusercontent.com/petasis/tkdnd/master/license.terms",
}.items():
    dst = notices / (name + "-LICENSE")
    run("curl","-fsSL","--retry","2",url,"-o",str(dst))
    assert dst.stat().st_size > 500
with (notices/"SOURCE-LINKS.md").open("a",encoding="utf-8") as f:
    f.write(f"\n- Tcl {tk.Tcl().eval('info patchlevel')} / Tk {tk.TkVersion}: https://www.tcl-lang.org/software/tcltk/download.html\n")
    f.write("- tkinterdnd2 0.4.3 and tkdnd native extension: https://pypi.org/project/tkinterdnd2/0.4.3/ and https://github.com/petasis/tkdnd\n")
stage = Path("desktop-package")
stage.mkdir()
if mac:
    run("ditto", str(bundle), str(stage/bundle_name))
    run("codesign","--verify","--deep","--strict",str(stage/bundle_name))
else:
    shutil.copytree(bundle,stage/bundle_name)
for path in ["LICENSE","THIRD_PARTY.md","docs/DESKTOP.md"]:
    shutil.copy(path,stage)
shutil.copytree(notices,stage/notices.name)
dest = Path("release")
dest.mkdir(exist_ok=True)
output = dest / f"RealScanPDF-v0.1.2-desktop-{platform_id}.zip"
if mac:
    run("ditto","-c","-k","--sequesterRsrc",str(stage),str(output))
else:
    with ZipFile(output,"w",ZIP_DEFLATED) as zipf:
        for path in sorted(stage.rglob("*")):
            if path.is_file():
                zipf.write(path,path.relative_to(stage))
with ZipFile(output) as z:
    assert z.testzip() is None
    assert (f"{bundle_name}/Contents/MacOS/RealScanPDF" if mac else f"{bundle_name}/RealScanPDF.exe") in z.namelist()
with output.open("rb") as f:
    digest = sha256()
    for block in iter(lambda: f.read(1024*1024),b""):
        digest.update(block)
output.with_suffix(".zip.sha256").write_text(f"{digest.hexdigest()}  {output.name}\n",encoding="ascii")
