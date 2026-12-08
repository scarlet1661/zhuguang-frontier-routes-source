from pathlib import Path
import hashlib,sys,json
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate
OUT=plate.EVIDENCE/HERE.name
def capture(case):
    root=plate.EVIDENCE/case
    slug=Path(plate.read(root/'selected-assets.json')['directory']).name
    return root/'shipping'/('after-'+slug)
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    before,after=capture('K01NoseCheek883'),capture(HERE.name)
    package=Path(plate.read(OUT/'selected-assets.json')['directory'])
    row=plate.read(package/'recipe.json')['rows']['SM_K01_ForwardShell829']
    assert row['sha256']==digest(HERE/'model/SM_K01_ForwardShell829.fbx')
    assert digest(package/'mounted/files.json')==plate.read(OUT/'playable.json')['bundleSha256']
    audit={}
    for height in ['720','1080']:
        a,b=[plate.read(q/height/'captures.json') for q in (before,after)]
        receipt=plate.read(after/height/'phase-110.json')
        assert a['clientSha256']==b['clientSha256'] and receipt['passed'] and receipt['actualPackagedClient'] and not receipt['personalSaveAccessed']
        a,b=[next(s for s in q['samples'] if s['file']=='haven-glass.png') for q in (a,b)]
        assert all(a[k]==b[k] for k in ['camera','rotation','fov','exposure'])
        paths=[q/height/'haven-glass.png' for q in (before,after)]
        A,B=[np.asarray(plate.original(p),int) for p in paths]
        diff=np.max(abs(A-B),axis=2)>12
        scale=int(height)/1080; x,y,x2,y2=[round(v*scale) for v in (1240,475,1565,716)]
        audit[height]=dict(changedNosePixels=int(diff[y:y2,x:x2].sum()),changedWholeFrame=int(diff.sum()),before=digest(paths[0]),after=digest(paths[1]),camera=b['camera'],exposure=b['exposure'])
    plate.OUT=OUT/'review'
    A,B=[plate.original(q/'1080/haven-glass.png') for q in (before,after)]
    ref=plate.original(plate.REFERENCE)
    crop=(1238,485,1567,717)
    plate.board('zone13-reference.jpg',[('选定原图 · 设计参考',ref.crop((1090,423,1377,627))),('MAIN883 · 改前实拍',A.crop(crop)),('MAIN884 · 改后实拍',B.crop(crop))],(372,264),3)
    plate.board('boarding-side.jpg',[('登船侧 · MAIN883',A),('登船侧 · MAIN884',B)],(916,515),2)
    plate.board('clay.jpg',[(label,plate.original(plate.OUT/file)) for label,file in [('前侧 · 装配灰模','clay-three-quarter.png'),('船首 · 装配灰模','clay-front.png')]],(590,352),2)
    plate.board('three-junctions.jpg',[('MAIN883 · 改前实拍',A.crop((1331,565,1555,703))),('MAIN884 · 改后实拍',B.crop((1331,565,1555,703)))],(475,295),2)
    plate.board('clay-before-after.jpg',[(name,plate.original(plate.EVIDENCE/folder/'review'/file)) for file,view in [('clay-three-quarter.png','前侧'),('clay-front.png','正前斜')] for folder,name in [('K01NoseCheek883',view+' · MAIN883'),(HERE.name,view+' · MAIN884')]],(512,306),2)
    board_detail=OUT/'detail'
    det0=board_detail/'before';det1=board_detail/('after-'+package.name)
    for name in ['windshield-close.png','pilot-eye.png']:
        a,b=[next(s for s in plate.read(q/'captures.json')['samples'] if s['file']==name) for q in (det0,det1)]
        assert all(a[k]==b[k] for k in ['camera','rotation','fov','exposure'])
    plate.board('front-oblique.jpg',[(label,plate.original(q/'windshield-close.png')) for label,q in [('前斜 · MAIN883',det0),('前斜 · MAIN884',det1)]],(680,383),2)
    for height,data in audit.items():assert data['changedNosePixels']>200
    (plate.OUT/'photo-check.json').write_text(json.dumps(audit,indent=2));print(audit)
if __name__=='__main__':main()
