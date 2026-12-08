"""Check shape landmarks against the selected boarding photo and sight lines against MAIN832."""
from pathlib import Path
import collections
import json
import sys
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import measure

def main():
    rows,parts=measure.scene()
    base=parts.copy()
    before=measure.tree(rows,base)
    spec=json.loads((HERE/'manifest.json').read_bytes())['parts']
    for key,part in spec.items():
        parts[key]=measure.prior.fbx.batch_models(HERE/part['fbx'])[key]
    after=measure.tree(rows,parts)
    landmarks={
        'outerFold':[(110,165),(145,155),(166,161)],
        'slopeHatch':[(153,130),(155,131),(154,132)],
        'insetCheek':[(140,185),(157,211),(159,251),(159,303),(159,320)],
        'outerJamb':[(191,276),(194,320),(196,350)],
        'slantedFoot':[(113,387),(138,370),(157,345),(154,387)],
    }
    cam=measure.Camera('boarding')
    def ray(tree,cam,x,y):
        loc,n,i,_=tree[0].ray_cast(Vector(cam.eye),Vector(cam.ray(x,y)))
        if i is None:return None,None
        return tree[1][i],n
    probes={}
    for zone,points in landmarks.items():
        for u,v in points:
            x,y=measure.from_board(u,v)
            old,_=ray(before,cam,x,y);new,n=ray(after,cam,x,y)
            probes.setdefault(zone,[]).append(dict(x=x,y=y,before=old,after=new))
    xmin,xmax,ymin,ymax=383,519,426,650
    # Small inspection raster for chronology and cross-checking. Key light
    # directions are purely illustrative; the real material is checked in Shipping.
    cmap={'K01_Ivory':(.84,.81,.74),'K01_Graphite':(.23,.23,.22),'K01_LipShade':(.22,.21,.20),
          'K01_CastSlate':(.27,.27,.26),'K01_SageFrame':(.48,.5,.42),'K01_Sage':(.60,.63,.54),
          'K01_HeatLip':(.38,.27,.21),'K01_NozzleSilver':(.80,.81,.8),'K01_SkirtMetal':(.54,.53,.51),
          'K01_NozzleRubber':(.18,.18,.17),'mat_0239':(.55,.59,.53),'mat_0237':(.29,.30,.28)}
    stat={}
    for name,tree in [('before',before),('after',after)]:
        img=np.empty((ymax-ymin,xmax-xmin,3),np.uint8)
        tag_counts=collections.Counter()
        for y in range(ymin,ymax):
            for x in range(xmin,xmax):
                lab,n=ray(tree,cam,x+.5,y+.5)
                if lab is None:
                    img[y-ymin,x-xmin]=[32,34,34] if y<540 else [150,150,150]
                    continue
                key,sl,idx=lab
                color=cmap.get(sl,(.35,.36,.34));tag_counts[key+'.'+sl]+=1
                light=.54+.43*max(np.array(n)@np.array([-.18,.55,.8]),0.)
                img[y-ymin,x-xmin]=np.uint8(255*light*np.array(color))
        (HERE/(name+'.ppm')).write_bytes(f'P6\n{xmax-xmin} {ymax-ymin}\n255\n'.encode()+img.tobytes())
        stat[name]=dict(tag_counts)
    old_stern=measure.prior.read_view((before[0],[v[:2] for v in before[1]]),measure.prior.VIEWS['stern'])
    new_stern=measure.prior.read_view((after[0],[v[:2] for v in after[1]]),measure.prior.VIEWS['stern'])
    cores={}
    for k in ['part_02513','part_02514']:
        old={p for p,lab in old_stern.items() if lab[0]==k}
        new={p for p,lab in new_stern.items() if lab[0]==k}
        cores[k]=dict(before=len(old),after=len(new),oldSamplesBlocked=len(old-new))
        assert old and old==new,(k,cores[k])
    hull=measure.prior.unchanged_hull(base['part_02484'],parts['part_02484'],14370)
    out=dict(meshHashes={k:p['sha256'] for k,p in spec.items()},sampledLandmarks=probes,
             countsBySlot=stat,sternCores=cores,protectedHull=hull,
             projectedRasterBounds1080=[xmin,ymin,xmax,ymax],source='Full exported FBXs through measured client cameras.')
    print(json.dumps(dict(landmarks=probes,core=cores),indent=1))
    (HERE/'visibility.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
