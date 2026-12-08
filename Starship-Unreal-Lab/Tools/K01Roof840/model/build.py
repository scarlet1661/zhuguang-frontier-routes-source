"""Form the two pressed roof covers on the accepted MAIN839 bulkhead and grilles."""
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
BASE = TOOLS/'K01Roof839/model'
sys.path.insert(0, str(TOOLS))
from K01Roof839.model.build import io, S, UP, PAINT, SEAL, WELL, walls
from K01Service838.model.build import corner_errors
from K01Roof839.fixtures import tree, triangles
from mathutils import Vector

KEY = 'part_02484'
# Matching vertices of the crown break, the sharp lip at the bottom of the
# bevel, and the deck landing; x/y in ship cm. Long edges join as one fold.
PROFILE = np.array([
    [(117,101),(91,76),(83,65)], [(552,92),(583,66),(549,65)],
    [(565,99),(623,85),(565,84)], [(571,127),(631,113),(577,109)],
    [(581,246),(628,210),(587,155)], [(583,276),(617,257),(581,213)],
    [(582,284),(603,284),(569,237)], [(575,291),(587,304),(551,256)],
    [(170,317),(170,335),(166,339)], [(155,317),(153,334),(151,338)],
    [(147,311),(138,329),(133,334)], [(139,297),(130,316),(120,322)],
    [(113,137),(86,139),(75,138)], [(111,113),(85,98),(76,91)]
],float)


def lid_profile(side):
    p=PROFILE.copy()
    if side<0:
        # The inner edge of the far lid detours around the original aerial
        # without putting a large rectangular step in the visible crown.
        mast=np.array([
            [(174,101),(157,76),(150,64)], [(192,151),(184,139),(178,133)],
            [(254,151),(260,139),(266,133)], [(280,100),(291,73),(299,62)]
        ],float)
        p=np.concatenate((p[:1],mast,p[1:]))
        p[:,:,1]*=-1
        p=p[::-1]
    steps=np.maximum(1,np.ceil(np.linalg.norm(np.roll(p[:,1],-1,axis=0)-p[:,1],axis=1)/19).astype(int))
    return np.array([S.subdivide(p[:,i],steps) for i in range(3)])


def make_lid(mesh,roof,side,record):
    top_xy,lip_xy,foot_xy=lid_profile(side)
    def height(q):
        x,y=q
        return 344.8-.163*(abs(y)-230.)-.013*(x-196.)-(13.8 if side<0 else 0.)
    def deck(q):
        h=roof.hit(*q)
        assert h is not None,('outside deck',q)
        return h
    def level(xy,heights):
        return np.column_stack((xy,heights))
    def over(xy,fn):
        return np.array([fn(q) for q in xy])
    top=level(top_xy,over(top_xy,height))
    # The forward end folds down to the cockpit. The outboard return rests
    # on the deck even where the existing roof has different camber.
    length=np.clip((lip_xy[:,0]-110.)/490.,0.,1.)
    inboard=np.clip((275.-np.abs(lip_xy[:,1]))/170.,0.,1.)
    nominal=over(lip_xy,height)-18.6-4.5*length-10.6*length**2*inboard
    lip_z=np.maximum(nominal,over(lip_xy,deck)+4.0)
    seal_xy=lip_xy+.052*(top_xy-lip_xy)
    lip=level(lip_xy,lip_z)
    foot=level(foot_xy,over(foot_xy,deck)-1.)
    def spring(profile,other,t):
        return profile+(other-profile)*t
    with record('08 deck landing and narrow gasket'):
        # A formed, sloping saddle carries high sections of the inboard lip
        # back into the deck. The gasket itself has only 2.2 cm of setback.
        land=level(foot_xy,over(foot_xy,deck)+.55)
        collar=level(seal_xy,lip_z-2.8)
        collar_top=level(seal_xy,lip_z-.65)
        for a,b,mat in ((foot,land,PAINT),(land,collar,PAINT),
                        (collar,collar_top,SEAL),(collar_top,lip,SEAL)):
            walls(mesh,a,b,mat)
    with record('08 continuous folded apron'):
        # A narrow rolled hem turns directly into one uninterrupted oblique
        # wall. Restore the top shoulder with a small manufacturing radius.
        hem=lip.copy(); hem[:,2]+=1.05
        heel=spring(lip,top,.055);heel[:,2]+=.55
        ridge=spring(lip,top,.957);ridge[:,2]+=.22
        crest=spring(lip,top,.986);crest[:,2]+=.11
        for a,b in zip([lip,hem,heel,ridge,crest],[hem,heel,ridge,crest,top]):
            walls(mesh,a,b,PAINT)
    centres=[(200.,side*232.),(518.,side*216.)]
    openings=[S.clipped(x-23.,x+23.,y-20.,y+20.,3.0) for x,y in centres]
    def surface(q,z):
        return np.r_[q,height(q)+z]
    with record('08 cover top'):
        S.cap(mesh,top_xy,openings,surface,0.,UP,PAINT,42.)
    for index,(hole,(x,y)) in enumerate(zip(openings,centres),1):
        with record('08 recessed latch '+str(index)):
            for a,b,h0,h1,mat in ((0,1.8,0.,-.55,PAINT),(1.8,3.1,-.55,-1.7,SEAL),
                                  (3.1,4.1,-1.7,-7.5,WELL)):
                S.loft(mesh,S.inset(hole,a),S.inset(hole,b),h0,h1,surface,UP,mat,True)
            S.cap(mesh,S.inset(hole,4.1),[],surface,-7.5,UP,WELL)
            for dx in (-13.2,13.2):
                leg=S.clipped(x+dx-2.15,x+dx+2.15,y-5,y+5,1.)
                S.loft(mesh,leg,leg,-7.6,-1.4,surface,np.zeros(3),SEAL)
            pull=S.clipped(x-16.5,x+16.5,y-6.1,y+6.1,2.)
            crown=S.inset(pull,1.25)
            S.loft(mesh,pull,pull,-3.2,-1.6,surface,np.zeros(3),WELL)
            S.loft(mesh,pull,crown,-1.6,-.45,surface,UP,PAINT)
            S.cap(mesh,crown,[],surface,-.45,UP,PAINT)


