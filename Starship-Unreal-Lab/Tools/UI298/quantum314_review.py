"""Measure matched FX on/off frames in the normal camera, including the old centre mask."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from flight314 import OUT, release


def run():
    program = release.read(release.OUT/'plan.json')['normalExecutableSHA']
    views = {}
    for h in (1080, 720):
        receipt = release.read(release.OUT/f'flight{h}.json')
        assert receipt['passed'] and receipt['phases']==[28,29] and receipt['sha256']==program
        folder = Path(receipt['output'])
        phase = release.read(folder/'phase-28.json')['presentationMetrics']
        rows = {r['file']: r for r in phase['images']}
        checks = [r for r in phase['checks'] if 'in-flight legacy pacing' in r['name'] or 'current pacing, preview' in r['name']]
        assert len(checks)==40 and all(r['passed'] for r in checks)
        originals, measures = {}, {}
        sheet=Image.new('RGB',(1200,748),'#101719')
        draw=ImageDraw.Draw(sheet)
        font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
        shots = [(2,'驾驶座 · 正视','cockpit'),(9,'驾驶座 · 转头','cockpit'),(10,'离座 · 透过舷窗','interior'),(11,'离座 · 朝向舱内','interior')]
        for n,(idx,title,view) in enumerate(shots):
            pair=[]
            for vis in ('off','on'):
                name=f'flight-28-{idx:02}-{vis}.png'
                r=rows[name]
                assert r['phase']=='cruise' and r['view']==view and 21 < r['seconds'] < 22
                assert r['fx']['comparisonHidden']==(vis=='off')
                p=folder/name
                originals[str(p)]=release.sha(p)
                with Image.open(p) as img:
                    assert img.size==(h*16//9,h)
                    pair.append(np.asarray(img.convert('RGB'),dtype='int16'))
                    if vis=='on':
                        x,y=n%2*600,n//2*374
                        sheet.paste(img.resize((600,337),Image.Resampling.LANCZOS),(x,y+33))
                        draw.text((x+10,y+2),title,font=font,fill='white')
            delta=(pair[1]-pair[0]).max(axis=2)
            height,width=delta.shape
            y,x=np.ogrid[:height,:width]
            centre=((x/width-.5)/.24)**2+((y/height-.46)/.21)**2<1
            measures[idx]=dict(visible=int((delta>8).sum()),centre=int(((delta>8)&centre).sum()))
        pixels=h*(h*16//9)
        assert measures[9]['centre']>pixels*.01 and measures[10]['visible']>pixels*.03
        assert measures[11]['visible']<pixels*.001 and measures[11]['centre']<pixels*.0001
        assert 25 < rows['flight-28-09-on.png']['lookYaw']-rows['flight-28-02-on.png']['lookYaw'] < 28
        sheet.save(OUT/f'quantum-{h}.jpg',quality=94)
        views[str(h)]=dict(originals=originals,measurements=measures,seconds=rows['flight-28-02-on.png']['seconds'],routeCompatibilityChecks=len(checks))
    release.write(OUT/'quantum-review.json',dict(passed=True,program=program,views=views))


if __name__=='__main__':
    run()
