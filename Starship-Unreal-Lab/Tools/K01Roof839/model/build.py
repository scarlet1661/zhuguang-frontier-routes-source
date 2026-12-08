"""Rebuild both roof grilles and service covers in the cumulative MAIN835 hull."""
from pathlib import Path
import json
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(TOOLS))
from K01Nozzle832.model import build as io
from K01Service838.model.build import corner_errors

S = io.stern
UP = np.array([0., 0., 1.])
KEY = 'part_02484'
BASE = TOOLS/'K01Cowl835/model'
PAINT, SEAL, WELL = S.PAINT, S.GRAPHITE, 9


def perimeter(loop, width, steps):
    return S.subdivide(S.inset(loop, width), steps)


def walls(mesh, a, b, material, inward=False):
    for i, (p, q) in enumerate(zip(a, np.roll(a, -1, axis=0))):
        j = (i+1) % len(a)
        tangent = q-p
        out = np.array([tangent[1], -tangent[0], 0.])
        hint = UP*.5 + (-1 if inward else 1)*out/max(np.linalg.norm(out), 1.e-5)
        for tri in [[p,q,b[j]], [p,b[j],b[i]]]:
            S.facet(mesh,tri,hint,material)


def cover(mesh, skin, side, record):
    # A removable lid carried by an underlying pressed plinth. Its crown slopes
    # outboard to face the boarding eye; the port rim bends around the real mast.
    footprint = np.array([[36.,173.],[63,128],[112,106],[506,106],[563,119],[610,142],
                          [628,183],[625,218],[606,242],[559,272],[159,320],[91,319],
                          [48,291],[31,261]],float)
    if side < 0:
        footprint=np.insert(footprint,3,[[169,106],[169,157],[296,157],[296,106]],axis=0)
        footprint[:,1]*=-1
        footprint=footprint[::-1].copy()
    edge_count=np.maximum(1,np.ceil(np.linalg.norm(np.roll(footprint,-1,axis=0)-footprint,axis=1)/23).astype(int))

    def crown(q):
        x,y=q
        height=365.7-.157*(abs(y)-110)-.010*(x-120)
        if side<0:height-=14.
        return height - 2.2*(max(0.,(x-510)/118)**2)

    def band(width, height):
        points=perimeter(footprint,width,edge_count)
        return np.array([[x,y,height(np.array([x,y]))] for x,y in points])

    def floor(q):
        v=skin.hit(*q)
        assert v is not None,tuple(q)
        return v
    def step_height(q):
        return min(crown(q)-12., max(floor(q)+3.,crown(q)-23.))
    # The foot trims into the existing deck. Above it, a compact positive
    # retainer and a recessed gasket meet the underside of the painted lid.
    with record('08 mounting plinth and gasket'):
        stages=[(-1.1,lambda q:floor(q)-1.25,PAINT),
                (1.0,lambda q:floor(q)+.55,PAINT),
                (4.2,step_height,PAINT),(7.3,lambda q:step_height(q)+.9,PAINT),
                (8.3,lambda q:step_height(q)+1.3,SEAL),
                (8.1,lambda q:crown(q)-11.8,WELL),
                (3.6,lambda q:crown(q)-10.8,SEAL)]
        for a,b in zip(stages,stages[1:]):
            walls(mesh,band(*a[:2]),band(*b[:2]),b[2])
    with record('08 continuous hem, edge brake and crown'):
        # Keep broad visible bevels with small true radii on their two ends.
        stages=[(3.6,-10.8),(.8,-10.3),(.05,-9.4),(0.,-8.4),(.35,-7.6),
                (1.0,-6.85),(10.,-.9),(11.2,-.3),(12.5,-.08),(14.,0.)]
        for (wa,ha),(wb,hb) in zip(stages,stages[1:]):
            walls(mesh,band(wa,lambda q:crown(q)+ha),band(wb,lambda q:crown(q)+hb),PAINT)
        # The two catches land in openings in this single surface.
        centres=[(196.,side*231.),(522.,side*211.)]
        openings=[S.clipped(x-23.5,x+23.5,y-16.,y+16.,3.2) for x,y in centres]
        def top(q,h):
            return np.r_[q,crown(q)+h]
        S.cap(mesh,perimeter(footprint,14.,edge_count),openings,top,0.,UP,PAINT,37.)
    for i,(hole,(x,y)) in enumerate(zip(openings,centres),1):
        with record('08 recessed latch '+str(i)):
            # Flushed rectangular cup and folded U pull; two real legs under
            # the pull carry it into the pocket, with a cut-through finger gap.
            for wa,wb,ha,hb,mat in [(0,1.15,0.,-.4,PAINT),(1.15,2.25,-.4,-1.4,SEAL),
                                    (2.25,3.15,-1.4,-7.6,WELL)]:
                S.loft(mesh,S.inset(hole,wa),S.inset(hole,wb),ha,hb,top,UP,mat,True)
            S.cap(mesh,S.inset(hole,3.15),[],top,-7.6,UP,WELL)
            for dx in (-13.,13.):
                leg=S.clipped(x+dx-2.1,x+dx+2.1,y-4.6,y+4.6,.8)
                S.loft(mesh,leg,leg,-7.65,-1.25,top,np.zeros(3),SEAL)
            pull=S.clipped(x-16,x+16,y-5.3,y+5.3,1.8)
            rim=S.inset(pull,1.)
            S.loft(mesh,pull,pull,-2.7,-1.2,top,np.zeros(3),SEAL)
            S.loft(mesh,pull,rim,-1.2,-.6,top,UP,PAINT)
            S.cap(mesh,rim,[],top,-.6,UP,PAINT)


