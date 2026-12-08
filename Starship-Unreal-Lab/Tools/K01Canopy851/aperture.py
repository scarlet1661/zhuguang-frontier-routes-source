"""Compare first-hit glazing and sightlines on the exported MAIN850/851 cockpit."""
import json
from pathlib import Path
import sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'K01ShellMatch830/forward'))
from skin import source
OUT=LAB/'Automation/Evidence/K01Canopy851/review'
DATA=LAB/'SourceData'
rows={r['id']:r for r in json.loads((DATA/'import-manifest.json').read_bytes())['parts']}
art=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
pane={'part_01821','part_01822','part_01823'}
liner=art/'ART-K01-04-cockpit-structure-v1/candidate-liner-p0'
meta=json.loads((HERE/'model/manifest.json').read_bytes())['parts']
forward='SM_K01_ForwardShell829'

def native_tri(raw,p):
    return (raw['V']*np.array([100,-100,100])+p)[raw['corners'][source.triangles(raw)]]

def tre(source):
    tris=np.concatenate(source)
    return BVHTree.FromPolygons(tris.reshape(-1,3).tolist(),np.arange(len(tris)*3).reshape(-1,3).tolist(),all_triangles=True)

def scene():
    before={}
    ids={*range(1821,1824),1838,1839,*range(2452,2467),122,124,127,128,*range(2241,2245)}
    for path in sorted({rows[f'part_{i:05}']['fbx'] for i in ids}):
        keys={f'part_{i:05}' for i in ids if rows[f'part_{i:05}']['fbx']==path}
        for k,raw in source.batch_models(DATA/'FBX'/path,keys).items():
            before[k]=native_tri(raw,np.array(rows[k]['origin']))
    originals={'part_02463':art/'ART-K01-01-exterior-refinement-v1/candidate-hood-surface-p6/fbx/part_02463.fbx',
               forward:HERE.parent/'K01Access850/model'/(forward+'.fbx')}
    for i in (122,127,2241,2243):
        k=f'part_{i:05}'
        originals[k]=liner/'fbx'/(k+'_LOD0.fbx')
    for k,path in originals.items():
        p=source.batch_models(path)
        before[k]=native_tri(next(iter(p.values())),np.array(rows[k]['origin']) if k in rows else np.zeros(3))
    after=before.copy()
    for k,row in meta.items():
        target=k[-10:] if k.startswith('batch_') else k
        assert target in before
        after[target]=native_tri(source.batch_models(HERE/'model'/row['fbx'],{k})[k],row['pivotCm'])
    return before,after

def shot(camera,dir,tree,max_len=4000):
    return tree.ray_cast(camera,dir,max_len)[3]

def main():
    before,after=scene()
    eye=Vector((725,0,187))
    e=Vector((1266.193,2310.751,515.188))
    pitch,yaw=np.deg2rad([-8.435337,-120.825222])
    look=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0]);up=np.cross(look,right)
    scene_masks=[]; central=[]; panes=[]
    for m in (before,after):
        cover=tre([v for k,v in m.items() if k not in pane])
        window=tre([m['part_01821']])
        center=tre([m['part_01822']])
        mask=set()
        for y in range(505,628):
            for x in range(1328,1436):
                ray=Vector(look+(right*(x+.5-960)+up*(540-y-.5))*np.tan(np.deg2rad(38))/960).normalized()
                hit=shot(e,ray,window)
                if hit is not None and shot(e,ray,cover,max(0.,hit-.08)) is None:mask.add((x,y))
        scene_masks.append(mask)
        clear=set()
        for i,(a,b,c) in enumerate(before['part_01822']):
            for j in range(1,15):
                for k in range(1,16-j):
                    pt=a+(b-a)*j/16+(c-a)*k/16
                    ray=(Vector(pt)-eye).normalized()
                    if shot(eye,ray,center) is not None and shot(eye,ray,cover) is None:clear.add((i,j,k))
        central.append(clear)
    a,b=scene_masks
    def span(mask,y):
        xs=[x for x,py in mask if py==y]
        return [min(xs),max(xs)] if xs else []
    result=dict(scope='Side glazing first hit from boarding view across frame and cabin liner meshes; central rays from fixed pilot eye, same points and directions.',
                frontGlassIdentical=bool(np.array_equal(before['part_01822'],after['part_01822'])),
                centerClearBefore=len(central[0]),centerClearAfter=len(central[1]),centerLost=len(central[0]-central[1]),
                centerGained=len(central[1]-central[0]),glassVisiblePixels=[len(a),len(b)],
                newlyGlazedPixels=len(b-a),closedBySillPixels=len(a-b),
                rows={str(y):[span(a,y),span(b,y)] for y in (526,530,538,545,552,560,600,610,615,620)})
    assert result['centerLost']==0 and result['frontGlassIdentical'] and result['newlyGlazedPixels']>0
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'aperture.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(result)

if __name__=='__main__':main()
