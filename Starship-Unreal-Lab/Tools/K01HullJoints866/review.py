"""Pair the two 1080p whole-ship exposures, keeping every ship silhouette pixel in frame."""
from pathlib import Path
import sys
import json
import hashlib

from PIL import Image,ImageDraw
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate

def main():
    root=plate.EVIDENCE/HERE.name
    out=root/'review'
    dest=Path(plate.read(root/'selected-assets.json')['directory'])
    folders=[root/'shipping/before/1080',root/'shipping'/('after-'+dest.name)/'1080']
    books=[plate.read(p/'captures.json') for p in folders]
    assert books[0]['clientSha256']==books[1]['clientSha256']
    assert plate.read(dest/'import.json')==plate.read(dest/'reopen.json')
    images={}
    record={}
    labels=('MAIN865　改前','MAIN866　改后')
    plate.OUT=out
    for key,name,box,desc in [('side','haven-glass.png',(318,336,1605,797),'登船侧'),
                              ('stern','stern-whole.png',(298,357,1286,853),'尾斜')]:
        samples=[next(s for s in k['samples'] if s['file']==name) for k in books]
        keys=('camera','rotation','fov','exposure','vpWidth','vpHeight')
        assert all(samples[0][k]==samples[1][k] for k in keys)
        assert all(hashlib.sha256((folder/name).read_bytes()).hexdigest()==book['images'][name]
                   for folder,book in zip(folders,books))
        photos=[plate.original(p/name) for p in folders]
        images[key]=photos
        crops=[p.crop(box) for p in photos]
        w,h=crops[0].size
        pic=Image.new('RGB',(w+16,2*(h+42)+8),plate.BG);draw=ImageDraw.Draw(pic)
        for j,crop in enumerate(crops):
            y=4+j*(h+42)
            draw.text((9,y),desc+'　·　'+labels[j],font=plate.FONT,fill=(239,235,226))
            pic.paste(crop,(8,y+34))
        pic.save(out/(key+'-pair.jpg'),quality=95,subsampling=0)
        record[key]=dict(camera={k:samples[0][k] for k in keys},crop=box,
                         source=[str((p/name).relative_to(root)) for p in folders],
                         sha256=[book['images'][name] for book in books])
    rows=[('stern','肩罩接尾壳',(705,490,983,628)),('side','船号舷板接前舱',(1158,518,1436,656)),
          ('side','顶盖折边',(1030,417,1308,555)),('side','船尾护条收口',(370,550,648,688))]
    items=[]
    for tag,label,box in rows:
        a,b=images[tag]
        items.extend((label+' · '+n,p.crop(box)) for n,p in zip(('改前','改后'),(a,b)))
    plate.board('junctions.png',items,(278,138),4)
    clay = [(caption, plate.original(out / ('clay-' + key + '.png'))) for key, caption in
            [('aft', '灰模 · 尾部两肩'), ('fore', '灰模 · 舷板与前舱'), ('roof', '灰模 · 顶盖折边')]]
    plate.board('clay-views.jpg',clay,(400,239),3)
    small = [p.parent / '720' for p in folders]
    if all((p / 'captures.json').is_file() for p in small):
        small_books = [plate.read(p / 'captures.json') for p in small]
        assert small_books[0]['clientSha256'] == small_books[1]['clientSha256']
        items = []
        for key, name, caption in [('side','haven-glass.png','登船侧'), ('stern','stern-whole.png','尾斜')]:
            box = tuple(round(v * 2 / 3) for v in record[key]['crop'])
            for p, book, label in zip(small, small_books, labels):
                shot = next(s for s in book['samples'] if s['file'] == name)
                assert all(shot[k] == record[key]['camera'][k] for k in ('camera','rotation','fov','exposure'))
                assert (shot['vpWidth'], shot['vpHeight']) == (1280,720)
                items.append((caption+' · '+label, plate.original(p / name).crop(box)))
                record[key].setdefault('sources720', []).append(str((p / name).relative_to(root)))
        plate.board('whole-ships-720.jpg', items, (860,333), 2)
    (out/'whole-ship-review.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')

if __name__=='__main__':
    main()