def vent(mesh, skin, side, record):
    outline=S.vent_outline(side)
    divisions=(14,1,12,1,14,1,12,1)
    def skin_z(q):
        return skin.hit(*q)
    def top_z(q):
        x,y=q
        return 374.-.063*(x+406)-.17*(abs(y)-113)
    def ring(w,fn):
        return np.array([[*q,fn(q)] for q in perimeter(outline,w,divisions)])
    def project(q,h):
        return np.r_[q,top_z(q)+h]
    with record('07 skirt, continuous seat and recessed well'):
        # A sloped skirt bridges actual roof pitch to the grille plane. Extend
        # the flange slightly past the complete existing aperture on all sides.
        stages=[(-6.,lambda q:skin_z(q)-.9,PAINT),(-5.4,lambda q:skin_z(q)+.6,PAINT),
                (2.0,lambda q:top_z(q)-1.25,PAINT),(3.,lambda q:top_z(q)-.4,PAINT),
                (4.2,top_z,PAINT),(11.3,top_z,PAINT),
                (13.,lambda q:top_z(q)-1.1,SEAL),(14.,lambda q:top_z(q)-3.0,SEAL),
                (14.7,lambda q:top_z(q)-25.,WELL)]
        for i,(a,b) in enumerate(zip(stages,stages[1:])):
            walls(mesh,ring(*a[:2]),ring(*b[:2]),b[2],i>=5)
        floor=perimeter(outline,14.7,divisions)
        S.cap(mesh,floor,[],project,-25.,UP,WELL)
    with record('07 overlapping dark cooling slats'):
        # Camera sees the forward/downward return of each blade. Dark spaces
        # remain between crests; the well sits behind them at a real depth.
        for y in (145.,178.,211.,244.,277.,306.):
            profile=[(y-12.,-15.5),(y-10.,-14.8),(y+2.7,-4.3),(y+4.7,-3.6),
                     (y+6.6,-3.6),(y+7.6,-4.7),(y+7.4,-13.),(y+3.8,-14.1)]
            sections=[np.array([project(np.array([x,side*v]),h) for v,h in profile])
                      for x in (-397.,-159.)]
            a,b=sections
            c=(a.mean(0)+b.mean(0))/2
            for i in range(len(a)):
                j=(i+1)%len(a)
                vs=[a[i],a[j],b[j],b[i]]
                S.facet(mesh,vs,np.mean(vs,0)-c,SEAL if i in (3,4) else WELL)
            for section,sg in zip(sections,(-1,1)):
                S.facet(mesh,section,[sg,0,0],WELL)
    with record('07 two transverse threaded ties'):
        for x in (-316.,-231.):
            r=S.clipped(x-2.0,x+2.0,124.,319.,.85)
            if side<0:r=r[::-1]*[1.,-1.]
            S.loft(mesh,r,r,-6.,-3.65,project,np.zeros(3),WELL)
            S.loft(mesh,r,S.inset(r,.55),-3.65,-3.2,project,UP,SEAL)
            S.cap(mesh,S.inset(r,.55),[],project,-3.2,UP,SEAL)


