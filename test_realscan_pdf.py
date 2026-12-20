import tempfile,unittest
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import pymupdf
from realscan_pdf import style,convert,tone_profile

class Smoke(unittest.TestCase):
    def test_ink_preserves_protected_region_and_red(self):
        image=Image.new('RGB',(360,240),'white')
        d=ImageDraw.Draw(image); d.rectangle((60,60,115,160),fill='black')
        d.rectangle((160,60,215,160),fill='#d72920')
        d.rectangle((270,65,283,170),fill='black')
        args=(image,tone_profile([]),'edge',42,[(.73,.20,.85,.8)])
        result=np.array(style(*args))
        self.assertTrue(np.array_equal(result,np.array(style(*args))))
        self.assertTrue(np.array_equal(result[60:161,160:216],np.array(image)[60:161,160:216]))
        self.assertTrue(np.array_equal(result[65:171,270:284],np.array(image)[65:171,270:284]))
        self.assertGreater(result[100,80,0],25)
        self.assertEqual(result[200,180,0],255)

    def test_pdf_dimensions_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'in.pdf';dst=Path(d)/'out.pdf'
            with pymupdf.open() as x:
                x.new_page(width=1191,height=842); x.new_page(width=595,height=842); x.save(src)
            before=src.read_bytes()
            convert(src,dst,120,'tone',3,[],{})
            with pymupdf.open(dst) as y:
                self.assertEqual([tuple(p.rect) for p in y],[(0,0,1191,842),(0,0,595,842)])
            self.assertEqual(src.read_bytes(),before)
            with self.assertRaises(ValueError):convert(src,dst,120,'tone',3,[],{})

if __name__=='__main__':unittest.main()

