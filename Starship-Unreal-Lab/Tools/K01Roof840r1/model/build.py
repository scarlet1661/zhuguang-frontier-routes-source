"""Refit only the front ends of the two MAIN840 lid skirts to the curved cabin roof."""
from pathlib import Path
from hashlib import sha256
import json,sys
import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
BASE=TOOLS/'K01Roof840/model'
sys.path.insert(0,str(TOOLS))
from K01Roof840.model import build as former
from K01Service838.model.build import corner_errors
io,S,KEY=former.io,former.S,former.KEY


def fade(x):
    u=np.clip((x-418.)/132.,0,1)
    return u*u*(3.-2.*u)


def crown(q,side):
    return 344.8-.163*(np.abs(q[:,1])-230.)-.013*(q[:,0]-196.)-(13.8 if side<0 else 0.)


def crown_return(q,side):
    out=q.copy()
    w=fade(out[:,0])*np.clip((np.abs(out[:,1])-241.)/47.,0.,1.)
    out[:,1]-=side*w*24.
    out[:,0]-=w*4.1
    return out


def levels(q,z):
    return np.column_stack((q,z))


def anchors(roof,side):
    original=former.lid_profile(side)
    top,lip,feet=original
    d=lambda q: np.array([roof.hit(*p) for p in q],dtype=float)
    h=lambda q:crown(q,side)
    def strips(topxy,lipxy,feetxy,lip_z):
        top=levels(topxy,h(topxy))
        lip=levels(lipxy,lip_z)
        sealxy=lipxy+.052*(topxy-lipxy)
        foot=levels(feetxy,d(feetxy)-1.)
        land=levels(feetxy,d(feetxy)+.55)
        skirt=levels(sealxy,lip_z-2.8)
        gasket=levels(sealxy,lip_z-.65)
        hem=lip.copy();hem[:,2]+=1.05
        def point(t,raise_by):
            p=lip+(top-lip)*t
            p[:,2]+=raise_by
            return p
        return [foot,land,skirt,gasket,lip,hem,point(.055,.55),point(.957,.22),point(.986,.11),top]
    length=np.clip((lip[:,0]-110.)/490.,0.,1.)
    inboard=np.clip((275.-np.abs(lip[:,1]))/170.,0.,1.)
    old_z=np.maximum(h(lip)-18.6-4.5*length-10.6*length**2*inboard,d(lip)+4.0)
    old=strips(top,lip,feet,old_z)
    w=fade(lip[:,0])
    new_top=crown_return(top,side)
    new_lip=lip.copy()
    new_lip[:,0]-=w*(6.+.026*np.maximum(np.abs(lip[:,1])-160.,0.))
    new_lip[:,1]-=side*w*(1.8+.173*np.maximum(np.abs(lip[:,1])-166.,0.))
    zdeck=d(new_lip)
    # The outboard corner used to cantilever about 40 cm beyond its foot.
    # Over the terminal slope the metal now finishes just above the deck. At
    # the high inboard/forward edge the shoe fans out into a longer casting.
    bearing_height=4.05+12.*np.clip((251.-np.abs(new_lip[:,1]))/111.,0.,1.)
    new_z=old_z+w*(np.minimum(old_z,zdeck+bearing_height)-old_z)
    tangent=np.roll(new_lip,-1,axis=0)-np.roll(new_lip,1,axis=0)
    outward=np.column_stack((tangent[:,1],-tangent[:,0]))
    outward/=np.linalg.norm(outward,axis=1)[:,None]
    new_feet=[]
    for weight,oldfoot,edge,normal,grade in zip(w,feet,new_lip,outward,bearing_height):
        if weight<=0:
            new_feet.append(oldfoot)
            continue
        # A broad exterior foot puts daylight onto the supporting face. End it
        # early if extending further would go over the stock roof's turn-down.
        distance=10.+min(26.,grade*1.4)
        for travel in np.linspace(distance,2.,14):
            toe=edge+normal*travel
            zh=roof.hit(*toe)
            if zh is not None and zh>=roof.hit(*edge)-12.:
                break
        new_feet.append(oldfoot+weight*(toe-oldfoot))
    new=strips(new_top,new_lip,np.asarray(new_feet),new_z)
    return np.concatenate(old),np.concatenate(new)


