"""Record the same-process before/after pairs and preserve native-scale crops."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

LAB = Path(__file__).resolve().parents[2]
OUT = LAB/'Automation/Evidence/IndustrialSample739'
BASE = LAB/'Automation/Evidence/Counter716/normal/shipping'
PACKAGE = LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-06-industrial-port-v1/candidate-sample-cassette-p0'


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def scaled(bounds,height):
    return tuple(round(v*height/720) for v in bounds)


def pair(images,path):
    width,height = images[0].size
    sheet = Image.new('RGB',(2*width+12,height+38),(25,28,31))
    text = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
    for i,(image,title) in enumerate(zip(images,('现装','B 款 · 可换样匣'))):
        x=i*(width+12)
        sheet.paste(image,(x,38))
        text.text((x+10,5),title,font=font,fill=(238,238,238))
    sheet.save(path)


def levels(left,right,box):
    a,b=(np.asarray(im.crop(box)).astype(np.int16) for im in (left,right))
    delta=np.max(np.abs(a-b),axis=2)
    return dict(roi=box,changedOver16=int((delta>16).sum()),
                medianMaxChannelDelta=float(np.median(delta)),p95MaxChannelDelta=float(np.percentile(delta,95)))


def compare():
    projections=read(PACKAGE/'data/render-report.json')
    stock=read(LAB/'Content/Industrial495/Data/assembly.json')
    candidate=read(OUT/'bundle/assembly.json')
    pieces=candidate['pieces']
    assert pieces[:-1]==stock['pieces'] and pieces[-1]['id']=='industrial_exchange/interior/s01'
    assert all(candidate[key]==stock[key] for key in stock if key!='pieces')
    rpt=dict(stage='isolated MAIN738 Shipping, fixed game observers',desktopInstalled=False,
        native=read(OUT/'native/reopen.json'),identity=read(OUT/'admission.json'),
        industrialRows=[len(stock['pieces']),len(pieces)],contacts=len(stock['contacts']),runs={})
    assert rpt['native']==read(OUT/'native/create.json')
    for height in (720,1080):
        folder=OUT/str(height)
        raw=read(folder/'phase-126.json')
        receipt=read(folder/'captures.json')
        assert raw['passed'] and raw['actualPackagedClient'] and raw['presentationMetrics']['normalEntry']
        assert raw['presentationMetrics']['noTransactions'] and not any(raw[k] for k in ('osInput','nativeWindow','personalSaveAccessed'))
        assert sha(folder/'crew-seed.json')==sha(LAB/'Automation/Evidence/Review500/industrial-seed.json')
        assert receipt['clientSha256']==read(OUT/'observer/build.json')['sha256']
        original={s['file']:s for s in read(BASE/str(height)/'captures.json')['samples']}
        now={s['file']:s for s in receipt['samples']}
        row={}
        for view in ('entry','counter'):
            name='industrial-hall-'+view
            key=name+'.png'
            assert original[key]==now[key]
            previous=folder/(view+'-stock.png')
            current=folder/key
            before,after=[Image.open(p).convert('RGB') for p in (previous,current)]
            assert before.size==after.size==(height*16//9,height)
            x0,y0,x1,y1=projections[name]['bbox']
            region=levels(before,after,scaled((x0-3,y0-3,x1+4,y1+4),height))
            assert region['changedOver16']>0, (height,view)
            row[view]=dict(before=previous.relative_to(LAB).as_posix(),after=current.relative_to(LAB).as_posix(),
                beforeSHA=sha(previous),afterSHA=sha(current),camera=now[key],rack=region)
            if view=='counter':
                row[view]['existingYellowTray']=levels(before,after,scaled((505,333,779,408),height))
            if height==720:
                pair([before,after],OUT/(view+'-pair-720.png'))
            elif view=='counter':
                detail=scaled((455,94,825,221),height)
                pair([im.crop(detail) for im in (before,after)],OUT/'counter-detail-1080.png')
        checked={c['name']:c['pass'] for c in raw['checks']}
        evidence=('industrial stock assembly plus the single optional rack visible',
                  'only one industrial sample cassette rack','original station mount, mesh and both installed materials',
                  'original trade point reachable from the counter eye')
        assert all(checked[name] for name in evidence) and all(c['pass'] for c in raw['checks'])
        rpt['runs'][str(height)]=dict(views=row,seedSHA=sha(folder/'crew-seed.json'),noTransactions=True,
            clientSHA=receipt['clientSha256'],checks={name:checked[name] for name in evidence})
    (OUT/'review.json').write_text(json.dumps(rpt,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    compare()
