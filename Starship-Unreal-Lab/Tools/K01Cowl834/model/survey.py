from pathlib import Path
import sys,json
from hashlib import sha256
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
OLD=LAB/'Tools/K01Cowl833/model'
sys.path.insert(0,str(OLD))
import build as cowl
measure=cowl.survey
SPECS=json.loads((OLD/'manifest.json').read_bytes())['parts']

def scene():
    rows,parts=measure.scene()
    for name,spec in SPECS.items():
        f=OLD/spec['fbx']
        assert sha256(f.read_bytes()).hexdigest()==spec['sha256']
        parts[name]=measure.prior.fbx.batch_models(f)[name]
    return rows,parts

def triangles(rows,parts,k):
    m=parts[k]
    v=m['V']*[100,-100,100]+rows[k]['origin']
    return v[m['corners'][measure.prior.fbx.triangles(m)]]

def bvh(tri):
    xyz=tri.reshape(-1,3)
    return BVHTree.FromPolygons(xyz.tolist(),np.arange(len(xyz)).reshape(-1,3).tolist(),all_triangles=True)

def zones(rows,parts):
    h=triangles(rows,parts,'part_02484')
    feat=SPECS['part_02484']['features']
    def pick(k):
        s=feat['starboard'+k]; i=s['firstTriangle'];return h[i:i+s['triangles']]
    s=parts['part_02488']
    sl=np.array(s['slots'])[np.repeat(s['mat'],s['sizes']-2)]
    shoulder=triangles(rows,parts,'part_02488')
    c=triangles(rows,parts,'part_02479');m=parts['part_02479']
    ck=np.array(m['slots'])[np.repeat(m['mat'],m['sizes']-2)]
    assets={'cap':pick('Canopy'),'shoe':pick('Shoe'),'cheek':c[ck=='K01_CastSlate'],
            'cheek-back':c[ck=='K01_LipShade'],'jamb':c[ck=='K01_SageFrame'],
            'beam':shoulder[sl=='K01_PanelPaint'], 'frame':shoulder[sl=='K01_SageFrame'],
            'original-engine':c[:1658],'ring':triangles(rows,parts,'part_02476')}
    return assets

def ray(scene,origin,direction):
    pos,n,i,dist=scene.ray_cast(Vector(origin),Vector(direction))
    return None if i is None else np.asarray(pos)

def report():
    rows,parts=scene();sources=zones(rows,parts)
    for key,t in sources.items():
        a=t[t[:,:,0].min(1)<-880]
        if not len(a):continue
        print('bounds',key,a.min((0,1)).round(2),a.max((0,1)).round(2))
        if key in ('cheek','beam','jamb'):
            print('corners',key, np.unique(np.round(a.reshape(-1,3),1),axis=0)[::max(1,len(a)//50)])
    cam=measure.Camera('stern');wall,labels=measure.tree(rows,parts)
    for y in (578,584,590,596,602,608,614,620,626,632,638,644):
        spans=[];cur=None
        for x in range(725,843):
            p,n,i,_=wall.ray_cast(Vector(cam.eye),Vector(cam.ray(x+.5,y+.5)))
            lab='sky' if i is None else labels[i][0][-3:]+'-'+labels[i][1]
            if cur!=lab:
                spans.append((x,lab,[round(v) for v in p] if p else []));cur=lab
        print('aft',y,spans)
    trees={k:bvh(v) for k,v in sources.items()}
    for x in (-1140,-1130,-1120,-1100,-1070,-1050,-1025,-1000,-985,-970,-957,-945,-933,-911):
        for y in (610,620,630,640):
            hits={}
            for k in ['cap','cheek','shoe','jamb','beam','frame']:
                a=ray(trees[k],(x,y,390),(0,0,-1));b=ray(trees[k],(x,y,-180),(0,0,1))
                if a is not None: hits[k]=[round(b[2],1),round(a[2],1)]
            if hits:print('slice',x,y,hits)
if __name__=='__main__':report()