def source_normals(dest,raw,unchanged):
    # Geometry remains in the input triangle order, so the old normal layer
    # can be transferred precisely for every unmodified facet.
    sys.path.insert(0,str(TOOLS.parent.parent/'Starship-Interior/artifacts/gameplay-art/ART-K01-01-exterior-refinement-v1/source-hard-surface-p1'))
    import k6_fbxio as fx
    final=io.source.batch_models(dest,{KEY})[KEY]
    a=io.source.triangles(raw)[unchanged]
    b=io.source.triangles(final)[unchanged]
    va=raw['V'][raw['corners'][a]]
    vb=final['V'][final['corners'][b]]
    order=np.linalg.norm(vb[:,:,None]-va[:,None,:],axis=3).argmin(2)
    assert np.all(np.sort(order,axis=1)==np.arange(3))
    normals=final['N'].copy()
    normals[b]=np.take_along_axis(raw['N'][a],order[:,:,None],axis=1)
    doc=fx.read(dest)
    geom=next(n for n in doc['top'] if n.name=='Objects').one('Geometry')
    layer=geom.one('LayerElementNormal')
    mode=fx.value(layer.one('ReferenceInformationType').props[0])
    if mode==b'Direct':layer.one('Normals').props[0]=fx.array('d',normals.ravel())
    else:
        assert mode==b'IndexToDirect'
        unique,idx=np.unique(normals,axis=0,return_inverse=True)
        layer.one('Normals').props[0]=fx.array('d',unique.ravel())
        layer.one('NormalsIndex').props[0]=fx.array('i',idx.ravel())
    dest.write_bytes(fx.write_bytes(doc))


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src=json.loads((BASE/'manifest.json').read_bytes())['parts'][KEY]
    file=BASE/src['fbx'];assert sha256(file.read_bytes()).hexdigest()==src['sha256']
    raw=io.source.batch_models(file,{KEY})[KEY]
    inmesh=io.read_surface(raw,100,io.ORIGINS[KEY])
    geometry=np.array(inmesh.faces)
    new=geometry.copy()
    roof=S.Roof(io.source.batch_models(S.STOCK,{KEY})[KEY],io.ORIGINS[KEY])
    unchanged=np.ones(len(geometry),dtype=bool)
    for side,stem in [(1,'starboard'),(-1,'port')]:
        old,new_anchors=anchors(roof,side)
        lip=former.lid_profile(side)[1]
        tang=np.roll(lip,-1,axis=0)-lip
        outside=np.column_stack((tang[:,1],-tang[:,0]))
        outside/=np.linalg.norm(outside,axis=1)[:,None]
        for name,s in src['features'].items():
            if not name.startswith(stem) or 'latch' in name:continue
            for face in range(s['firstTriangle'],s['firstTriangle']+s['triangles']):
                p=geometry[face,:,:3]
                if p[:,0].max()<414.:continue
                for c,v in enumerate(p):
                    dist=np.linalg.norm(old-v,axis=1)
                    k=np.argmin(dist)
                    if dist[k]<.002:
                        adjustment=new_anchors[k]-old[k]
                    elif 'cover top' in name:
                        q=crown_return(v[None,:2],side)
                        adjustment=np.r_[q[0]-v[:2],crown(q,side)[0]-crown(v[None,:2],side)[0]]
                    else:
                        raise ValueError(('unpaired seam vertex',name,v.tolist(),dist[k]))
                    if np.linalg.norm(adjustment)>.0001:
                        new[face,c,:3]+=adjustment
                        unchanged[face]=False
                if not unchanged[face]:
                    old_n=np.cross(p[1]-p[0],p[2]-p[0])
                    n=np.cross(new[face,1,:3]-new[face,0,:3],new[face,2,:3]-new[face,0,:3])
                    assert np.linalg.norm(n)>.000001,name
                    n/=np.linalg.norm(n)
                    if old_n@geometry[face,0,3:6]<0:n*=-1.
                    face_in_group=face-s['firstTriangle']
                    if ('deck landing' in name and 2*len(lip)<=face_in_group<4*len(lip)
                            and fade(p[:,0].mean())>.35):
                        j=(face_in_group//2)%len(lip)
                        # The old tapered-under foot is now a splayed exterior
                        # landing. Face the daylight side when its slope reverses.
                        if n@np.r_[outside[j],.05]<0:
                            n*=-1.
                            new[face]=new[face,[0,2,1]]
                    new[face,:,3:6]=n
    out=io.Surface();out.faces=list(new);out.slots=list(inmesh.slots)
    io.HERE,io.ASSET=HERE,'/Game/K01Cowl834'
    row=io.register(KEY,out,src['slotAssets'],list(raw['UV']),src['sha256'],dict(
        retainedTriangles=src['retainedTriangles'],features=src['features']))
    dest=HERE/row['fbx'];source_normals(dest,raw,unchanged)
    row['sha256']=sha256(dest.read_bytes()).hexdigest()
    final=io.source.batch_models(dest,{KEY})[KEY]
    actual=io.read_surface(final,100,io.ORIGINS[KEY])
    check=corner_errors(geometry[unchanged],np.array(actual.faces)[unchanged])
    assert max(check.values())<1.e-7 and actual.slots==inmesh.slots,check
    (HERE/'geometry.json').write_text(json.dumps(dict(source=src['sha256'],fbxSHA256=row['sha256'],
        retainedTriangles=src['retainedTriangles'],unchangedTriangles=int(unchanged.sum()),
        cornerTrianglesChanged=int((~unchanged).sum()),retainedAttributeError=check,
        features=src['features']),indent=2),encoding='utf-8')
    (HERE/'manifest.json').write_text(json.dumps(dict(base='MAIN840',parts={KEY:row}),indent=2),encoding='utf-8')
    print(row['sha256'],row['triangles'],int((~unchanged).sum()))


if __name__=='__main__':main()
