"""Player-camera regression for the missing near wall. Backfaces never count as hits."""
import json
import re
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parents[2]/'Automation/Evidence/K01HelmIntegration'
sys.path[:0] = [str(HERE),str(HERE.parent/'fit')]
import door_glass_clearance as fit
import r21_cabinet_repair as repair
from r20_console_cabinet import COVER, LOCKS


def native(rev):
    fit.NATIVE = EVIDENCE/('native-r'+str(rev))
    return next(t for row,t in fit.candidate_triangles() if row['object']==repair.HOST)


def front_tree(mesh,eye):
    n=np.cross(mesh[:,1]-mesh[:,0],mesh[:,2]-mesh[:,0])
    front=np.einsum('ij,ij->i',mesh[:,0]-eye,n)>0
    return fit.tree(mesh[front]) if front.any() else None


def source(o):
    m=o.data;m.calc_loop_triangles()
    pts=np.array([tuple(o.matrix_world@v.co) for v in m.vertices])*[1,-1,1]
    return pts[np.array([tri.vertices[:] for tri in m.loop_triangles])]


def triple(s):
    return np.asarray([float(q) for q in re.findall(r'=([-+.\d]+)',s)])


def scope_blockers():
    # Only occluders between these two in-cabin cameras and the old wall matter.
    lower=np.array([500.,-25.,52.]);upper=np.array([820.,226.,185.])
    def near(a,b):return (a<=upper).all() and (b>=lower).all()
    fit.NATIVE=EVIDENCE/'native-r20'
    blocks=[];fittings=[]
    for row,t in fit.candidate_triangles():
        name=row['object']
        if name in (COVER,LOCKS):
            fittings.append(t)
        elif name!=repair.HOST and near(*fit.bounds(t)):
            blocks.append(t)
    manifest=json.loads((HERE.parents[2]/'SourceData/import-manifest.json').read_bytes())['parts']
    retired=set(json.loads((fit.NATIVE/'shipping-flightdeck.json').read_bytes())['retire'])
    keep=[r for r in manifest if r['id'] not in retired and near(np.array(r['boundsMin']),np.array(r['boundsMax']))]
    blocks.extend(fit.native_triangles(keep).values())
    return np.concatenate(blocks),np.concatenate(fittings)


def cast(tree,eye,ray):
    if tree is None:return float('inf')
    d=tree.ray_cast(eye,ray)[3]
    return d if d is not None else float('inf')


def check_camera(meta,tris,original,surround,blockers,fittings):
    eye=triple(meta['eye']);pitch,yaw,_=np.deg2rad(triple(meta['rotation']))
    front=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0]);up=np.cross(front,right)
    focus=960/np.tan(np.deg2rad(meta['fov']/2))
    ys,xs=np.mgrid[3:1080:8,3:1920:8];xy=list(zip(xs.ravel(),ys.ravel()))
    spots=[(1174,455),(1700,830)] if meta['view']=='starboard-screen-pillar' else []
    xy.extend(spots)
    trees=[front_tree(t,eye) for t in (original,surround,tris[19],tris[20],tris[21],blockers,fittings)]
    e=Vector(eye);samples=0;misses=0;missing_before=0;max_error=0.;examples={}
    for x,y in xy:
        ray=Vector(fit.unit(front+(x+.5-960)/focus*right+(540-y-.5)/focus*up))
        d=cast(trees[0],e,ray)
        if d==float('inf'):continue
        v=cast(trees[1],e,ray)
        if abs(v-d)>.005:continue  # Actual cutout stays open. Its insert was already checked in R20.
        if min(cast(trees[5],e,ray),cast(trees[6],e,ray))<d-.003:continue
        d19,d20,d21=(cast(t,e,ray) for t in trees[2:5])
        if abs(d19-d)>.005:continue
        samples+=1
        missing_before+=abs(d20-d)>.007
        misses+=abs(d21-d)>.007
        max_error=max(max_error,abs(d21-d))
        if (x,y) in spots:
            examples[str((x,y))]=dict(r19=round(d19,4),r20=round(d20,4) if np.isfinite(d20) else None,r21=round(d21,4))
    assert samples>100 and missing_before>.97*samples and misses==0,(meta['view'],samples,missing_before,misses)
    if spots:assert len(examples)==len(spots),examples
    return dict(screenGridStridePx=8,visiblyExposedWallSamples=samples,r20WrongFirstSurfaces=missing_before,
                r21WrongFirstSurfaces=misses,maxDepthDifferenceFromUncutR19_cm=max_error,
                exactPixelFrontDepthCm=examples)


def main():
    o=bpy.data.objects[repair.HOST]
    runs_native='--native' in sys.argv
    patch,stats=repair.surface_data(o.data)
    v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])*[1,-1,1]
    expected=v[np.array(patch)]
    tris={19:native(19),20:native(20)}
    if runs_native:
        tris[21]=native(21)
    else:
        assert Path(bpy.data.filepath).stem.endswith('r20')
        repair.apply();tris[21]=source(o)
    original=v[np.array([repair.OUTER])]
    blockers,fittings=scope_blockers()
    records=json.loads((EVIDENCE/'craft-r20/shipping/haven/1080/phase-108.json').read_bytes())['presentationMetrics']['samples']
    cameras={}
    for name in ('starboard-screen-pillar','starboard-hand-clean'):
        m=next(s for s in records if s['view']==name)
        cameras[name]=check_camera(m,tris,original,expected,blockers,fittings)
    report=dict(source='final native-r21/K01-helm.glb' if runs_native else 'editable R20 with R21 applied',geometry=stats,
                triangleCounts={str(k):len(v) for k,v in tris.items()},cameras=cameras)
    out=EVIDENCE/'craft-r21/inspection'/('frontface-native.json' if runs_native else 'frontface-source.json')
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2),encoding='utf8')
    print(json.dumps(cameras))


if __name__=='__main__':main()
