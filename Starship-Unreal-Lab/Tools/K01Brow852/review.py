"""Compare the photographed canopy with the approved design and check the original camera records."""
from pathlib import Path
import json
import sys
import hashlib
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main(root=plate.EVIDENCE/HERE.name, baseline=plate.EVIDENCE/'K01Canopy851',
         before='after-final', labels=('MAIN851 改前','MAIN852 改后')):
    plate.OUT=root/'review'
    original=plate.original(plate.REFERENCE).resize((1920,1080),Image.Resampling.LANCZOS)
    assets=Path(plate.read(root/'selected-assets.json')['directory'])
    new='after-'+assets.name
    release=plate.read(root/'playable.json')
    assert release['bundleSha256']==sha(assets/'mounted/files.json') and not release['installedOnDesktop']
    assert plate.read(assets/'import.json')==plate.read(assets/'reopen.json')
    summary={}
    for image,group,caption in [('haven-glass','shipping','登船侧'),('windshield-close','detail','斜前'),('pilot-eye','detail','驾驶座')]:
        name=image+'.png'
        folders=[p/group/s/('1080' if group=='shipping' else '') for p,s in [(baseline,before),(root,new)]]
        record=[plate.read(d/'captures.json') for d in folders]
        sample=[next(v for v in rec['samples'] if v['file']==name) for rec in record]
        for k in ('camera','rotation','fov','exposure','vpWidth','vpHeight'):
            assert sample[0][k]==sample[1][k],k
        assert record[0]['clientSha256']==record[1]['clientSha256']
        for d,r in zip(folders,record):
            assert r['images'][name]==sha(d/name)
        pics=[plate.original(d/name) for d in folders]
        if group=='shipping':
            box=(1286,478,1466,619)
            zoom=lambda p:p.crop(box).resize((450,353),Image.Resampling.LANCZOS)
            plate.board('brow-comparison.jpg',[(k,zoom(v)) for k,v in zip(['选定设计原图',*labels],[original,*pics])],(450,353),3)
        plate.board(image+'.jpg',[(k+'　'+caption,v) for k,v in zip(labels,pics)],(790,444),2)
        summary[image]=dict(camera=sample[0]['camera'],rotation=sample[0]['rotation'],fov=sample[0]['fov'],
                            exposure=sample[0]['exposure'],before=record[0]['images'][name],after=record[1]['images'][name])
    plate.board('grey.jpg',[(n,plate.original(plate.OUT/(file+'.png'))) for n,file in [('装配灰模　登船侧','wind-side'),('装配灰模　斜前','wind-fore')]],(700,402),2)
    summary['sightlines']=plate.read(plate.OUT/'geometry.json')
    summary['installedOnDesktop']=release['installedOnDesktop']
    (plate.OUT/'acceptance.json').write_text(json.dumps(summary,indent=2),encoding='utf8')

if __name__=='__main__':main()
