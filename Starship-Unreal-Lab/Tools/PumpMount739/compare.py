"""Publish two paired Shipping views, using the unchanged original cameras and HUD."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont


LAB=Path(__file__).resolve().parents[2]
OUT=LAB/'Automation/Evidence/PumpMount739r1'
OLD=OUT.parent/'PumpCore738r3/normal/shipping'


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pair(images,labels,path):
    gap=12
    head=42
    w,h=images[0].size
    sheet=Image.new('RGB',(2*w+gap,h+head),(24,28,32))
    pen=ImageDraw.Draw(sheet)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    for i,(im,label) in enumerate(zip(images,labels)):
        x=i*(w+gap)
        sheet.paste(im,(x,head))
        pen.text((x+12,6),label,fill=(234,237,240),font=font)
    sheet.save(path)


def main():
    review={}
    labels=['MAIN738 现装','C2 隔离样件']
    for h in (720,1080):
        old=OLD/str(h)
        new=OUT/str(h)
        bm=read(old/'phase-110.json')['presentationMetrics']
        run=read(new/'phase-110.json')
        nm=run['presentationMetrics']
        assert nm['passed'] and run['passed'] and nm['normalEntry']
        assert all(not run[k] for k in ('personalSaveAccessed','nativeWindow','osInput'))
        assert read(old/'captures.json')['clientSha256']==read(new/'captures.json')['clientSha256']
        assert digest(old/'crew-seed.json')==digest(new/'crew-seed.json')
        seed=read(new/'crew-seed.json')
        final=read(new/'repaired.json')
        def installations(save):
            return [r for r in save['economy']['ledger'] if r.get('kind')=='pump_install']
        assert len(installations(final))==len(installations(seed))+1
        assert final['voyage']['event']=='pump' and final['voyage']['resolved']
        assert installations(final)==installations(read(old/'repaired.json'))
        records={}
        for state in ('pump-ready.png','pump-withdraw.png','pump-locked.png'):
            before=next(r for r in bm['samples'] if r['file']==state)
            after=next(r for r in nm['samples'] if r['file']==state)
            for field in ('cameraLocal','targetLocal','benchVisible','installedLocation','secondLocation'):
                assert before[field]==after[field],(h,state,field)
            images=[Image.open(folder/state).convert('RGB') for folder in (old,new)]
            assert images[0].size==images[1].size==(h*16//9,h)
            if state=='pump-ready.png':
                if h==720:
                    pair([im.resize((800,450),Image.Resampling.LANCZOS) for im in images],labels,OUT/'repair-view.jpg')
                regions=[im.crop(tuple(round(p*h/720) for p in (551,526,858,664))) for im in images]
                deltas=np.abs(np.asarray(regions[1]).astype('int16')-np.asarray(regions[0]).astype('int16'))
                mask=np.max(deltas,axis=2)>16
                assert mask.any(),'No visible change at the base in Shipping'
                if h==1080:
                    pair(regions,labels,OUT/'mount-detail.png')
            records[state]=dict(before=digest(old/state),after=digest(new/state),
                                camera=after['cameraLocal'],target=after['targetLocal'])
            if state=='pump-ready.png':
                records[state]['mountRegionChangedBeyond16RGB']=int(mask.sum())
        review[str(h)]=dict(clientSHA=read(new/'captures.json')['clientSha256'],
                            sameSeed=digest(new/'crew-seed.json'),frames=records,
                            addedPumpInstallEntries=1,coolingRestored=True)
    (OUT/'camera-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