def preserve_normals(target,raw,keep):
    """Put retained authored loop normals back after Blender's internal quantization."""
    sys.path.insert(0,str(TOOLS.parent.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/source-hard-surface-p1'))
    import k6_fbxio as fx
    emitted=io.source.batch_models(target,{KEY})[KEY]
    a=io.source.triangles(raw)[keep]
    b=io.source.triangles(emitted)[:len(a)]
    va=raw['V'][raw['corners'][a]]
    vb=emitted['V'][emitted['corners'][b]]
    nearest=np.linalg.norm(vb[:,:,None]-va[:,None,:],axis=3).argmin(2)
    assert np.all(np.sort(nearest,axis=1)==np.arange(3))
    restored=emitted['N'].copy()
    restored[b]=np.take_along_axis(raw['N'][a],nearest[:,:,None],axis=1)
    doc=fx.read(target)
    geo=next(n for n in doc['top'] if n.name=='Objects').one('Geometry')
    layer=geo.one('LayerElementNormal')
    reference=fx.value(layer.one('ReferenceInformationType').props[0])
    if reference==b'Direct':
        layer.one('Normals').props[0]=fx.array('d',restored.ravel())
    else:
        assert reference==b'IndexToDirect'
        unique,idx=np.unique(restored,axis=0,return_inverse=True)
        layer.one('Normals').props[0]=fx.array('d',unique.ravel())
        layer.one('NormalsIndex').props[0]=fx.array('i',idx.ravel())
    target.write_bytes(fx.write_bytes(doc))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    original=json.loads((BASE/'manifest.json').read_bytes())['parts'][KEY]
    assert sha256((BASE/original['fbx']).read_bytes()).hexdigest()==original['sha256']
    raw=io.source.batch_models(BASE/original['fbx'],{KEY})[KEY]
    old=io.read_surface(raw,100,io.ORIGINS[KEY])
    roof=S.Roof(io.source.batch_models(S.STOCK,{KEY})[KEY],io.ORIGINS[KEY])
    keep=np.ones(len(old.faces),dtype=bool)
    for name,span in original['features'].items():
        if ' 08 ' in name:
            i=span['firstTriangle']
            keep[i:i+span['triangles']]=False
    mesh=io.Surface()
    for i in np.flatnonzero(keep):
        mesh.faces.append(old.faces[i]);mesh.slots.append(old.slots[i])
    retained=len(mesh.faces)
    ranges={}
    for side,stem in ((1,'starboard'),(-1,'port')):
        @contextmanager
        def record(name):
            first=len(mesh.faces)
            yield
            ranges[stem+' '+name]=dict(firstTriangle=first,triangles=len(mesh.faces)-first)
        make_lid(mesh,roof,side,record)
    io.HERE,io.ASSET=HERE,'/Game/K01Cowl834'
    row=io.register(KEY,mesh,original['slotAssets'],list(raw['UV']),original['sha256'],
                    dict(retainedTriangles=retained,features=ranges))
    fbx_path=HERE/row['fbx']
    preserve_normals(fbx_path,raw,keep)
    row['sha256']=sha256(fbx_path.read_bytes()).hexdigest()
    final=io.source.batch_models(fbx_path,{KEY})[KEY]
    actual=io.read_surface(final,100,io.ORIGINS[KEY])
    errors=corner_errors(np.array(old.faces)[keep],actual.faces[:retained])
    assert max(errors.values())<1.e-7 and list(np.array(old.slots)[keep])==actual.slots[:retained],errors
    assert np.allclose(row['boundsLocalCm'],original['boundsLocalCm'],atol=.002)
    facts=dict(fbxSHA256=row['sha256'],source=original['sha256'],retainedTriangles=retained,
               removedLidTriangles=int((~keep).sum()),retainedAttributeError=errors,features=ranges)
    (HERE/'geometry.json').write_text(json.dumps(facts,indent=2),encoding='utf-8')
    (HERE/'manifest.json').write_text(json.dumps(dict(base='MAIN839',parts={KEY:row}),indent=2),encoding='utf-8')
    print(row['sha256'],row['triangles'],errors)


if __name__=='__main__':
    main()
