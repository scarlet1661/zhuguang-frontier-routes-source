"""Letterpress for the first-haul fleet. Red Falcon, K series.
The ship's registry is a punch drawing (100 units high). Variable Chinese is
Noto Sans SC. Use the open type originals already distributed with the project.
"""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
from PIL import Image,ImageDraw,ImageFont,ImageOps

ROOT=Path(__file__).resolve().parents[3]/'Starship-Interior/assets/fonts'
SC='NotoSansSC.ttf'
LATIN='BarlowSemiCondensed-SemiBold.ttf'
SOURCES={SC:'a3041811a78c361b1de50f953c805e0244951c21c5bd412f7232ef0d899af0da',
         LATIN:'bd299f4bc5b44d30be8d42e9bad3a5df7d66af1cd55d0ed72a8b8916360a1424'}

@lru_cache
def stock(file):
    path=ROOT/file
    if sha256(path.read_bytes()).hexdigest()!=SOURCES[file]:raise ValueError(file+' changed')
    return str(path)

@lru_cache(maxsize=32)
def face(size,weight=670,latin=False):
    f=ImageFont.truetype(stock(LATIN if latin else SC),size)
    if not latin:f.set_variation_by_axes([weight])
    return f

def register():
    # A common 14-unit stroke, cut-back corners following the pressure door.
    # Both sides get one die. Do not cut bars through the strokes.
    im=Image.new('L',(255*5,500))
    d=ImageDraw.Draw(im)
    def shape(p,k=255):d.polygon([(round(x*5),round(y*5))for x,y in p],k)
    shape([(0,0),(16,0),(16,49),(53,0),(73,0),(41,42),(74,100),(55,100),
           (30,56),(16,74),(16,100),(0,100)])
    shape([(85,46),(124,46),(124,56),(120,60),(81,60),(81,50)])
    shape([(150,0),(189,0),(203,14),(203,86),(189,100),(150,100),(136,86),(136,14)])
    shape([(157,14),(182,14),(187,19),(187,81),(182,86),(157,86),(152,81),(152,19)],0)
    shape([(216,15),(237,0),(249,0),(249,100),(233,100),(233,21),(216,32)])
    return im.crop(im.getbbox())

def airframe():
    """Seven caps struck from the same die as the registration mark.
    Full counters at the actual rib height. The diagonal of R starts
    under the bowl and clears E at small oblique pixel sizes."""
    im=Image.new('L',(690*6,100*6))
    d=ImageDraw.Draw(im)
    for n,ch in enumerate('KESTREL'):
        def cut(poly,k=255):
            d.polygon([((n*99+u)*6,v*6)for u,v in poly],fill=k)
        if ch=='K':
            cut([(0,0),(16,0),(16,49),(53,0),(73,0),(41,42),(74,100),
                 (55,100),(30,56),(16,74),(16,100),(0,100)])
        elif ch=='E':
            cut([(3,0),(70,0),(70,15),(20,15),(20,41),(61,41),
                 (61,56),(20,56),(20,85),(70,85),(70,100),(3,100)])
        elif ch=='S':
            cut([(70,28),(54,28),(54,19),(50,15),(22,15),(17,20),
                 (17,36),(22,41),(56,41),(71,56),(71,85),(56,100),
                 (13,100),(0,87),(0,70),(16,70),(16,80),(21,85),
                 (49,85),(54,80),(54,62),(48,56),(14,56),(0,42),
                 (0,14),(14,0),(57,0),(70,13)])
        elif ch=='T':
            cut([(0,0),(73,0),(73,15),(45,15),(45,100),(28,100),(28,15),(0,15)])
        elif ch=='R':
            cut([(0,0),(54,0),(68,14),(68,43),(55,56),(43,56),
                 (76,100),(55,100),(24,56),(17,56),(17,100),(0,100)])
            cut([(17,15),(46,15),(51,20),(51,36),(46,41),(17,41)],0)
        elif ch=='L':
            cut([(4,0),(21,0),(21,85),(68,85),(68,100),(4,100)])
    return im.crop(im.getbbox())

@lru_cache(maxsize=128)
def logotype(word):
    if word=='K-01':return register()
    if word.isspace() or not word:raise ValueError('empty legend')
    if word.replace(' ','')=='KESTREL':return airframe()
    f=face(220,578 if word=='地勤接口' else 655,word.isascii())
    gap=2 if word.isascii() else 26
    images=[]
    for ch in word:
        adv=round(f.getlength(ch))+gap
        if adv<1:raise ValueError(ch)
        images.append(adv)
    im=Image.new('L',(sum(images)+80,400))
    d=ImageDraw.Draw(im)
    x=39
    for c,w in zip(word,images):
        d.text((x,300),c,fill=255,font=f,anchor='ls')
        x+=w
    return im.crop(im.getbbox())

def transfer(self,word,x,y,w,h,tone=None,*,angle=0,font=None,split=False):
    from hullpaint import INK
    if tone is None:tone=INK
    # Labels live on a mask. A uniform scale protects the counters of the
    # tightest characters, in particular 勤 at the ground connector.
    pict=logotype(word)
    wide,high=(max(1,int(i*self.mult)) for i in (w,h))
    scale=min(wide/pict.width,high/pict.height)
    label=pict.resize(tuple(max(1,round(s*scale))for s in pict.size),Image.Resampling.LANCZOS)
    if angle:label=label.rotate(angle,expand=True)
    # The datum is +X forward and +Y starboard. A person standing
    # port of the service hatch reads towards -X, looking across +Y.
    if self.view in (0,1,3):label=ImageOps.mirror(label)
    a,b=self.pt(x,y)
    left,top=a-label.width//2,b-label.height//2
    self.finish.paste(tone,(left,top,left+label.width,top+label.height),label)
