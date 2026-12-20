import random
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageDraw
import pymupdf
from gui_preview import output_profile
from gui_preview import crop_box, detail_images, export_pdf, random_point, render_preview


class GuiPreviewTest(unittest.TestCase):
    def test_quality_profiles(self):
        self.assertEqual(output_profile("directional-200","quick"),("edge",200,85))
        self.assertEqual(output_profile("directional-200","fine"),("edge",300,None))
        self.assertEqual(output_profile("scan-optics","fine"),("scan-optics",200,None))

    def test_random_prefers_detail_and_edge_crop_stays_in_bounds(self):
        img=Image.new("RGB",(140,140),"white")
        ImageDraw.Draw(img).line((32,30,85,90),fill="black",width=4)
        u,v=random_point(img,rng=random.Random(7))
        self.assertLess(u,.7)
        self.assertLess(v,.72)
        self.assertEqual(crop_box(img.size,(1.,1.),(14,11)),(126,129,140,140))
        self.assertEqual(crop_box(img.size,(0.,0.),(14,11)),(0,0,14,11))

    def test_previews_match_both_exports_including_rotated_second_page(self):
        with TemporaryDirectory() as d:
            path=Path(d)/"样本.pdf"
            with pymupdf.open() as doc:
                p=doc.new_page(width=180,height=120)
                p.insert_text((22,48),"A2026",fontsize=19)
                p=doc.new_page(width=180,height=120)
                p.insert_text((30,55),"B2026",fontsize=19)
                p.set_rotation(90)
                doc.save(path)
            orig=path.read_bytes()
            for preset in ("directional-200","scan-optics"):
                dst=Path(d)/f"{preset}.pdf"
                expected=render_preview(path,1,preset)
                self.assertEqual(expected.page_count,2)
                self.assertTrue(all(0<=u<=1 for u in expected.default_point))
                self.assertEqual([x.size for x in detail_images(expected,(0,0),(14,11))],[(168,132)]*2)
                export_pdf(path,dst,preset)
                with pymupdf.open(dst) as doc:
                    x=pymupdf.Pixmap(doc,doc[1].get_images()[0][0])
                    self.assertEqual(x.samples,expected.after.tobytes())
                    self.assertEqual(doc[1].get_images(full=True)[0][-2],"DCTDecode")
                    self.assertEqual(doc[1].rect, pymupdf.Rect(0,0,120,180))
                fine=Path(d)/f"{preset}-fine.pdf"
                export_pdf(path,fine,preset,quality="fine")
                with pymupdf.open(fine) as doc:
                    self.assertEqual(doc[1].get_images(full=True)[0][-2],"FlateDecode")
                with self.assertRaises(FileExistsError):
                    export_pdf(path,dst,preset)
            self.assertEqual(orig,path.read_bytes())


if __name__=="__main__": unittest.main()
