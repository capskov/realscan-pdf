"""Drive the CLI binary on a wholly synthetic fixture."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import pymupdf


def verify(command):
    subprocess.run([*command, "--version"], check=True)
    subprocess.run([*command, "--help"], check=True)
    with TemporaryDirectory(prefix="realscan-smoke-") as folder:
        src = Path(folder) / "Fixture 输入.pdf"
        dst = Path(folder) / "Fixture 输出.pdf"
        with pymupdf.open() as pdf:
            a = pdf.new_page(width=360, height=240)
            a.insert_text((32, 81), "SAMPLE 110 kV", fontsize=28)
            a.draw_rect((36, 105, 106, 124), fill=(.8, .2, .2), color=None)
            a.draw_line((36, 138), (330, 138), width=0.35)
            pdf.new_page(width=240, height=360)
            pdf.save(src)
        before = src.read_bytes()
        r = subprocess.run([*command, str(src), str(dst), "--preset", "directional-200"],
                           check=True, capture_output=True, encoding="utf-8")
        result = json.loads(r.stdout)
        assert result["mode"] == "edge" and result["edge_dpi"] == 200
        assert result["calibration"]["ink"] == [86.5, 97., 91.5]
        with pymupdf.open(dst) as out:
            assert [tuple(p.rect) for p in out] == [(0, 0, 360, 240), (0, 0, 240, 360)]
            assert all(len(p.get_images()) == 1 and not p.get_text().strip() for p in out)
            assert "not a physical scan" in out.metadata["subject"]
        optics = Path(folder) / "Optics 输出.pdf"
        r = subprocess.run([*command, str(src), str(optics), "--preset", "scan-optics", "--protect", "1:0.08,0.43,0.32,0.55"],
                           check=True, capture_output=True, encoding="utf-8")
        assert json.loads(r.stdout)["dpi"] == 200
        with pymupdf.open(optics) as out, pymupdf.open(src) as original:
            assert len(out) == len(original) and out[0].rect == original[0].rect
            embedded = pymupdf.Pixmap(out, out[0].get_images()[0][0])
            raster = original[0].get_pixmap(dpi=200, colorspace=pymupdf.csRGB)
            col, row = int(65 * 200 / 72), int(113 * 200 / 72)
            assert raster.pixel(col, row) == embedded.pixel(col, row)
        assert src.read_bytes() == before
        r = subprocess.run([*command, str(src), str(dst)], capture_output=True)
        assert r.returncode != 0
    print("CLI smoke test passed")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: smoke_binary.py BINARY [SOURCE_SCRIPT]")
    verify(sys.argv[1:])
