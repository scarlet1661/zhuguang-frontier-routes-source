"""K-01/Station logotype. Original, redrawable geometry for the two start
screens. Work on a 540 x 810 design grid shared by slate and the entry pass.
"""
from pathlib import Path
from hashlib import sha256
from io import BytesIO
from PIL import Image, ImageDraw
from foundry_type import face
from isolate import OUT

MARK='WayfarerCandidate/Content/Slate/SessionEntry/FlightStamp.png'
IVORY=(239,237,222)
BLUE=(201,214,209)
GOLD=(209,180,123)
# Camera-right cut and 45 degree plate returns used by the hull licence.
# Origin at the inside corner. Neither glyph relies on a system CJK font.
FIRST=[
 # walk radical: point, hook and the long step
 [(1,5),(7,0),(26,13),(26,21),(20,24),(1,11)],
 [(0,34),(23,34),(27,38),(27,80),(39,86),(103,86),(99,96),(37,96),(22,89),(5,99),(0,91),(16,80),(16,44),(0,44)],
 # cross rail, upper and lower sweeps of 豕
 [(33,3),(100,3),(100,13),(74,13),(59,23),(35,34),(30,26),(47,18),(55,13),(33,13)],
 [(58,17),(71,29),(77,45),(77,72),(69,80),(52,80),(48,71),(63,71),(67,67),(67,48),(62,34),(52,24)],
 [(63,24),(68,31),(51,43),(35,50),(30,42),(45,36)],
 [(70,40),(73,49),(55,63),(36,72),(31,64),(50,54)],
 [(71,38),(91,21),(99,27),(81,43),(89,55),(102,65),(96,74),(82,63),(71,48)]]
SECOND=[
 [(44,0),(56,0),(56,41),(100,41),(100,52),(69,52),(69,84),(73,88),(87,88),(90,85),(90,74),(100,74),(100,90),(92,99),(67,99),(58,90),(58,52),(40,52),(38,70),(30,86),(8,100),(1,91),(20,79),(27,66),(28,52),(1,52),(1,41),(44,41)],
 [(6,10),(16,5),(32,26),(32,34),(22,34)],
 [(67,27),(85,5),(95,11),(77,34),(67,34)]]

def atlas():
    # Oversample only at author time. 2x atlas has spare resolution for 4K.
    m=6
    im=Image.new('RGBA',(540*m,810*m))
    d=ImageDraw.Draw(im)
    def polygon(shape,x,y,a,b,shade):
        d.polygon([(round(m*(x+u*a)),round(m*(y+v*b)))for u,v in shape],fill=shade)
    def text(x,y,value,size,shade,weight=630,latin=False):
        f=face(round(size*m),weight,latin)
        d.text((round(x*m),round(y*m)),value,font=f,fill=shade,anchor='lt')
    # The player's original port pennant, kept in its old optical box.
    for shape in [[(0,28),(24,0),(31,0),(14,22),(38,8),(20,29),(10,33),(14,25),(0,32)],[(21,34),(36,19),(34,25),(25,34)]]:
        polygon(shape,100,216,1.13,1.13,GOLD)
    for x,parts in ((98,FIRST),(224,SECOND)):
        for piece in parts:polygon(piece,x,291,1.09,1.04,IVORY)
    for i,c in enumerate('边境航线'):
        text(102+i*52.5,440,c,34,BLUE,635)
    d.line((102*m,560*m,497*m,560*m),fill=(147,178,171,95),width=m)
    text(144,586,'正在载入航程',20,(190,209,202),570)
    text(101,732,'0.1.0',20,(154,173,169),latin=True)
    text(183,730,'整装出港',16,(154,173,169),620)
    final=im.resize((1080,1620),Image.Resampling.LANCZOS)
    return final

def sheet():
    d=BytesIO()
    atlas().save(d,format='PNG',optimize=True)
    body=d.getvalue()
    uid=sha256(body).hexdigest()
    dest=OUT/'typeset'/('flight-'+uid[:16]+'.png')
    dest.parent.mkdir(exist_ok=True)
    if not dest.is_file():
        with dest.open('xb') as f:f.write(body)
    if dest.read_bytes()!=body:raise ValueError('Flight stamp changed')
    return dest,uid

def apply(read,write,unit,patch,version):
    old="Slate/SessionEntry/lettering.png"
    route=MARK.split('Content/')[1]
    for path in ['WayfarerRuntime.cpp','WayfarerTitle316.inl']:
        s=patch(read(path),old,route)
        write(path,s)

if __name__=='__main__':print(sheet())
