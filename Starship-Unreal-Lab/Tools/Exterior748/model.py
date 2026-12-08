"""Author the three selected pieces in ship centimetres, retaining corner UVs and normals."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assets import LAB, OUT, DOOR, NAMES, FIT

ART=LAB.parent/"Starship-Interior/artifacts/gameplay-art"
K01=ART/"ART-K01-01-exterior-refinement-v1"
sys.path.insert(0,str(K01/"candidate-port-section-p0/source"))
import k1_fbx as source

def norm(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-14)

class Surface:
    # Each corner stores ship position, outward normal, primary UV and secondary UV.
    def __init__(self):
        self.faces=[]
        self.slots=[]

    def add(self,poly,slot=0):
        for i in range(1,len(poly)-1):
            f=np.asarray([poly[0],poly[i],poly[i+1]],float)
            cross=np.cross(f[1,:3]-f[0,:3],f[2,:3]-f[0,:3])
            if np.linalg.norm(cross)<1.e-5: continue
            if np.dot(cross,f[:,3:6].sum(axis=0))<0: f=f[[0,2,1]]
            self.faces.append(f)
            self.slots.append(slot)

    def facet(self,points,outward):
        pts=np.asarray(points,dtype=float)
        n=norm(np.cross(pts[1]-pts[0],pts[2]-pts[0]))
        if np.dot(n,outward)<0: n=-n
        axes=[v for v in range(3) if v!=np.argmax(abs(n))]
        uv=pts[:,axes]/70.
        self.add(np.column_stack([pts,np.tile(n,(len(pts),1)),uv,uv]))

def read_surface(mesh,scale,pivot):
    result=Surface()
    idx=source.triangles(mesh)
    v=mesh["V"]*np.array([scale,-scale,scale])+pivot
    uv=list(mesh["UV"].values())
    assert len(uv)==2 and mesh["N"] is not None
    corners=np.column_stack([v[mesh["corners"]],mesh["N"]*np.array([1,-1,1]),*uv])
    mats=np.repeat(mesh["mat"],mesh["sizes"]-2)
    for ix,slot in zip(idx,mats,strict=True): result.add(corners[ix],slot)
    return result

def rectangle(x0,x1,z0,z1,dx,dz):
    return np.array([(x0+dx,z0),(x1-dx,z0),(x1,z0+dz),(x1,z1-dz),
                     (x1-dx,z1),(x0+dx,z1),(x0,z1-dz),(x0,z0+dz)],float)

def split(poly,start,end):
    # Clip the entire vertex payload. This keeps UVs and shading continuous on original seams.
    e=end-start
    axes=poly[:,[0,2]]-start
    side=e[0]*axes[:,1]-e[1]*axes[:,0]
    side[np.abs(side)<.0000001]=0.
    if min(side)>=0: return poly, None
    if max(side)<=0: return None, poly
    inside,outside=[],[]
    for k in range(len(poly)):
        i=k-1
        if side[i]*side[k]<0:
            p=poly[i]+side[i]/(side[i]-side[k])*(poly[k]-poly[i])
            inside.append(p);outside.append(p)
        if side[k]>=0:inside.append(poly[k])
        if side[k]<=0:outside.append(poly[k])
    return np.asarray(inside),np.asarray(outside)

def clip(poly,outline,keep_outside=False):
    strips=[]
    for a,b in zip(outline,np.roll(outline,-1,axis=0)):
        if poly is None or len(poly)<3: return None,strips
        poly,outer=split(poly,a,b)
        if keep_outside and outer is not None and len(outer)>=3: strips.append(outer)
    return poly,strips

def pressed(stock,rings,sign,select):
    # Nested planar stations describe a formed sheet. Every triangle retains the existing
    # curved skin beneath its relief, including the original UV atlas registration.
    result=Surface()
    outer=rings[0][0]
    tiles=[]
    def tile(q,d):
        if np.linalg.det(np.column_stack([q,np.ones(3)]))<0:q,d=q[::-1],d[::-1]
        tiles.append((q,np.linalg.solve(np.column_stack([q,np.ones(3)]),d)*sign))
    for (a,da),(b,db) in zip(rings,rings[1:]):
        for j in range(len(a)):
            k=(j+1)%len(a)
            tile(np.array([a[j],a[k],b[k]]),np.array([da,da,db]))
            tile(np.array([a[j],b[k],b[j]]),np.array([da,db,db]))
    end,d=rings[-1]
    for j in range(1,len(end)-1):tile(end[[0,j,j+1]],np.array([d,d,d]))
    count=0
    for f,s in zip(stock.faces,stock.slots):
        if not select(f) or np.any(f[:,[0,2]].max(0)<outer.min(0)) or np.any(f[:,[0,2]].min(0)>outer.max(0)):
            result.add(f,s);continue
        core,rim=clip(f,outer,True)
        if core is None or len(core)<3:
            result.add(f,s);continue
        count+=1
        for p in rim:result.add(p,s)
        for shape,(dx,dz,off) in tiles:
            if np.any(core[:,[0,2]].max(0)<shape.min(0)) or np.any(core[:,[0,2]].min(0)>shape.max(0)):continue
            section,_=clip(core,shape)
            if section is None or len(section)<3:continue
            p=section.copy()
            weight=p[:,10] if p.shape[1]>10 else 1.
            p[:,1]+=(dx*p[:,0]+dz*p[:,2]+off)*weight
            p[:,3]-=dx*p[:,4]*weight
            p[:,5]-=dz*p[:,4]*weight
            p[:,3:6]=norm(p[:,3:6])
            result.add(p,s)
    assert count>0
    return result,count

def floor_z(x):
    # The retained roof rises nearly 11 cm under the cassette. Keep its dark tray above it.
    return 370.15+.0806*(x+937)

def tray():
    s=Surface()
    def ring(x0,x1,y0,y1,ch,height):
        return [[x,y,height(x)] for x,y in rectangle(x0,x1,y0,y1,ch,ch)]
    mid=np.array([-937.5,0.])
    bottom=ring(-1005,-870,-100,100,3,lambda x:361.22+.075*(x+1005))
    outside=ring(-1005,-870,-100,100,3,lambda x:376.7)
    top=ring(-1004,-871,-99,99,2.8,lambda x:378.7)
    lip=ring(-999,-876,-92,92,2.1,lambda x:378.7)
    inner=ring(-997.8,-877.2,-90.8,90.8,1.8,lambda x:377.4)
    well=ring(-997.8,-877.2,-90.8,90.8,1.8,floor_z)
    for k in range(8):
        j=(k+1)%8
        direction=np.r_[norm((np.array(bottom[k][:2])+bottom[j][:2])/2-mid),0]
        for a,b,n in ((bottom,outside,direction),(outside,top,direction+[0,0,1]),(top,lip,[0,0,1]),
                      (lip,inner,-direction+[0,0,1]),(inner,well,-direction)):
            s.facet([a[k],a[j],b[j],b[k]],n)
    s.facet(well,[0,0,1]);s.facet(bottom,[0,0,-1])
    return s

def vane(x):
    # A folded lip faces the aft camera. Ends are captured underneath both side rails.
    toe=x+9.0
    z=floor_z(toe)+.42
    cross=np.array([(x-4.0,377.8),(x-4.0,379.25),(x-3.1,380.15),
                    (x-.8,380.15),(x+.1,379.88),(toe,z+1.0),(toe-.9,z),
                    (x-.65,378.85),(x-2.65,378.85),(x-2.65,377.8)])
    s=Surface()
    ends=[np.column_stack([cross[:,0],np.full(len(cross),y),cross[:,1]]) for y in (-94.8,94.8)]
    for i in range(len(cross)):
        j=(i+1)%len(cross)
        a,b=cross[i],cross[j]
        normal=[a[1]-b[1],0,b[0]-a[0]]
        s.facet([ends[0][i],ends[0][j],ends[1][j],ends[1][i]],normal)
    # Tessellate the concave sheet-end profile from its folded strip cross-section.
    from mathutils.geometry import tessellate_polygon
    from mathutils import Vector
    for end,side in zip(ends,(-1,1)):
        for tri in tessellate_polygon([[Vector(tuple(v)) for v in end]]):
            s.facet(end[list(tri)],[0,side,0])
    return s

def translate(stock,dy):
    moved=Surface()
    for f,slot in zip(stock.faces,stock.slots):
        p=f.copy();p[:,1]+=dy;moved.add(p,slot)
    return moved

def intersections(surface,x,z):
    p=np.asarray(surface.faces)[:,:,:3];a=p[:,0];b=p[:,1]-a;c=p[:,2]-a
    det=b[:,0]*c[:,2]-b[:,2]*c[:,0];v=abs(det)>1.e-7
    x0=x-a[:,0];z0=z-a[:,2]
    u=np.divide(x0*c[:,2]-z0*c[:,0],det,out=np.zeros(len(det)),where=v)
    w=np.divide(b[:,0]*z0-b[:,2]*x0,det,out=np.zeros(len(det)),where=v)
    valid=v&(u>=-1.e-6)&(w>=-1.e-6)&(u+w<=1.000001)
    return np.unique(np.round((a[:,1]+b[:,1]*u+c[:,1]*w)[valid],4))

def door_press(stock,rings):
    # The source door was assembled from six touching solid tiles. Each inner
    # end cap runs from the outside to the lining. Also form those end caps,
    # tapering the movement through the metal to zero on the inward face.
    weighted=Surface()
    for f,slot in zip(stock.faces,stock.slots):
        weights=[]
        for x,y,z in f[:,:3]:
            xr=np.clip(x+.016,-528.,-252.)
            zr=np.clip(z,-22.,197.)
            h=intersections(stock,xr,zr)
            assert len(h)>=2,(x,z,h)
            weights.append(float(y<(h[0]+h[-1])*.5))
        weighted.add(np.column_stack([f,weights]),slot)
    result,n=pressed(weighted,rings,-1,lambda f:np.max(f[:,10])>0)
    # Exact joins between tiles must stop at the newly pressed outer surface.
    for x in (-475.,-425.,-375.,-325.):
        for z in (26.,85.,141.):
            skin=intersections(result,x+.1,z)[0]
            for f in result.faces:
                if not np.all(np.abs(f[:,0]-x)<.002):continue
                for a,b in zip(f,np.roll(f,-1,axis=0)):
                    if (a[2]-z)*(b[2]-z)>0 or abs(a[2]-b[2])<.001:continue
                    y=a[1]+(b[1]-a[1])*(z-a[2])/(b[2]-a[2])
                    assert y>=skin-.025,(x,z,skin,y)
    return result,n

def export_surface(key,mesh,pivot,slots,uv_names,dest):
    import bpy
    corners=np.asarray(mesh.faces)
    xyz=(corners[:,:,:3]-pivot)*[.01,-.01,.01]
    # Reflection changes winding. Consolidate shared positions without merging the UV
    # and normal corners at seams. The FBX retains the installed component origin.
    pos,inverse=np.unique(xyz.reshape(-1,3).round(8),axis=0,return_inverse=True)
    polygons=inverse.reshape(-1,3)[:,[0,2,1]]
    data=bpy.data.meshes.new(key)
    data.from_pydata(pos.tolist(),[],polygons.tolist())
    data.update()
    for slot in slots:data.materials.append(bpy.data.materials.get(slot) or bpy.data.materials.new(slot))
    data.polygons.foreach_set("material_index",np.asarray(mesh.slots,dtype=np.int32))
    data.polygons.foreach_set("use_smooth",np.ones(len(polygons),dtype=bool))
    for i,name in enumerate(uv_names):
        uv=data.uv_layers.new(name=name,do_init=False)
        v=corners[:,[0,2,1],6+i*2:8+i*2].reshape(-1,2)
        uv.data.foreach_set("uv",v.astype(np.float32).ravel())
    data.uv_layers.active_index=0
    normals=norm(corners[:,[0,2,1],3:6]*[1,-1,1]).reshape(-1,3)
    data.normals_split_custom_set(normals.tolist())
    ob=bpy.data.objects.new(key,data)
    bpy.context.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True);bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=str(dest),use_selection=True,object_types={"MESH"},
        axis_forward="-Y",axis_up="Z",global_scale=1,apply_unit_scale=True,apply_scale_options="FBX_SCALE_UNITS",
        use_mesh_modifiers=False,mesh_smooth_type="OFF",use_tspace=True,use_triangles=True,
        add_leaf_bones=False,bake_anim=False,path_mode="STRIP")
    bpy.data.objects.remove(ob,do_unlink=True)
    lo=corners[:,:,:3].min(axis=(0,1))-pivot
    hi=corners[:,:,:3].max(axis=(0,1))-pivot
    return dict(triangles=len(mesh.faces),slots=slots,boundsLocalCm=np.round([lo,hi],4).tolist(),
                sha256=hashlib.sha256(dest.read_bytes()).hexdigest())

def main():
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    dst=OUT/"fbx";dst.mkdir(exist_ok=True,parents=True)
    rows={p["id"]:p for p in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
    source_tags={f"part_{i:05d}" for i in (2467,2468,2469,2470,2471,2472,2492,2494)}
    sources=source.batch_models(LAB/"SourceData/FBX/batch_013.fbx",source_tags)
    if FIT:sources.update(source.batch_models(LAB/"SourceData/FBX/batch_010.fbx",{"part_01901"}))
    sources.update(source.batch_models(K01/"candidate-starboard-surface-p0/fbx/part_02488.fbx"))
    sources.update(source.batch_models(ART/"ART-SHIP-C03-playable-v1/candidate-p7-exterior-material/fbx"/(DOOR+".fbx")))
    stock={};new={};pivots={}
    for k,m in sources.items():
        pivots[k]=np.array(rows[k]["origin"] if k!=DOOR else [0,0,0])
        stock[k]=read_surface(m,1 if k==DOOR else 100,pivots[k])
    new["part_02467"]=tray()
    for i in range(2468,2473):
        k=f"part_{i:05d}";new[k]=vane(pivots[k][0])
    # Starboard shoulder. A long tapered heel runs out aft; the upper and forward
    # lips remain close to the cover. Only front-facing shoulder skin enters the press.
    b=[(rectangle(-833,-418,12,179,15,10),0),(rectangle(-785,-425,25,169,9,7),1.45),
       (rectangle(-768,-433,37.2,162.8,5,4),-8.9),(rectangle(-762,-438,41.4,159.2,3,2.4),-11.9)]
    body,nskin=pressed(stock["part_02488"],b,1,lambda f:f[:,4].mean()>.48)
    new.update(part_02488=body,part_02492=translate(stock["part_02492"],-8.5),
               part_02494=translate(stock["part_02494"],-8.5))
    # Port front door is an 8 cm skin; the 4.4 cm draw leaves a continuous inner leaf.
    # Bottom return is ~twice the height of the top one. Keep both hinge and threshold clear.
    c=[(rectangle(-512,-268,-8,184,16,14),0),(rectangle(-509,-271,-4,181,15,13),-.35),
       (rectangle(-497,-282,14,168,14,12),-3.95),(rectangle(-493,-286,20,164,12,10),-4.4)]
    if FIT:
        new[DOOR],ndoor=door_press(stock[DOOR],c)
        # This small rectangular fitting is on the cover, separate from the painted gold edge.
        new["part_01901"]=translate(stock["part_01901"],-8.5)
    else:
        new[DOOR],ndoor=pressed(stock[DOOR],c,-1,lambda f:f[:,4].mean()<-.72)
    thick=[]
    for x in (-488,-437,-386,-335,-290):
        for z in (23,73,130,159):
            a=intersections(stock[DOOR],x,z);d=intersections(new[DOOR],x,z)
            assert len(a)>=2 and len(d)>=2,(x,z,a,d)
            assert abs(a[-1]-d[-1])<.001 and 3.25<d[-1]-d[0]<4.2 and 4.05<d[0]-a[0]<4.41,(x,z,a,d)
            thick.append(float(d[-1]-d[0]))
    gaps=[]
    for x in (-739,-601,-461):
        for z in (60,97,135):
            backing=intersections(body,x,z)[-1]
            cover=intersections(new["part_02492"],x,z)
            assert len(cover)>=2 and cover[-1]>backing and cover[0]-backing>-.25,(x,z,cover,backing)
            gaps.append(round(float(cover[0]-backing),3))
    report=dict(parts={},shoulderFacesTouched=nskin,doorFacesTouched=ndoor,
                doorRemainingThicknessAlongYCm=[min(thick),max(thick)],coverBackClearanceAlongYCm=gaps,
                fins=5,coverAndGoldOffsetCm=-8.5)
    grey={}
    for key in NAMES:
        m=sources[key];p=pivots[key]
        report["parts"][key]=export_surface(key,new[key],p,m["slots"],list(m["UV"]),dst/(key+".fbx"))
        for s,v in (("old",stock[key]),("new",new[key])):
            grey[s+"_"+key]=np.asarray(v.faces,dtype=np.float32)[:,:,:6]
    np.savez_compressed(OUT/"surfaces.npz",**grey)
    (OUT/"geometry.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print("Exterior748",[(k,v["triangles"]) for k,v in report["parts"].items()],flush=True)

if __name__=="__main__":main()