def main():
    from contextlib import contextmanager
    bpy.ops.wm.read_factory_settings(use_empty=True)
    original=json.loads((BASE/'manifest.json').read_bytes())['parts'][KEY]
    origin=io.ORIGINS[KEY]
    file=BASE/original['fbx']
    assert S.hashlib.sha256(file.read_bytes()).hexdigest()==original['sha256']
    raw=io.source.batch_models(file,{KEY})[KEY]
    mesh=io.read_surface(raw,100,origin)
    skin=S.Roof(io.source.batch_models(S.STOCK,{KEY})[KEY],origin)
    # Only the two named roof features from MAIN830 are removed. Reproduce
    # their original triangles and match each complete range before replacing.
    positions=np.array(mesh.faces)[:,:,:3]
    keep=np.ones(len(positions),dtype=bool)
    for side in (-1,1):
        for fn in (S.inspection_cover,S.upper_heat_exchanger):
            old=io.Surface()
            fn(old,skin,side)
            sample=np.asarray(old.faces)[0,:,:3].mean(axis=0)
            possible=np.where(np.abs(positions.mean(1)-sample).max(1)<.002)[0]
            found=[]
            for i in possible:
                if i+len(old.faces)<=len(positions):
                    _,idx=np.unique(positions[i],axis=0,return_index=True)
                    if len(idx)!=3:continue
                    match=corner_errors(old.faces,mesh.faces[i:i+len(old.faces)])
                    if match['positionCm']<.002:found.append((i,match))
            assert len(found)==1,(fn.__name__,side,possible.tolist())
            i,match=found[0]
            assert old.slots==mesh.slots[i:i+len(old.faces)] and keep[i:i+len(old.faces)].all()
            keep[i:i+len(old.faces)]=False
    out=io.Surface()
    for i in np.flatnonzero(keep):
        out.faces.append(mesh.faces[i]);out.slots.append(mesh.slots[i])
    retained=len(out.faces)
    ranges={}
    for side,stem in [(-1,'port'),(1,'starboard')]:
        @contextmanager
        def record(name):
            first=len(out.faces)
            yield
            ranges[stem+' '+name]=dict(firstTriangle=first,triangles=len(out.faces)-first)
        vent(out,skin,side,record)
        cover(out,skin,side,record)
    io.HERE,io.ASSET=HERE,'/Game/K01Cowl834'
    row=io.register(KEY,out,original['slotAssets'],list(raw['UV']),original['sha256'],
                    dict(retainedTriangles=retained,features=ranges))
    data=io.source.batch_models(HERE/row['fbx'],{KEY})[KEY]
    rebuilt=io.read_surface(data,100,origin)
    error=corner_errors(np.asarray(mesh.faces)[keep],rebuilt.faces[:retained])
    assert error['positionCm']<.001 and error['uv']<.00001 and np.array_equal(
        np.array(mesh.slots)[keep],rebuilt.slots[:retained])
    assert np.allclose(original['boundsLocalCm'],row['boundsLocalCm'],atol=.002)
    (HERE/'geometry.json').write_text(json.dumps(dict(source=original['sha256'],fbxSHA256=row['sha256'],
        retainedTriangles=retained,oldFeatureTriangles=int((~keep).sum()),retainedAttributeError=error,
        features=ranges),indent=2),encoding='utf-8')
    (HERE/'manifest.json').write_text(json.dumps(dict(base='MAIN838 assembly / MAIN835 hull',parts={KEY:row}),
        indent=2),encoding='utf-8')
    print(row['sha256'],row['triangles'],error)


if __name__=='__main__':
    main()
