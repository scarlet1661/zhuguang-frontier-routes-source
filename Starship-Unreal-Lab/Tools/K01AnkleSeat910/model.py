"""Replace the projecting ankle cheek tails with two short bosses cast into the sole."""
import sys,json
from pathlib import Path
import bpy,bmesh
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForePlate909 import plate as last
from K01ForeFootYoke903 import check
base=last.prior.base
OUT=last.OUT.parent/HERE.name

def cheek(y):
    # A recessed foot on the outboard face prevents the lug printing through the skirt.
    outline=[(-39.0,-10.4),(-39.,-7.9),(-37.2,-6.5),(-35.65,-4.35),(-35.05,-.25),
             (-34.35,2.6),(-32.6,4.25),(-30.7,5.03),(-29.1,5.03),
             (-26.8,4.0),(-25.5,2.2),(-24.0,-.42),(-21.9,-2.8),(-19.2,-4.52),
             (-16.4,-5.88),(-14.7,-6.95),(-13.8,-8.32),(-13.6,-10.4)]
    shell=base.Piece()
    bore=4.35
    base.web(shell,outline,y,2.2,[(base.ANKLE,bore)],1)
    def face(x,z,side,offset=0.):
        depth=np.clip((-z-1.7)/3.6,0.,1.)
        inset=1.04*depth*depth*(3.-2.*depth) if y>200. and side==1 else 0.
        return (x,y+side*(1.1-inset+offset),z)
    g=base.Piece()
    for tri in np.array(shell.tris):
        if np.allclose(np.hypot(tri[:,0]-base.ANKLE,tri[:,2]),bore,rtol=0.,atol=.00001):
            continue
        g.poly([face(x,z,1 if yy>y else -1) for x,yy,z in tri],1)
    def rim(side,r,offset):
        return [face(x,z,side,offset) for x,z in base.circle(base.ANKLE,0.,r,32)]
    rings=[]
    for side in (-1,1):
        hoops=[rim(side,r,h) for r,h in ((bore,0.),(4.11,.05),(3.12,.05),(2.98,-.065))]
        for a,b,mat in zip(hoops,hoops[1:],(1,0,2)):base.old.band(g,a,b,mat)
        rings.append(hoops[-1])
    base.old.band(g,*rings,2)
    return np.asarray(g.tris),np.asarray(g.mat)

def solid(name,tris,slots):
    pts,inds=np.unique(tris.reshape(-1,3).round(5),axis=0,return_inverse=True)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(pts.tolist(),[],inds.reshape(-1,3).tolist())
    for mat in materials:mesh.materials.append(mat)
    for f,slot in zip(mesh.polygons,slots):f.material_index=int(slot)
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000035)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bad=[e for e in bm.edges if not e.is_manifold]
    assert not bad,(name,len(bad),[(tuple(e.verts[0].co),tuple(e.verts[1].co)) for e in bad[:3]])
    bm.to_mesh(mesh);bm.free()
    ob=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(ob)
    return ob

def fuse(body,other):
    mod=body.modifiers.new('Cast together','BOOLEAN');mod.operation='UNION';mod.solver='EXACT';mod.object=other
    bpy.context.view_layer.objects.active=body
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(other,do_unlink=True)

def triangles(body):
    bm=bmesh.new();bm.from_mesh(body.data)
    assert all(e.is_manifold for e in bm.edges)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    verts=np.asarray([[tuple(v.co) for v in f.verts] for f in bm.faces])
    mat=np.asarray([f.material_index for f in bm.faces])
    bm.free();return verts,mat

def exposed(tree):
    # Sight from outside, spanning the old point and the outer skirt.
    # Each sample reports the first surface and isolates old slivers along the side.
    ys=[]
    for x in np.arange(-12.,32.,1.):
        for z in np.arange(-8.0,-3.,.25):
            hit=tree.ray_cast((x,224.,z),(0,-1,0),10.)[0]
            ys.append(hit.y if hit is not None else 0.)
    return np.array(ys)

if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    materials=[bpy.data.materials.new(s) for s in ('BoxPaint','Metal','Frame','Sole')]
    old=np.load(last.OUT/'plate.npz')
    cast=old['casting'];n=len(cast);hw=old['Shoe'][n:];slots=old['Shoe_slots']
    assert len(hw)==1772 and np.all(slots[n+432:n+608]==0)
    tree=base.bay.tree
    old_hits=[len(tree(cast).overlap(tree(hw[a:b]))) for a,b in ((0,176),(432,608),(864,900))]
    assert min(old_hits)>0,old_hits
    body=solid('Sole',cast,slots[:n])
    for y in (164.45,217.8):fuse(body,solid('Ankle lug',*cheek(y)))
    joined,jm=triangles(body)
    shoe=np.concatenate([joined,hw[900:]]);mats=np.r_[jm,slots[n+900:]]
    old_wall=exposed(tree(old['Shoe']));wall=exposed(tree(shoe));base_wall=exposed(tree(cast))
    assert np.max(np.abs(wall-base_wall))<.0001
    assert (old_wall>base_wall+.10).sum()>10
    # The original pin and everything aft of it (including the runner strips)
    # are still represented by exactly the same corners and the same slots.
    author=np.load(last.prior.OUT/'author.npz')
    groups={k:(author[k],author[k+'_slots']) for k in author.files if not k.endswith('_slots')}
    groups['Shoe']=shoe,mats
    check.main(lambda:groups,last.motion,OUT)
    np.savez_compressed(OUT/'plate.npz',Shoe=shoe,Shoe_slots=mats,casting=joined)
    audit=dict(oldCrossingPairs=old_hits,sideRays=len(wall),beforeForeignHits=int((old_wall>base_wall+.10).sum()),
               afterForeignHits=int((wall>base_wall+.10).sum()),skirtMaxDifferenceCm=float(np.max(np.abs(wall-base_wall))),
               primaryTrunnionCentreX=base.ANKLE,unitaryCastingTriangles=len(joined),retainedPinAndHeelTriangles=len(hw)-900)
    (OUT/'joint.json').write_text(json.dumps(audit,indent=2))
    print(audit)
