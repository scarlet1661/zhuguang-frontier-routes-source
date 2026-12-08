"""Print the K-01 dispatch strip on uncoated stock. Position on sheet is in mm."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def print_strip(path):
    width, height = 2232, 534
    rng = np.random.default_rng(107)
    grain = rng.normal(0, 1.9, (height, width))
    fibres = rng.normal(0, 0.70, (height, 1))
    paper = np.dstack([np.clip(tone+grain+fibres, 0, 255) for tone in (202, 201, 175)])
    page = Image.fromarray(paper.astype('uint8'))
    d = ImageDraw.Draw(page)
    fonts = Path('C:/Windows/Fonts')
    def label(x, y, content, size, face='consolab.ttf', col='#303c3b'):
        d.text((x,y), content, font=ImageFont.truetype(str(fonts/face),size), fill=col)
    # The strip has a printed master and three fields filled by dispatch.
    # The margin crosses the slot and disappears under both retaining clips.
    d.rectangle((0,0,width,78),fill='#354a48')
    label(57,8,'K-01   /   ROUTE STRIP',46,col='#e3e4ce')
    label(1510,16,'FLIGHT OPERATIONS',36,'consola.ttf','#d6dbcb')
    ink='#657773'
    for x in (480,1240,1740):
        d.line((x,99,x,410),fill=ink,width=3)
    for x,cap,name,lat in ((68,'ORIGIN','启明港','HAVEN'),(514,'DESTINATION','石脊矿港','STONE RIDGE'),
                           (1276,'VESSEL','红隼','K-01'),(1772,'RUN','货运','CARGO')):
        label(x,98,cap,35,'consola.ttf','#505e5b')
        label(x,166,name,76,'Dengb.ttf')
        label(x,295,lat,43)
    d.line((46,405,width-48,405),fill=ink,width=4)
    label(60,432,'PORT CONTROL',31,'consola.ttf')
    for k, word in enumerate(('LOAD','RELEASE','ARRIVAL')):
        x=633+k*467
        d.rectangle((x,437,x+28,465),outline=ink,width=3)
        label(x+48,428,word,33,'consola.ttf')
    # This is a docked aircraft. Only cargo assembly has been marked.
    d.line([(635,448),(645,459),(665,430)],fill='#555651',width=6)
    path.parent.mkdir(parents=True,exist_ok=True)
    page.save(path)


def paint_witness(folder,side):
    """Register use marks to the access screws, lip and palm zones of each sheet."""
    rng=np.random.default_rng(1430+side)
    n=2048
    def pixel(x,y):
        return ((x+25)/50*(n-1),(39-y)/54*(n-1))
    abrasion=Image.new("L",(n,n))
    tools=Image.new("L",(n,n))
    polishing=Image.new("L",(n,n))
    def stroke(draw,x,y,angle,length,width,level):
        dx=np.cos(angle)*length*.5; dy=np.sin(angle)*length*.5
        draw.line([pixel(x-dx,y-dy),pixel(x,y),pixel(x+dx,y+dy)],
                  fill=int(level),width=max(1,round(width*n/50)))
    a=ImageDraw.Draw(abrasion); t=ImageDraw.Draw(tools)
    for cx,cy,amin in ((-21.6,-11.2,.64),(21.6,-11.2,2.1),(-21.6,35.2,1.35),(21.6,35.2,.32)):
        for _ in range(43):
            angle=rng.uniform(0,np.pi*2); radius=rng.uniform(.28,1.06)
            stroke(a,cx+radius*np.cos(angle),cy+radius*np.sin(angle),angle+1.5,
                   rng.uniform(.035,.37),rng.uniform(.012,.055),rng.integers(42,221))
        for _ in range(9):
            stroke(t,cx+rng.uniform(-.83,.83),cy+rng.uniform(-.94,.94),amin+rng.normal(0,.33),
                   rng.uniform(.42,2.36),rng.uniform(.008,.025),rng.integers(26,166))
    # Rubs concentrate where a hand takes the front lip and around the service corners.
    for cx,cy,spreadx,spready,angle in ((13,-13.9,6,.47,.03),(-18,-11,2,1.3,1.28),
                                         (22.7,11,1.2,5.4,.98),(-22,26,1.3,2.3,-.61)):
        for i in range(72):
            x=rng.normal(cx,spreadx);y=rng.normal(cy,spready)
            stroke(t,x,y,angle+rng.normal(0,.32),rng.uniform(.06,1.4),rng.uniform(.012,.042),rng.integers(28,174))
            if i%5==0:
                stroke(a,x,y,angle,rng.uniform(.075,.52),rng.uniform(.018,.079),rng.integers(80,220))
    # Surface contact is diffuse. Abrasion chips stay sharp, out of the general field.
    gy,gx=np.mgrid[:n,:n]; xx=gx*50/(n-1)-25; yy=39-gy*54/(n-1)
    soft=np.zeros_like(xx)
    for x,y,sx,sy in ((14,-12,8,2.2),(-18,-6,3.1,4.8),(22.8,8.6,2.6,10),(-22.4,27,2.4,4)):
        soft=np.maximum(soft,np.exp(-((xx-x)/sx)**2-((yy-y)/sy)**2))
    polishing=Image.fromarray(np.uint8(np.clip(soft*(184+12*rng.normal(0,1,(n,n))),0,255)))
    Image.merge("RGB",(abrasion,tools,polishing)).save(folder/("port-witness.png" if side<0 else "starboard-witness.png"))

if __name__ == '__main__':
    output=Path(sys.argv[1])
    print_strip(output)
    for s in (-1,1):
        paint_witness(output.parent,s)
