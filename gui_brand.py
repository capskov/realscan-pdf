"""Code-native RealScan PDF app icon."""
from PIL import Image, ImageDraw

def logo(size=256):
    image=Image.new("RGBA",(256,256))
    d=ImageDraw.Draw(image)
    d.rounded_rectangle((5,5,251,251),radius=52,fill="#122746")
    d.rounded_rectangle((62,39,178,217),radius=15,fill="#f6faff")
    d.polygon([(146,39),(178,72),(146,72)],fill="#8eb3d5")
    d.rounded_rectangle((78,84,159,100),radius=4,fill="#253956")
    d.rounded_rectangle((78,112,148,127),radius=4,fill="#253956")
    d.rounded_rectangle((78,151,146,165),radius=4,fill="#253956")
    d.rounded_rectangle((78,179,128,192),radius=3,fill="#7291b3")
    d.rounded_rectangle((45,133,211,144),radius=5,fill="#56d5e9")
    for i,(x,y) in enumerate(((186,155),(199,166),(212,178))):
        d.rounded_rectangle((x,y,x+10,y+10),radius=1,fill=("#56d5e9","#90e4ee","#c5f4f3")[i])
    return image if size==256 else image.resize((size,size),Image.Resampling.LANCZOS)

if __name__=="__main__":
    logo().save("RealScanPDF.ico",sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
    logo().save("RealScanPDF.png")
