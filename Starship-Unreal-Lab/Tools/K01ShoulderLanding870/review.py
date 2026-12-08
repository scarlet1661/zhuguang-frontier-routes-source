"""Compare both cameras at original registration, and crop the marked shoulder without reprojection."""
import sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate

def main():
    root=plate.EVIDENCE/HERE.name
    plate.OUT=root/'review'
    runs=[plate.EVIDENCE/'K01HullArcs867',root]
    folders=[p/'shipping'/('after-'+Path(plate.read(p/'selected-assets.json')['directory']).name) for p in runs]
    metrics={}
    for height in (1080,720):
        dirs=[f/str(height) for f in folders]
        receipts=[plate.read(f/'captures.json') for f in dirs]
        assert receipts[0]['clientSha256']==receipts[1]['clientSha256']
        for name,file,box in [('stern','stern-whole.png',(298,357,1286,853)),('side','haven-glass.png',(318,336,1605,797)),
                               ('shoulder','stern-whole.png',(801,421,1121,654))]:
            samples=[next(s for s in r['samples'] if s['file']==file) for r in receipts]
            assert all(samples[0][k]==samples[1][k] for k in ('camera','rotation','exposure','fov','vpHeight','vpWidth'))
            rect=tuple(round(x*height/1080) for x in box)
            clips=[plate.original(d/file).crop(rect) for d in dirs]
            delta=np.abs(np.array(clips[1],dtype=int)-np.array(clips[0],dtype=int)).max(2)
            metrics[f'{height}-{name}']=dict(pixelsAbove12=int((delta>12).sum()),before=receipts[0]['images'][file],after=receipts[1]['images'][file])
            if height==1080:
                cap={'shoulder':'红圈局部','side':'登船侧','stern':'尾斜'}[name]
                size=clips[0].size if name!='shoulder' else (480,350)
                plate.board(name+'.jpg',list(zip([cap+' · MAIN867 原版',cap+' · MAIN870 调整'],clips)),size,2 if name=='shoulder' else 1)
    plate.board('clay.jpg',[(label+' · '+state,plate.original(plate.OUT/('clay-'+prefix+k+'.png')))
        for k,label in [('near-stern','尾斜灰模'),('near-fore','前斜灰模')]
        for prefix,state in [('original-','原版'),('','调整')]],(510,305),2)
    (plate.OUT/'photos.json').write_text(json.dumps(metrics,indent=2))
    print(metrics['1080-shoulder'])
if __name__=='__main__':main()
