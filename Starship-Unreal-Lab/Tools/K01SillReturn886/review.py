from pathlib import Path
import sys,json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Boarding843 import review as plate
from K01NoseCheek883.review import capture,digest
base=plate.EVIDENCE/'K01SillClip885';out=plate.EVIDENCE/HERE.name
def main():
    pkg=Path(plate.read(out/'selected-assets.json')['directory'])
    prev=Path(plate.read(base/'selected-assets.json')['directory'])
    assert digest(pkg/'mounted/files.json')==plate.read(out/'playable.json')['bundleSha256']
    assert plate.read(pkg/'recipe.json')['rows']['SM_K01_ForwardShell829']['sha256']==digest(HERE/'model/SM_K01_ForwardShell829.fbx')
    report={}
    before,after=capture(base.name),capture(HERE.name)
    for h in (1080,720):
        pair=[q/str(h) for q in (before,after)]
        a,b=[plate.read(q/'captures.json') for q in pair]
        assert a['clientSha256']==b['clientSha256']
        a,b=[next(s for s in d['samples'] if s['file']=='haven-glass.png') for d in (a,b)]
        assert all(a[k]==b[k] for k in ('camera','rotation','fov','exposure'))
        assert all(plate.read(q/'phase-110.json')['actualPackagedClient'] and not plate.read(q/'phase-110.json')['personalSaveAccessed'] for q in pair)
        roi=np.round(np.array([1384,591,1429,629])*h/1080).astype(int)
        photos=[plate.original(q/'haven-glass.png') for q in pair]
        a,b=[np.asarray(im.crop(tuple(roi)),int) for im in photos]
        report[str(h)]=dict(crop=roi.tolist(),pixelsChangedOver12=int((abs(a-b).max(2)>12).sum()),before=digest(pair[0]/'haven-glass.png'),after=digest(pair[1]/'haven-glass.png'))
        assert report[str(h)]['pixelsChangedOver12']>4
    plate.OUT=out/'review'
    def compare(file,images,rect,size):
        im=[i.crop(rect) if rect else i for i in images]
        plate.board(file,[('MAIN885 · 改前',im[0]),('MAIN886 · 改后',im[1])],size,2)
    shots=[plate.original(q/'1080/haven-glass.png') for q in (before,after)]
    compare('sill-tip.jpg',shots,(1385,593,1445,637),(330,242))
    compare('boarding-nose.jpg',shots,(1240,482,1555,710),(486,352))
    q=[base/'detail'/('after-'+prev.name),out/'detail'/('after-'+pkg.name)]
    a,b=[next(s for s in plate.read(d/'captures.json')['samples'] if s['file']=='windshield-close.png') for d in q]
    assert all(a[k]==b[k] for k in ('camera','rotation','fov','exposure'))
    compare('oblique.jpg',[plate.original(d/'windshield-close.png') for d in q],(420,490,1330,994),(568,314))
    plate.board('clay.jpg',[(view+' · '+label,plate.original(d/'review'/name).crop(rect)) for name,view,rect in [('clay-three-quarter.png','前侧',(250,136,489,300)),('clay-front.png','前斜',(95,149,455,369))] for d,label in ((base,'改前'),(out,'改后'))],(425,248),2)
    near=(287,171,452,283)
    far=(800-near[2],near[1],800-near[0],near[3])
    rows=[('登船侧 · MAIN885',base/'review/clay-three-quarter.png',near),('登船侧 · MAIN886',out/'review/clay-three-quarter.png',near),
          ('另一舷 · MAIN885',out/'review/clay-other-before.png',far),('另一舷 · MAIN886',out/'review/clay-other-after.png',far)]
    plate.board('both-sills.jpg',[(label,plate.original(p).crop(roi)) for label,p,roi in rows],(389,264),2)
    (out/'review/photo-check.json').write_text(json.dumps(report,indent=2))
    print(report)
if __name__=='__main__':main()
