"""Compare only the new pipe-root loft to the selected B, at both original cameras."""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from review import OUT, POSES, read, sha, write
from PumpMount739.compare import pair

BASE=OUT/'final-B'
RESULT=OUT/'neck-r2'
ART=RESULT/'comparison'
SOURCE=Path(__file__).resolve().parents[2].parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-02-service-pump-v1/candidate-casing-p1/source'
sys.path.insert(0,str(SOURCE))
from fbx_raw import model_mesh


def crown_turn(folder):
    """Sample the top skin over the same station line in the two exported LOD0s."""
    path=Path(read(folder/'geometry.json')['lods'][0]['file'])
    mesh=model_mesh(str(path),path.stem)
    tri=(np.array(mesh['vertices'])*[100,-100,100])[np.array(mesh['polygons'])]
    a,b,c=tri.transpose(1,0,2)
    ab,ac=b-a,c-a
    det=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
    usable=np.abs(det)>1.e-8
    det[~usable]=1.
    def height(x):
        dx,dy=x-a[:,0],.35-a[:,1]
        u=(dx*ac[:,1]-dy*ac[:,0])/det
        v=(ab[:,0]*dy-ab[:,1]*dx)/det
        hit=usable & (u>=-1.e-7) & (v>=-1.e-7) & (u+v<=1.0000001)
        return float((a[:,2]+u*ab[:,2]+v*ac[:,2])[hit].max())
    changes=[]
    arm=.75
    for x in np.arange(18.,23.01,.125):
        z=height(x)
        incoming=math.atan2(z-height(x-arm),arm)
        outgoing=math.atan2(height(x+arm)-z,arm)
        changes.append((abs(math.degrees(outgoing-incoming)),x))
    angle,x=max(changes)
    return dict(maximumTurnDegrees=round(angle,2),atLocalXcm=round(float(x),3),sectionYcm=.35,chordCm=arm)


def main():
    ART.mkdir(exist_ok=True)
    bmesh=read(BASE/'reopen.json')
    mesh=read(RESULT/'reopen.json')
    assert mesh==read(RESULT/'import.json')
    assert {k:v for k,v in bmesh.items() if k!='lodTriangles'}=={k:v for k,v in mesh.items() if k!='lodTriangles'}
    native=read(RESULT/'native-ready.json')['products']
    original=read(BASE/'native-ready.json')['products']
    assert native.keys()==original.keys()
    assert [k for k in native if native[k]!=original[k]]==['Content/Wayfarer/Inspection592/Pump/Meshes/part_01700.uasset']
    report=dict(testOnly=True,desktopInstalled=False,baseline='approved final-B',native=mesh,
                maxOffsetCm=read(RESULT/'geometry.json')['lods'][0]['maxOffsetCm'],
                crownTurn=[crown_turn(folder) for folder in (BASE,RESULT)],captures={})
    labels=['调整前 · B 版','调整后 · 管根过渡']
    for h in (720,1080):
        dirs=[folder/'candidate'/str(h) for folder in (BASE,RESULT)]
        old,new=[read(d/'captures.json') for d in dirs]
        assert old['samples']==new['samples'] and old['clientSha256']==new['clientSha256']
        assert new['testOnly'] and sha(dirs[0]/'crew-seed.json')==sha(dirs[1]/'crew-seed.json')
        action=read(dirs[1]/'phase-110.json')
        assert action['actualPackagedClient'] and action['passed'] and action['presentationMetrics']['normalEntry']
        assert not any(action[k] for k in ('osInput','personalSaveAccessed','nativeWindow'))
        state=read(dirs[1]/'repaired.json')
        seeded=read(dirs[1]/'stocked.json')
        def install_count(s):
            return sum(x.get('kind')=='pump_install' for x in s['economy']['ledger'])
        assert state['voyage']['resolved'] and install_count(state)-install_count(seeded)==1
        rows={}
        for name in POSES:
            paths=[d/name for d in dirs]
            digests=[sha(p) for p in paths]
            assert digests==[v['images'][name] for v in (old,new)]
            images=[Image.open(p).convert('RGB') for p in paths]
            assert all(im.size==(h*16//9,h) for im in images)
            close=name=='pump-withdraw.png'
            base_rect=(806,372,998,526) if close else (700,300,813,388)
            rect=tuple(round(x*h/720) for x in base_rect)
            rois=[np.asarray(im.crop(rect),dtype=np.int16) for im in images]
            delta=np.abs(rois[1]-rois[0]).max(axis=2)
            changed=int((delta>8).sum())
            assert changed>0
            paint=(623,474,731,493) if close else (615,348,681,370)
            paint=tuple(round(x*h/720) for x in paint)
            med=[np.median(np.asarray(im.crop(paint)).reshape(-1,3),axis=0).tolist() for im in images]
            assert max(abs(a-b) for a,b in zip(*med))<=3
            rows[name]=dict(paths=[str(p) for p in paths],sha256=digests,pipeRootRect=rect,
                            pixelsWithChannelDeltaOver8=changed,unchangedCenterRGB=med)
            if h==720 and not close:
                pair([im.crop((512,227,975,461)) for im in images],labels,ART/'service-720.png')
            if h==1080 and close:
                pair([im.crop((1118,555,1567,803)) for im in images],labels,ART/'junction-1080.png')
                pair([im.crop((786,490,1570,841)) for im in images],labels,ART/'withdraw-1080.png')
        report['captures'][str(h)]=dict(views=rows,client=new['clientSha256'],coolingRestored=True,
                                         newInstallEntries=1,cameraMatchesB=True,usesPlayerSave=False)
    write(ART/'review.json',report)
    print('Crown section, B and revised:',report['crownTurn'])
    print('Paired original-resolution Shipping stills:',ART)


if __name__=='__main__':
    main()
