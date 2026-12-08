"""Verify both native camera pairs and produce labelled 1:1 comparison crops."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]/'Automation/Evidence/LockerShelf743'
OUT=ROOT/'r1'
VIEWS=OUT/'views'
FONT='C:/Windows/Fonts/msyh.ttc'


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def grid(path,cells,columns):
    width,height=cells[0][1].size
    gap,cap=9,44
    rows=(len(cells)+columns-1)//columns
    page=Image.new('RGB',(columns*width+(columns-1)*gap,rows*(height+cap)+(rows-1)*gap),(31,34,37))
    pen=ImageDraw.Draw(page)
    font=ImageFont.truetype(FONT,23)
    for i,(label,im) in enumerate(cells):
        assert im.size==(width,height)
        x=(i%columns)*(width+gap)
        y=(i//columns)*(height+gap+cap)
        pen.text((x+12,y+5),label,font=font,fill=(236,238,238))
        page.paste(im,(x,y+cap))
    page.save(path)


def comparisons():
    report=dict(design='B',scope='isolated Shipping MAIN742; shelf mesh only',desktopInstalled=False,
                screenshotEncoding='paired crops are 1:1 native RGB; no grading or exposure edits',runs={})
    for height in (720,1080):
        folders={'before':ROOT/'shipping/before'/str(height),'after':OUT/'shipping/after'/str(height)}
        a,b=[read(f/'captures.json') for f in folders.values()]
        assert a['clientSha256']==b['clientSha256'] and a['samples']==b['samples']
        assert digest(folders['before']/'crew-seed.json')==digest(folders['after']/'crew-seed.json')
        for f in folders.values():
            phase=read(f/'phase-110.json')
            checks={r['name']:r['pass'] for r in phase['checks']}
            assert phase['passed'] and phase['actualPackagedClient'] and not phase['personalSaveAccessed']
            assert checks['player takes core at spares locker'] and checks['one held core and an empty physical shelf']
            safety=read(f/'client-safety.json')
            assert safety['windows']==safety['endpoints']==safety['exitCode']==0
        entry=dict(client=a['clientSha256'],seed=digest(folders['before']/'crew-seed.json'),shots={})
        for name,ch in [('rack-stock','领件前'),('rack-issued','领件后')]:
            file=name+'.png'
            paths=[f/file for f in folders.values()]
            assert [digest(p) for p in paths]==[a['images'][file],b['images'][file]]
            ims=[Image.open(p).convert('RGB') for p in paths]
            assert all(im.size==(height*16//9,height) for im in ims)
            diff=np.max(np.abs(np.asarray(ims[0],dtype=np.int16)-np.asarray(ims[1],dtype=np.int16)),axis=2)
            k=height/720
            box=tuple(round(t*k) for t in (385,205,980,695))
            x0,y0,x1,y1=box
            changed=diff[y0:y1,x0:x1]>12
            assert changed.any()
            entry['shots'][name]=dict(before=a['images'][file],after=b['images'][file],
                        cropXYXY=box,pixelsAbove12InCrop=int(changed.sum()))
            if height==720:
                parts=[(ch+' · '+label,im.crop(box)) for label,im in zip(('现装','B 版'),ims)]
                grid(VIEWS/(name+'-compare-720.png'),parts,2)
        report['runs'][str(height)]=entry
    (OUT/'review.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')


if __name__=='__main__':
    views=[('斜前方 · 整件','oblique'),('俯视 · 对角紧固','top'),('前沿低视角 · 撬口','pry'),('紧固件近景 · 沉头与六角孔','fastener')]
    grid(VIEWS/'clay-four-views.png',[(title,Image.open(VIEWS/('clay-'+name+'.png')).convert('RGB'))
         for title,name in views],2)
    comparisons()
