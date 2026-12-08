"""Refit the two side lights to a five-corner aperture on the MAIN850 cockpit."""
from pathlib import Path
import hashlib
import json
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
LAB = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from K01Boarding843.model import build as door

io = door.io
rows = {r["id"]: r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
origin = np.array([799., 204., 236.1])
forward = np.array([106.3, -18.4, -88.2])
across = np.array([0., 79.6, -48.7])
normal = np.cross(forward, across)
normal /= np.linalg.norm(normal)
basis = np.column_stack([forward, across, normal])
inverse = np.linalg.inv(basis)

# Coordinates along the two edges of the existing glass. Leave the central
# windshield and its dividing bar alone. Split the rear edge to make the
# new corner, retaining the rear-inner endpoint under the fixed canopy roof.
us = np.array([-.90, -.54, -.12, 0., .10, .53, .90, 1., 1.14, 1.55])
vs = np.array([.015, .12, .42, .82, 1., 1.12, 1.90])
rear = np.array([0., .24, 1., .65, .47, .41, 0.])
nose = np.array([0., .12, .41, .85, 1., .80, 0.])
apart = np.array([0., .45, .99, 1., .965, .46, .13, 0., 0., 0.])
lift = np.array([0., 0., 0., 0., .05, .39, .85, 1., .82, 0.])
delta = np.zeros((len(us), len(vs), 3))
# Ease the front half outward toward a plane through the original seam
# and a forward corner at the installed pressure cheek. Carrying this motion
# back to the rear jamb would bulge the side service lid below that jamb.
camera=np.array([1266.193,2310.751,515.188])
new_plane=np.cross(forward,np.array([903.0441,265.9,121.3601])-origin)
for i in range(len(us)):
    for j in range(len(vs)):
        delta[i,j] = apart[i]*rear[j]*(-.273*forward) + lift[i]*nose[j]*(-.0565*forward-.269*across)
        p=origin+us[i]*forward+vs[j]*across+delta[i,j]
        ray=camera-p
        depth_shift=-np.dot(new_plane,p-origin)/np.dot(new_plane,ray)
        v_reach=np.interp(vs[j],[vs[0],.12,1.12,vs[-1]],[0,1,1,0])
        delta[i,j]+=.96*ray*depth_shift*lift[i]*v_reach
# A small, flat return under the roof continues into the upright. All hidden
# corner joins and the outer seal follow the identical material-space map.
depth_knots = [-72., -30., 21., 95.]
bounds = np.array([[us[0], vs[0], depth_knots[0]],[us[-1], vs[-1], depth_knots[-1]]])


def split(poly, values):
    values = np.where(np.abs(values)<1.e-8, 0., values)
    if values.min()>=0: return None, poly
    if values.max()<=0: return poly, None
    low, high = [], []
    for i in range(len(poly)):
        j = i-1
        if values[i]*values[j]<0:
            h = values[j]/(values[j]-values[i])
            pt = poly[j] + h*(poly[i]-poly[j])
            low.append(pt); high.append(pt)
        if values[i]<=0: low.append(poly[i])
        if values[i]>=0: high.append(poly[i])
    return np.asarray(low), np.asarray(high)


def chunks(face, side):
    signed = np.array([1., side, 1.])
    xyz = face[:,:3]*signed
    loc = (xyz-origin)@inverse.T
    if np.any(loc.max(0)<=bounds[0]) or np.any(loc.min(0)>=bounds[1]):
        return None
    poly = np.column_stack([face,loc])
    outside = []
    for axis in range(3):
        for limit,sign in [(bounds[0,axis],1),(bounds[1,axis],-1)]:
            discarded, poly = split(poly,(poly[:,10+axis]-limit)*sign)
            if poly is None: return None
            if discarded is not None: outside.append(discarded[:,:10])
    pieces=[poly]
    # Keep the lower cheek at its installed depth and end the sill flange
    # in it. Slice first so even large original triangles share this return.
    shoulder=np.array([.862,0.,1.])
    offset=187.4+.862*799.
    for height in (-30.,-4.):
        pieces=[q for p in pieces for q in split(p,p[:,:3]@shoulder-offset-height) if q is not None]
    for axis,knots in enumerate([us,vs,depth_knots]):
        for knot in knots[1:-1]:
            pieces=[q for p in pieces for q in split(p,p[:,10+axis]-knot) if q is not None]
    warped=[]
    for p in pieces:
        u,v,depth=p[:,10:].mean(0)
        i=np.clip(np.searchsorted(us,u)-1,0,len(us)-2)
        j=np.clip(np.searchsorted(vs,v)-1,0,len(vs)-2)
        du,dv=us[i+1]-us[i],vs[j+1]-vs[j]
        ux=(p[:,10]-us[i])/du; vy=(p[:,11]-vs[j])/dv
        # Piecewise affine interpolation keeps flat glazing planar and
        # matching edges on separately exported parts exactly coincident.
        for half,s in enumerate(split(p,vy-ux)):
            if s is None: continue
            d0=delta[i,j]
            if half==0:
                dx=delta[i+1,j]-d0
                dy=delta[i+1,j+1]-delta[i+1,j]
            else:
                dy=delta[i,j+1]-d0
                dx=delta[i+1,j+1]-delta[i,j+1]
            g=(d0+((s[:,10]-us[i])/du)[:,None]*dx+((s[:,11]-vs[j])/dv)[:,None]*dy)
            fade=np.interp(s[:,12],depth_knots,[0.,1.,1.,0.])
            heights=s[:,:3]@shoulder-offset
            flange=np.clip((heights+30.)/26.,0.,1.)
            moved=g*(fade*flange)[:,None]
            if np.max(np.abs(moved))<1.e-7:
                outside.append(s[:,:10]); continue
            out=s[:,:10].copy()
            out[:,:3]+=moved*signed
            slope=1/42 if depth< -30 else -1/74 if depth>21 else 0
            for l in range(len(out)):
                jac=np.eye(3)+flange[l]*np.column_stack([fade[l]*dx/du,fade[l]*dy/dv,slope*g[l]])@inverse
                if -30.<heights[l]<-4.:
                    jac+=np.outer(g[l]*fade[l],shoulder)/26.
                assert np.linalg.det(jac)>.11
                n=np.linalg.solve(jac.T,s[l,3:6]*signed)
                out[l,3:6]=n*signed/max(np.linalg.norm(n),1.e-10)
            warped.append(out)
    return outside+warped if warped else None


def form(mesh):
    touched=0
    for side in (1,-1):
        new=io.Surface()
        for f,slot in zip(mesh.faces,mesh.slots):
            parts=chunks(f,side)
            if parts is None:
                new.faces.append(f); new.slots.append(slot)
            else:
                touched+=1
                for p in parts: new.add(p,slot)
        mesh=new
    # Intersecting a cut plane almost exactly at an old vertex can create
    # submicron edges. Those collapse at FBX/Unreal position precision.
    p=np.asarray(mesh.faces)[:,:,:3]
    keep=np.min(np.max(np.abs(p-np.roll(p,1,axis=1)),axis=2),axis=1)>.0002
    mesh.faces=[f for f,ok in zip(mesh.faces,keep) if ok]
    mesh.slots=[s for s,ok in zip(mesh.slots,keep) if ok]
    return mesh,touched


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE=HERE
    art=LAB.parent/'Starship-Interior/artifacts/gameplay-art'
    hood=art/'ART-K01-01-exterior-refinement-v1/candidate-hood-surface-p6/fbx/part_02463.fbx'
    actors={v['actor']:v for v in json.loads((LAB/'SourceData/runtime-bindings.json').read_bytes())['actors']}
    parts={}
    forward_key=door.FORWARD
    stock,spec,uv,_=door.load_mesh(TOOLS/'K01Access850/model',forward_key,np.zeros(3))
    new,n=form(stock)
    io.ORIGINS[forward_key]=np.zeros(3)
    io.ASSET='/Game/K01Windshield831'
    parts[forward_key]=io.register(forward_key,new,spec['slotAssets'],uv,spec['sha256'],dict(changedInputTriangles=n))
    ids={1821,1823,1838,1839,2242,2244,*range(2454,2467)}
    for batch in sorted({rows[f'part_{i:05}']['fbx'] for i in ids}):
        path=LAB/'SourceData/FBX'/batch
        keys={f'part_{i:05}' for i in ids if rows[f'part_{i:05}']['fbx']==batch}
        for key,raw in io.source.batch_models(path,keys).items():
            private=key=='part_02463'
            src=hood if private else path
            if private: raw=io.source.batch_models(hood,{key})[key]
            pivot=io.ORIGINS[key]
            new,n=form(io.read_surface(raw,100,pivot))
            if not n: continue
            assert not actors[key]['collisionEnabled']
            output=key if private else path.stem+'_'+key
            io.ORIGINS[output]=pivot
            materials={s:'/Game/Wayfarer/Materials/Instances/MI_'+s for s in raw['slots']}
            if private: materials['mat_k01hood588']='/Game/Wayfarer/Inspection588/K01Hood/Materials/MI_K01Hood588'
            io.ASSET='/Game/Wayfarer/Inspection588/K01Hood' if private else '/Game/Wayfarer'
            row=io.register(output,new,materials,list(raw['UV']),hashlib.sha256(src.read_bytes()).hexdigest(),
                            dict(changedInputTriangles=n))
            parts[output]=row
    for row in parts.values(): row['sourcePivotCm']=row['pivotCm']
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=parts),indent=2),encoding='utf8')
    print('CANOPY851',[(k,r['triangles']) for k,r in parts.items()],flush=True)

if __name__=='__main__':
    main()
