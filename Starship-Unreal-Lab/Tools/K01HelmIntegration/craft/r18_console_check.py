"""Check R18 pressed sheet/trim in R17's shipping camera and measure their attachment geometry."""
import hashlib
import json
import re
import sys
from pathlib import Path

import bpy
import bmesh
import numpy as np
from mathutils import Vector

here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parent / 'fit')]
import door_glass_clearance as fit
import r18_console_worktops as model

ev = here.parents[2] / 'Automation/Evidence/K01HelmIntegration'
fit.NATIVE = ev / 'native-r17'
out = ev / 'craft-r18/inspection'
g = bpy.context.evaluated_depsgraph_get()


def coords(obj):
    return np.asarray([list(v.co) for v in obj.data.vertices], dtype=np.float64)


def geometry_id(obj):
    return hashlib.sha256(coords(obj).tobytes()).hexdigest()


def topology(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    opened = sum(not e.is_manifold for e in bm.edges)
    reversed_edges = sum(e.is_manifold and not e.is_contiguous for e in bm.edges)
    volume = bm.calc_volume(signed=True)
    bm.free()
    assert opened == reversed_edges == 0 and volume > 0, (obj.name,opened,reversed_edges,volume)
    return dict(openEdges=opened, opposedWindingErrors=reversed_edges, solidVolumeCm3=round(volume, 4))


def cable_geometry(saddle, sign):
    surface = model.capture_skin(saddle)
    def cross(y, h):
        t = (y-78.7)/50
        x = 873-10.6*t+.104*h
        z = 94.5+22*t+h
        hit, point, _, _ = surface.ray_cast(Vector((x-8., sign*y, z)), Vector((1,0,0)), distance=16.)
        return x-point.x if hit else None
    # Bracket the actual opening through both faces independently of the loft recipe.
    def boundary(c, sgn, height):
        a,b = 0.,22. if not height else 9.
        for _ in range(23):
            m = (a+b)*.5
            sample = cross(102.6, c+sgn*m) if height else cross(c+sgn*m, 7.9)
            if sample is None:a = m
            else:b = m
        return c+sgn*(a+b)*.5
    left,right=boundary(102.6,-1,False),boundary(102.6,1,False)
    bottom,top=boundary(7.9,-1,True),boundary(7.9,1,True)
    return dict(widthCm=round(right-left,4),heightCm=round(top-bottom,4),
                fixingLandDepthCm=[round(cross(y,7.2),5) for y in (85.0,121.2)])


def camera(source, name):
    meta = next(r for r in json.loads((ev/source/'phase-108.json').read_bytes())['presentationMetrics']['samples'] if r['view']==name)
    def tuple3(t):
        return np.asarray([float(v) for v in re.findall(r'=([-+.\d]+)',t)])
    eye = tuple3(meta['eye'])
    pitch, yaw, _ = np.deg2rad(tuple3(meta['rotation']))
    f = np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    r = np.array([-np.sin(yaw),np.cos(yaw),0.])
    return eye, f, r, np.cross(f,r), 960./np.tan(np.deg2rad(meta['fov']/2))


def object_triangles(obj):
    evaluated = obj.evaluated_get(g)
    mesh = evaluated.data
    points = np.asarray([list(evaluated.matrix_world @ v.co) for v in mesh.vertices]) * [1.,-1.,1.]
    mesh.calc_loop_triangles()
    ids = np.array([list(t.vertices) for t in mesh.loop_triangles])
    names = [mesh.materials[t.material_index].name for t in mesh.loop_triangles]
    return points[ids], names


def samples(names, additions):
    shots = {'pilot-workspace-clean':'craft-r11/shipping/helm/haven/1080',
             'port-screen-pillar':'craft-r16/shipping/haven/1080',
             'starboard-screen-pillar':'craft-r16/shipping/haven/1080',
             'over-shoulder-clean':'craft-r11/shipping/helm/haven/1080'}
    samples = [(269,645),(1295,932),(369,442),(1560,570),(1030,325),
               (890,550),(1010,550),(950,780),(890,850),(910,660)]
    # Include the panel-centre and corners of every changed object's image bounds.
    # Sample on the model itself then project, so the same node can be checked when visible.
    parsed = {}
    for name in shots:
        e,f,r,u,s = camera(shots[name],name)
        coords2 = set(samples)
        for nm in additions | {n for n in names if 'service saddle and rolled' in n or 'end cheek and lower return' in n or 'pillar service tray' in n}:
            obj = bpy.data.objects[nm]
            pts = coords(obj) * [1,-1,1] - e
            valid = pts @ f > 1
            pts = pts[valid]
            if not len(pts):continue
            xy = np.column_stack((960+s*(pts@r)/(pts@f),540-s*(pts@u)/(pts@f)))
            for i in np.linspace(0,len(xy)-1,63).astype(int):
                x,y=xy[i].round().astype(int)
                if 0<x<1920 and 0<y<1080:coords2.add((int(x),int(y)))
        for x,y in sorted(coords2):
            parsed[name,x,y]=(e,fit.unit(f+(x+.5-960)/s*r+(540-y-.5)/s*u))
    rays=list(parsed.values());ey=np.asarray([p[0] for p in rays]);direction=np.asarray([p[1] for p in rays])
    results={k:[None]*len(rays) for k in ('before','after')}
    def fill(nm,tris,mats,which):
        with np.errstate(divide='ignore',invalid='ignore'):
            bb=fit.bounds(tris);dist=(bb[:,None,:]-ey)/direction
        a=np.minimum(*dist);b=np.maximum(*dist);mask=np.flatnonzero(np.maximum(0,a.max(1))<=b.min(1))
        if not len(mask):return
        tree=fit.tree(tris)
        for j in mask:
            if all(results[w][j] is not None and results[w][j][0]<np.max(a[j]) for w in which):continue
            eye,vec=rays[j];_,_,idx,d=tree.ray_cast(Vector(eye),Vector(vec))
            if idx is None:continue
            for w in which:
                if results[w][j] is None or d<results[w][j][0]:results[w][j]=(d,nm,mats[idx])
    for native,tris in fit.candidate_triangles():
        nm=native['object'];mats=[n for n,_,cnt in native['primitiveRanges'] for _ in range(cnt)]
        fill(nm,tris,mats,['before'] if nm in names else ['before','after'])
    for nm in sorted(names|additions):
        tris,mats=object_triangles(bpy.data.objects[nm]);fill(nm,tris,mats,['after'])
    output={}
    for idx,k in enumerate(parsed):
        before,after=[results[p][idx] for p in ('before','after')]
        if not after or after[1] not in names|additions:continue
        key=f'{k[0]} | {after[1]} | {after[2]}'
        V=output.setdefault(key,dict(rays=0, examples=[]));V['rays']+=1
        if len(V['examples'])<3 or (k[1],k[2]) in samples:
            V['examples'].append(dict(x=k[1],y=k[2],before=before,after=after))
    return dict(totalCameraRays=len(parsed),firstHits=output)


def main():
    assert Path(bpy.data.filepath).name=='K01-flightdeck-craft-r17.blend'
    tags=('Port','Starboard')
    preserve={o.name:geometry_id(o) for o in bpy.data.objects if o.type=='MESH' and
              ('mfd-' in o.name or 'LCD on recessed bonded layer' in o.name or o.name in
               ('Sidewall | folded deck return.005','Sidewall | folded deck return','Binnacle | moulded brow end return'))}
    origin={o.name:coords(o) for o in bpy.data.objects if o.type=='MESH' and
            any(o.name==tag+' | '+name for tag in tags for name in ('aft equipment shoulder','pillar service tray','rolled aft end cheek and lower return'))}
    def get_saddles():
        return {tag:cable_geometry(bpy.data.objects['R8 | '+tag.lower()+' formed service saddle and rolled cable window'],sign)
                for tag,sign in [('Port',1),('Starboard',-1)]}
    old_saddles=get_saddles()
    rows=model.apply()
    additions={r['object'] for r in rows if isinstance(r,dict)}
    edits={r for r in rows if isinstance(r,str)}
    assert(len(edits),len(additions))==(10,4)
    assert all(geometry_id(bpy.data.objects[n])==h for n,h in preserve.items())
    new_saddles=get_saddles()
    for tag in tags:
        for dim in ('widthCm','heightCm'):
            assert abs(old_saddles[tag][dim]-new_saddles[tag][dim])<.01, (tag,dim)
    results=dict(changes=rows, geometryUnchanged=list(preserve), measurements={}, closedSolids={},
                 clearRolledCableApertures={'before':old_saddles,'after':new_saddles})
    for tag in tags:
        n=tag+' | aft equipment shoulder';host=bpy.data.objects[n]
        for s in (n,tag+' | pillar service tray'):
            obj=bpy.data.objects[s];old=origin[s];new=coords(obj);delta=new-old
            A=old.reshape((-1,38,3));D=delta.reshape(A.shape)
            results['measurements'][s]=dict(maxDrawCm=round(float(-delta[:,2].min()),4),
                xyMotionCm=round(float(np.max(abs(delta[:,:2]))),5),
                endRingsDeltaCm=round(float(abs(D[[0,-1]]).max()),5))
            assert abs(D[[0,-1]]).max()<.00005 and np.max(abs(delta[:,:2]))<.00005
            if 'pillar' in s:
                ix=(A[:,0,0]<750)|(A[:,0,0]>811)
                results['measurements'][s]['outerFixingLandMotionCm']=round(float(abs(D[ix]).max()),5)
                assert abs(D[ix]).max()<.00005
        n=tag+' | rolled aft end cheek and lower return';ob=bpy.data.objects[n]
        faces=coords(ob).reshape(2,45,39,3);orig=origin[n].reshape(11,18,3)
        clips=[[faces[0,gx,gy] - orig[px,py] for gx,px in [(0,0),(-1,-1)] for gy,py in [(0,0),(-1,8)]]]
        results['measurements'][n]=dict(maxCornerMovementCm=round(float(np.abs(clips).max()),5))
        assert np.abs(clips).max()<.00005
        nm=next(k for k in additions if k.startswith('R18 | '+tag))
        mat=bpy.data.objects[nm];p=coords(mat);host=model.capture_skin(host);layer=81*37
        values=np.array([v[2]-model.landing(host,*v[:2]) for v in p])
        results['measurements'][nm]=dict(undersideEmbedCm=(-values[layer:].max(),-values[layer:].min()),
             topAbovePressedSheetCm=(values[:layer].min(),values[:layer].max()))
        assert np.all(values[layer:]<-.07) and np.min(values[:layer])>0
        for o in (mat,ob,bpy.data.objects['R8 | '+tag.lower()+' formed service saddle and rolled cable window']):
            results['closedSolids'][o.name]=topology(o)
    for nm in additions:
        if 'drive' in nm:results['closedSolids'][nm]=topology(bpy.data.objects[nm])
    results.update(samples(edits, additions))
    (out/'console-source-fit.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in results.items() if k not in ('firstHits','changes')},indent=1))
    print('visible exact hits:', *results['firstHits'].keys(),sep='\n')

main()
