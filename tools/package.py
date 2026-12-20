"""Archive the tested CLI and a matching copy of our source."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile

name, input_path = sys.argv[1:]
binary = Path(input_path)
dest = Path("release")
dest.mkdir(exist_ok=True)
out = dest / (name + ".zip")
source = dest / (name + "-source.zip")
subprocess.run(["git", "archive", "--format=zip", "-o", str(source), "HEAD"], check=True)
with ZipFile(out, "w", ZIP_DEFLATED) as z:
    z.write(binary, "realscan-pdf/" + binary.name)
    for doc in ("README.md", "README.zh-CN.md", "CHANGELOG.md", "LICENSE", "THIRD_PARTY.md"):
        z.write(doc, "realscan-pdf/" + doc)
    for item in sorted(Path("examples").iterdir()):
        if item.suffix in (".pdf", ".png", ".md"):
            z.write(item, "realscan-pdf/examples/" + item.name)
    z.write("docs/ROADMAP.md", "realscan-pdf/docs/ROADMAP.md")
    for item in sorted(Path("release-notices").rglob("*")):
        if item.is_file():
            z.write(item, "realscan-pdf/" + item.as_posix())
for z in (out, source):
    with ZipFile(z) as archive:
        if archive.testzip() is not None:
            raise RuntimeError(f"Archive CRC check failed: {z}")
    with z.open("rb") as f:
        digest = sha256()
        for block in iter(lambda: f.read(1024*1024), b""):
            digest.update(block)
    z.with_suffix(".zip.sha256").write_text(f"{digest.hexdigest()}  {z.name}\n", encoding="ascii")
