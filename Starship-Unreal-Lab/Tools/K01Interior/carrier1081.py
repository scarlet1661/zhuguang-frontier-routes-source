"""Slim both insulated door blanks from behind. Preserve released formed returns and key clearances."""
import bpy,sys,math,bmesh,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from hab1072 import load,measure,save
from native1079 import readback,digest
src,meta,rows=load()
assert meta['modelSHA256']=='22bf68e2a3dd7bb932b3187543ccecf4c51f1ce4e2ce47033fd0137ccbfe10bf'
out=Path(sys.argv[-1])
assert out.name==src.parent.name+'81A'
db=readback()
door=meta['door79']
door['readback']=digest
door['backingMoves']={'part_%05d'%i:6.45 for i in (*range(1095,1101),*range(1106,1112))}
door['profile81']={'inner':327.,'outer':336.51,'fingerGapCm':4.46,'purpose':'leave the real shoulder liner intact'}
for side in ('Aft','Forward'):
    name='H24 | '+side+' port | recessed leaf'
    obj=bpy.data.objects[name]
    b=bmesh.new()
    b.from_mesh(obj.data)
    for vert in b.verts:
        # All four press-tool radii and the two machined recesses retain their exact section.
        if vert.co.y<-338:vert.co.y+=6.49
        else:assert vert.co.y>=-332.06
    b.normal_update()
    uv=b.loops.layers.uv.active
    for f in b.faces:
        axis=max(range(3),key=lambda i:abs(f.normal[i]))
        if axis==1:continue
        for l in f.loops:
            x,y,z=l.vert.co
            l[uv].uv=(y/63.,z/63.)if axis==0 else(x/63.,y/63.)
    b.to_mesh(obj.data);b.free()
    measure(obj,rows[name])
    assert abs(rows[name]['boundsMax'][1]-336.51)<.001
    rows[name]['support']='cambered low-profile outer shell; pressed inner panel retained'
    door['leaves'][side]['netCm3']=rows[name]['volumeCm3']
# Restore the two channel trims originally packaged into the starboard jamb, using
# installed LOD0 values, their own winding and the physical metre UV used by ship_frames.
pts,tris=db['part_01117']
assert len(tris)==588+576+200
p=pts[tris[:588]]
assert np.allclose(p.min((0,1)),[89,-349,-2],atol=.001) and np.allclose(p.max((0,1)),[114,-321,274],atol=.001)
prefix='H24 | Receiving pocket | '
for k in ('forward jamb','aft jamb','aft return','lintel return','forward return'):
    rows[prefix+k]['zone']='BoardingFrame81'
rows[prefix+'pressure liner']['zone']='Pressure81'
for slot,key,sel,sub in [(1,'Outer rail',tris[588:1164],'mat_0232'),(2,'Folded lip',tris[1164:],'mat_0233')]:
    tag='NativeFold81'+str(slot)
    name=prefix+key
    idx,inv=np.unique(sel,return_inverse=True)
    pos=pts[idx]
    tri=inv.reshape(-1,3)
    lo,hi=pos[tri][:,:,1].min(1),pos[tri][:,:,1].max(1)
    assert np.all((lo>-323.35)|(hi<-347.65))
    a,b,c=pos[tri].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    norm=float(n[lo>-323.35,1].sum())
    assert abs(norm)>100 and n[hi<-347.65,1].sum()*norm<0
    if norm<0:tri=tri[:,::-1]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(pos.tolist(),[],tri.tolist())
    mesh.materials.append(bpy.data.materials[sub])
    uv=mesh.uv_layers.new(name="UVMap")
    for l in mesh.loops:
        x,y,z=mesh.vertices[l.vertex_index].co
        uv.data[l.index].uv=((x-101.5)/100.,(z-136)/100.)
    ob=bpy.data.objects.new(name,mesh)
    bpy.context.scene.collection.objects.link(ob)
    r=dict(zone=tag,action='add',support='native formed jamb return',nativeSource=['part_01117',slot])
    measure(ob,r,check=False)
    assert r['triangles']==len(sel)
    rows[name]=r
    door['staticPockets'][name]=dict(original='part_01117',lod0Triangles=len(tri),materialSlot=slot)
# Granular moulded caps, with an independently driven light guide behind the inlays.
for key in meta['plungers']:
    for i,name in enumerate(key['moves']):
        ob=bpy.data.objects[name]
        f=rows[name]
        if not i:
            assert 'rocker' in name
            ob.data.materials[0]=bpy.data.materials['graphite']
            uv=ob.data.uv_layers.active
            for loop in ob.data.loops:
                x,y,z=ob.data.vertices[loop.vertex_index].co
                uv.data[loop.index].uv=((x+.41*y)/13.,(z-.09*y)/13.)
        elif name.endswith('page lower'):
            # Lower display bar is intentionally shorter but has the same centreline.
            for pt in ob.data.vertices:pt.co.x+=.085
        measure(ob,f)
meta['controls81']=True
save(src,meta,rows,out,'K01-HAB-carrier81A.blend')
