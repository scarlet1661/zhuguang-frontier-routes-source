"""Fixed keeper casting in the exposed space beside the K-01 pump latch."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShoulderKeeper991 import model as base

io,key=base.io,base.key
ev=base.out.parent.parent
out=ev/here.name/'model'
warm=ev/'K01ShoulderWrap992/model'

def plate(outline,depth,back,bevel,material):
    base.shell_plate(np.array(outline,dtype=float),lambda p:depth,material,bevel,rear=back)

def socket(u,v,r,depth):
    # A machined washer supporting a hex head with an actual recessed drive.
    base.disc(u,v,[(r,depth-.25),(r,depth+.40),(.91*r,depth+.76)],
              [base.graphite,base.steel],32)
    rings=[]
    angles=np.arange(6)*np.pi/3+np.pi/6
    axis=np.array([np.cos(angles),np.sin(angles)]).T
    for radius,z in [(.76,.5),(.76,1.45),(.68,1.75),(.33,1.75),(.29,1.48),(.29,.81)]:
        rings.append(base.xyz(np.array([u,v])+r*radius*axis,depth+z))
    base.pump.Pump(base.new,None).walls(rings,[base.cast,base.steel,base.cast,base.cast,base.graphite],
                                         cap_end=True,smooth=False)

def new_keeper():
    # The two arms follow the circular gasket but belong to the fixed housing.
    # The narrow waist picks up the existing catch at (48,-16).
    plate([(37,31),(38.5,37.5),(42,42),(48,44),(53,42),(56.5,37),(56,31),
           (53.7,26),(54.2,19),(59,13),(62.5,8),(64,1),(62.5,-6),
           (59.8,-12),(60.2,-19),(65,-25),(73,-27.7),(77,-32),(78,-38),
           (73,-43),(62,-43),(57,-40),(54.5,-34),(53,-29),(48,-25),
           (43.5,-23),(42.2,-19),(43.4,-11),(46.5,-4),(47.6,3),
           (46.8,11),(43,18),(39,25)],-1.1,-6.65,1.0,base.cast)
    # The rib fades into each lug instead of standing on a separate plinth.
    plate([(44,31.5),(48,32.5),(49.8,26),(49.8,20),(52,15),(57.5,9),
           (60,3),(59.5,-2),(56.5,-9),(53.5,-14),(49.5,-14),(51.7,-7),
           (55,0),(54.5,5),(50,11),(46.5,17),(46,24)],1.15,-1.35,.63,base.cast)
    plate([(49,-23),(54,-21),(59.7,-27),(66.2,-29.7),(70,-34),(66.5,-36),
           (62,-32),(56.8,-30.7)],.7,-1.35,.60,base.cast)
    # A through-bolted toe bridges the height step onto the recessed backplate.
    plate([(66,-41.8),(66.8,-34.7),(75,-33.7),(82.8,-35.3),(89,-34.4),
           (92,-37),(91.5,-42),(88,-44),(80.2,-43.7),(74.6,-42.5)],-7.9,-17.35,.75,base.cast)
    for u,v,r,d in [(47,36.3,4.4,-1.1),(69,-36,4.2,-1.1),(86.8,-39.6,2.8,-7.9)]:
        socket(u,v,r,d)
    # Top and bottom cheeks stop on either side of the existing release tab.
    plate([(48.8,-10.5),(51,-7.8),(55.7,-8.7),(62.6,-12.4),(62.6,-14.8),
           (59.6,-15.6),(50.1,-12.4)],3.8,-1.4,.65,base.cast)
    plate([(47,-23.5),(48.2,-21.3),(51.2,-20.8),(60,-23.7),(61.2,-25.7),
           (59,-27.3),(52,-25.5)],3.8,-1.4,.6,base.cast)

def keep_corner_normals(path,oldpath,n,source_indices=None):
    # Blender quantizes imported custom split normals on a round trip. Copy the
    # installed normal indices for pre-existing corners in the exported order.
    from K01Bedding import berth_round_lamp_wall_seat as fb
    tree,ver=fb.decode(path)
    source,_=fb.decode(oldpath)
    mesh,old=(fb.geometry(t) for t in (tree,source))
    def corners(g):
        ids=np.asarray(fb.prop(g,b'PolygonVertexIndex'))
        pos=np.asarray(fb.prop(g,b'Vertices')).reshape(-1,3)
        return pos[np.where(ids<0,-1-ids,ids)].reshape(-1,3,3)
    old_rows=slice(0,n) if source_indices is None else source_indices
    new,orig=corners(mesh)[:n],corners(old)[old_rows]
    order=np.linalg.norm(new[:,:,None]-orig[:,None],axis=3).argmin(2)
    assert np.allclose(new,np.take_along_axis(orig,order[:,:,None],axis=1),rtol=0,atol=2e-7)
    layer,stock=(fb.one(g.elems,b'LayerElementNormal') for g in (mesh,old))
    assert all(fb.prop(l,b'ReferenceInformationType')==b'IndexToDirect' for l in (layer,stock))
    values=np.asarray(fb.prop(layer,b'Normals'))
    ix=np.array(fb.prop(layer,b'NormalsIndex'))
    original_ix=np.asarray(fb.prop(stock,b'NormalsIndex')).reshape(-1,3)[old_rows]
    ix[:3*n]=len(values)//3+np.take_along_axis(original_ix,order,axis=1).ravel()
    fb.replace(layer,b'Normals',np.r_[values,fb.prop(stock,b'Normals')])
    fb.replace(layer,b'NormalsIndex',ix)
    fb.encode_bin.write(str(path),fb.encode(tree),ver)

def main():
    sr=base.pump.read(base.out/'manifest.json')['parts'][key]
    wr=base.pump.read(warm/'manifest.json')['parts'][key]
    def decode(folder,row):
        f=folder/row['fbx']
        assert hashlib.sha256(f.read_bytes()).hexdigest()==row['sha256']
        raw=io.source.batch_models(f,{key})[key]
        return io.read_surface(raw,100,np.array(row['pivotCm'])),raw
    s,raw=decode(base.out,sr)
    w,_=decode(warm,wr)
    original=np.array(s.faces)
    af=base.pump.read(base.out/'fit.json')
    wf=base.pump.read(warm/'fit.json')
    ca,cb=af['capStart'],wf['capStart']
    assert np.allclose(original[ca:],w.faces[cb:],atol=.002,rtol=0)
    s.slots[ca:]=w.slots[cb:]
    old_slots=list(s.slots)
    n=len(s.faces)
    base.new=io.Surface()
    new_keeper()
    addition=np.array(base.new.faces)
    s.faces.extend(base.new.faces)
    s.slots.extend(base.new.slots)
    out.mkdir(parents=True,exist_ok=True)
    io.HERE=out
    io.ASSET=sr['asset'].rsplit('/Meshes/',1)[0]
    pivot=np.array(sr['pivotCm'])
    io.ORIGINS[key]=pivot
    row=io.register(key,s,wr['slotAssets'],list(raw['UV']),wr['sha256'],{})
    keep_corner_normals(out/row['fbx'],base.out/sr['fbx'],n)
    row['sha256']=hashlib.sha256((out/row['fbx']).read_bytes()).hexdigest()
    after,_=decode(out,row)
    actual=np.array(after.faces[:n])
    order=np.linalg.norm(original[:,:,None,:3]-actual[:,None,:,:3],axis=3).argmin(axis=2)
    reordered=np.take_along_axis(actual,order[:,:,None],axis=1)
    diff=np.abs(reordered-original)
    assert diff[:,:,:3].max()<.002 and diff[:,:,3:].max()<.003,diff.max(axis=(0,1))
    assert old_slots==list(after.slots[:n]) and old_slots[:ca]==list(raw['mat'][:ca])
    # Check each boss seats in a real underlying fixed part at the chosen location.
    from mathutils import Vector
    tree=base.pump.tree(original[:ca,:,:3])
    seats=[]
    for u,v,back in [(47,36.3,-6.65),(69,-36,-6.65),(86.8,-39.6,-17.35)]:
        hit=tree.ray_cast(Vector(base.xyz((u,v),20)),Vector(-base.normal),60)[0]
        assert hit is not None
        depth=float((np.array(hit)-base.xyz((u,v),0))@base.normal)
        assert .05<depth-back<1.0,(u,v,depth,back)
        seats.append(round(depth-back,3))
    newtop=(addition[:,:,:3]-base.centre)@base.normal
    assert newtop.max()<4 and newtop.max()<6.3
    row['orientationWitnessesLocalCm']=(addition[[5,len(addition)//2,-2],0,:3]-pivot).tolist()
    fit=dict(**af,addedKeeperTriangles=len(addition),originalTriangles=n,originalGeometryErrorCm=float(diff[:,:,:3].max()),
             mountDepthCm=seats,newMaxDepthCm=float(newtop.max()),originalGuard=sr['sha256'])
    (out/'fit.json').write_text(json.dumps(fit,indent=2))
    (out/'manifest.json').write_text(json.dumps({'parts':{key:row}},indent=2))
    print(row['triangles'],fit)

if __name__=='__main__':
    main()
