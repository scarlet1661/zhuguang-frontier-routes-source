"""Mould front lenses to the measured luminaire apertures. Preserve the opal light sources."""
import bpy,bmesh,json,math,sys,hashlib
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from fixture1064_probe import bvh,world

source=Path(bpy.data.filepath)
target=Path(sys.argv[-1])
assert target.is_absolute() and target==source.parent.with_name(source.parent.name+'65A')
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
meta=json.loads((source.parent/'changes.json').read_bytes())
assert sha(source)==meta['modelSHA256']
material=bpy.data.materials.new('Reeded1065')
entries=[]
for row in list(meta['changes']):
    if row['zone'] not in ('Light trough','Entry light') or ' | diffuser,' not in row['object']:continue
    original=bpy.data.objects[row['object']]
    coords=world(original)
    lo,hi=([fn(v[i] for v in coords) for i in range(3)] for fn in (min,max))
    cx,cy=(lo[0]+hi[0])/2,(lo[1]+hi[1])/2
    length=(hi[0]-lo[0])/2-.055
    half=(hi[1]-lo[1])/2-.065
    z=lo[2]
    bead=bpy.data.objects[original.name.replace(' | diffuser,',' | reflector bead,')]
    opening=bvh(bead)
    heights=[z-q for q in (.025,.065,.11,.16,.22,.28,.325)]
    def free_span(x,y,dx,dy):
        ds=[opening.ray_cast(Vector((x,y,h)),Vector((dx,dy,0)),200.)[3] for h in heights]
        return min(d for d in ds if d is not None)-.035
    length=min(length,free_span(cx,cy,1,0),free_span(cx,cy,-1,0))
    # Follow the pressed bead inward at the two ends. The front skin is
    # arched across the channel, so the highlights change as the player walks.
    xs=sorted({-length+i for i in (0,.12,.28,.5,.8,1.25,2.5,4.5,8)}|
              {length-i for i in (0,.12,.28,.5,.8,1.25,2.5,4.5,8)}|{0.})
    n=48
    pts=[];uvs=[];faces=[]
    for side in range(2):
        for x in xs:
            tip=max(0.,.72-(length-abs(x)))
            span=min(half-.72+math.sqrt(max(0,.72**2-tip**2)),
                     free_span(cx+x,cy,0,1), free_span(cx+x,cy,0,-1))
            for j in range(n+1):
                t=2*j/n-1
                y=t*span
                face=.11+.19*(1-t*t)+.019*(.5+.5*math.cos(t*math.pi*6))*(1-t*t)
                pts.append((cx+x,cy+y,z-(.025 if side else face)))
                uvs.append(((x/length+1)/2,(t+1)/2))
    w=n+1;s=w*len(xs)
    for i in range(len(xs)-1):
        for j in range(n):
            k=i*w+j;quad=(k,k+w,k+w+1,k+1)
            faces.append(tuple(reversed(quad)));faces.append(tuple(a+s for a in quad))
    boundary=list(range(w))+[i*w+n for i in range(1,len(xs))]+list(range(s-2,s-w-1,-1))+[i*w for i in range(len(xs)-2,0,-1)]
    for a,b in zip(boundary,boundary[1:]+boundary[:1]):faces.append((a,b,b+s,a+s))
    name=original.name.replace(' | diffuser,',' | prismatic cover,')
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(pts,[],faces);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh)
    assert all(e.is_manifold for e in bm.edges)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    volume=abs(bm.calc_volume());bm.to_mesh(mesh);bm.free()
    assert volume>0
    ob=bpy.data.objects.new(name,mesh);original.users_collection[0].objects.link(ob)
    mesh.materials.append(material);uv=mesh.uv_layers.new(name='UVMap')
    for l in mesh.loops:uv.data[l.index].uv=uvs[l.vertex_index]
    for f in mesh.polygons:f.use_smooth=f.index<2*(len(xs)-1)*n
    bpy.context.view_layer.update()
    bounds=[[fn(p[i]*(1,-1,1)[i] for p in pts) for i in range(3)] for fn in (min,max)]
    nr=dict(row,object=ob.name,finish=material.name,materialSlots=[material.name],vertices=len(pts),
            boundsMin=bounds[0],boundsMax=bounds[1],edges=len(mesh.edges),sharpEdges=0,volumeCm3=volume,
            purpose='Moulded reeded service lens with rounded ends between the pressed reflector returns')
    mesh.calc_loop_triangles();nr['triangles']=len(mesh.loop_triangles)
    tree=bvh(ob);peers=[]
    for other in meta['changes']:
        if any(other['boundsMax'][i]<bounds[0][i]-.1 or other['boundsMin'][i]>bounds[1][i]+.1 for i in range(3)):continue
        peer=bpy.data.objects.get(other['object'])
        if peer:
            hits=tree.overlap(bvh(peer))
            if hits:
                first=mesh.loop_triangles[hits[0][0]]
                centre=sum((mesh.vertices[i].co for i in first.vertices),Vector())/3
                raise ValueError((name,peer.name,len(hits),list(centre),lo,hi))
            peers.append(peer.name)
    entries.append(dict(object=name,checked=peers,backingClearanceCm=.025))
    meta['changes'].append(nr)
assert len(entries)==5
target.mkdir(exist_ok=True)
dest=target/'K01-HAB-strip65A.blend'
assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
meta.update(model=dest.name,ticket=dest.stem,modelSHA256=sha(dest),previous=source.name,previousSHA256=sha(source),
            parts=len(meta['changes']),triangleDelta=sum(r['triangles'] for r in meta['changes']),stripCovers=entries)
(target/'changes.json').write_text(json.dumps(meta,ensure_ascii=False,indent=1),encoding='utf8')
print('Complete',[(r['object'],len(r['checked'])) for r in entries])
