"""K-01 boarding stair and exterior windshield sill, based on the mounted MAIN849 ship."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parents[1]
LAB=TOOLS.parent
sys.path.insert(0,str(TOOLS))
from K01Boarding843.model import build as door

io,window=door.io,door.frame
mat=lambda n:f"/Game/Wayfarer/Materials/Instances/MI_mat_{n:04d}"
TREAD=[294,301,308,315,322,375,382,389,396,403]
PINS=[335,342,355,362,416,423,436,443]


def facet(part,p,normal,slot):
    part.facet(p,slot,normal)


def section(part,points,y0,y1,slots,end):
    # CCW in (x,z), swept across the tread; each folded surface owns its finish.
    outline=np.array(points)
    a,b=[np.column_stack([outline[:,0],np.full(len(points),y),outline[:,1]]) for y in (y0,y1)]
    for j,s in enumerate(slots):
        k=(j+1)%len(points)
        dx,dz=outline[k]-outline[j]
        facet(part,[a[j],b[j],b[k],a[k]],[dz,0,-dx],s)
    for tri in tessellate_polygon([[Vector(tuple(q)) for q in points]]):
        facet(part,a[list(tri)],[0,-1,0],end)
        facet(part,b[list(tri)],[0,1,0],end)


def tread(part,h):
    x,y,z=h
    # Rolled-down ochre nosing and a dark, ribbed centre on a folded steel pan.
    # The existing separate edge insert sits on the top of this return.
    points=[(-x,-z+.55),(-x+.7,-z),(x-1.4,-z),(x-.45,-z+.38),(x,-z+1.05),
            (x,z-.72),(x-.6,z),(4.7,z),(4.1,z-.36),(2.5,z-.36),
            (2.1,z-.06),(1.45,z-.06),(1.05,z-.36),(-3.9,z-.36),(-4.3,z-.06),
            (-4.95,z-.06),(-5.35,z-.36),(-x+2.4,z-.36),(-x+1.7,z),(-x+.5,z),(-x,z-.55)]
    section(part,points,-y,y,[0,0,0,0,2,2,2,0,1,1,1,1,1,1,1,1,1,0,0,0,0],0)


def platform(part,h):
    # A continuous turned edge around the landing, with a recessed walking field.
    x,y,z=h
    rings=[(x-1.1,y-1.1,-z),(x,y,-z+.85),(x,y,z-.65),(x-.7,y-.7,z),
           (x-3.4,y-3.4,z),(x-4.15,y-4.15,z-.46),(x-5.1,y-5.1,z-.46)]
    layers=[np.array([[-u,-v,hgt],[u,-v,hgt],[u,v,hgt],[-u,v,hgt]]) for u,v,hgt in rings]
    for a,b,s in zip(layers,layers[1:],[0,0,1,1,0,0]):
        for j in range(4):
            k=(j+1)%4
            pts=np.array([a[j],a[k],b[k],b[j]])
            facet(part,pts,np.cross(pts[1]-pts[0],pts[2]-pts[0]),s)
    facet(part,layers[-1],[0,0,1],0)
    facet(part,layers[0],[0,0,-1],0)


def rail_pin(part,h):
    # Stepped pin with two shallow counterbores, about its original Y pivot.
    x,y,z=h
    sections=[(-y, .48),(-y,.68),(-y+.42,.77),(-y+.6,.94),(-y+.88,1.),
              (y-.88,1.),(y-.6,.94),(y-.42,.77),(y,.68),(y,.48)]
    theta=np.arange(24)*2*np.pi/24
    rings=[np.column_stack((x*r*np.cos(theta),np.full(len(theta),w),z*r*np.sin(theta))) for w,r in sections]
    for a,b,s in zip(rings,rings[1:],[1,1,0,0,0,0,0,1,1]):
        for i in range(24):
            j=(i+1)%24
            pts=np.array([a[i],a[j],b[j],b[i]])
            facet(part,pts,-np.cross(pts[1]-pts[0],pts[2]-pts[0]),s)
    for ring,sign in [(rings[0],-1),(rings[-1],1)]:
        center=[0,sign*(y-.55),0]
        for i in range(24):
            facet(part,[ring[i],ring[(i+1)%24],center],[0,sign,0],0)


class WideSill(window.Windshield):
    def formed_sweep(self,rings,slots,side):
        # Keep the glass-side lip fixed. Carry the satin pressing farther down
        # the opaque cheek. Both ends return under the existing upright frames.
        for ring in rings:
            x=ring[0][0]
            width=np.interp(x,[758,768,783,800,865,890,902,908],[0,3,9,13,13,11,4,0])
            top=ring[11][2]
            depth=top-ring[0][2]
            for j,(x,y,z) in enumerate(ring):
                u=np.clip(((top-z)/depth-.14)/.86,0.,1.)
                if u==0 or width==0: continue
                lowered=z-width*u
                shift=self.y(x,lowered,side)-self.y(x,z,side)
                ring[j]=(x,y+side*(shift+1.65*np.sin(np.pi*u)*width/13),lowered)
        super().formed_sweep(rings,slots,side)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    io.HERE=HERE
    rows={r['id']:r for r in json.loads((LAB/'SourceData/import-manifest.json').read_bytes())['parts']}
    actors={r['actor']:r for r in json.loads((LAB/'SourceData/runtime-bindings.json').read_bytes())['actors']}
    parts={}
    groups={}
    ids={f'part_{n:05}' for n in [281,*TREAD,*PINS]}
    batch=LAB/'SourceData/FBX/batch_002.fbx'
    sha=hashlib.sha256(batch.read_bytes()).hexdigest()
    raw=io.source.batch_models(batch,ids)
    assert set(raw)==ids
    io.ASSET="/Game/Wayfarer"
    for key in sorted(ids):
        src=raw[key]
        original=src['V']*[100.,-100.,100.]
        half=original.max(0)
        assert np.allclose(half,-original.min(0),atol=.002) and len(np.unique(original.round(3),axis=0))==8
        assert np.allclose(np.abs(original),half,atol=.002)
        n=int(key[5:])
        part=window.base.Forward.__new__(window.base.Forward)
        part.mesh=io.Surface()
        if n in TREAD:
            tread(part,half)
            nums=[31,34,33]
        elif n in PINS:
            rail_pin(part,half)
            nums=[34,32]
        else:
            platform(part,half)
            nums=[31,32]
        q=np.asarray(part.mesh.faces)[:,:,:3]
        assert np.all(np.abs(q)<=half+.002)
        origin=io.ORIGINS[key]
        for f in part.mesh.faces: f[:,:3]+=origin
        asset="batch_002_"+key
        io.ORIGINS[asset]=origin
        materials={f'mat_{i:04}':mat(i) for i in nums}
        assert src['slots']==list(materials)[:1] and not actors[key]['collisionEnabled']
        parts[asset]=io.register(asset,part.mesh,materials,list(src['UV']),sha,{})
        groups[key]=dict(parent=actors[key]['node'],halfSizeCm=half.tolist(),sourceBoxContainsMesh=True)
    key=door.FORWARD
    io.ORIGINS[key]=np.zeros(3)
    shell,spec,uv,_=door.load_mesh(TOOLS/'K01Boarding849/model',key,np.zeros(3))
    prev=TOOLS/'K01Windshield831/model'
    meta=json.loads((prev/'manifest.json').read_bytes())
    for name,side in [('starboard_window_reveal',1),('port_window_reveal',-1)]:
        idx=meta['features'][name]['firstTriangle']
        stock=window.Windshield()
        stock.glass_reveal(side)
        after=WideSill()
        after.glass_reveal(side)
        count=len(stock.mesh.faces)
        assert count==meta['features'][name]['triangles']==len(after.mesh.faces)
        # FBX export can change corner order. Check all old positions in
        # this exact region before substituting it in the cumulative mesh.
        old=np.asarray(shell.faces[idx:idx+count])[:,:,:3]
        assert np.allclose(np.sort(old,axis=1),np.sort(np.asarray(stock.mesh.faces)[:,:,:3],axis=1),atol=.006)
        assert shell.slots[idx:idx+count]==after.mesh.slots
        shell.faces[idx:idx+count]=after.mesh.faces
    io.ASSET="/Game/K01Windshield831"
    parts[key]=io.register(key,shell,spec['slotAssets'],uv,spec['sha256'],{})
    for row in parts.values(): row['sourcePivotCm']=row['pivotCm']
    import sightlines
    sightlines.HERE=HERE
    sightlines.main()
    (HERE/'manifest.json').write_text(json.dumps(dict(parts=parts,movingEnvelope=groups),indent=2),encoding='utf8')


if __name__=='__main__':main()
