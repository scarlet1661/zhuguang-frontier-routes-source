"""Recover the original table and selected serving sections. Preserve wedge normals, UV and material indices."""
import math
dine=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h23-dining-assembly'
dh=json.loads((dine/'changes-h23.json').read_bytes())
dc=json.loads((dine/'check.json').read_bytes())
ds=json.loads((dine/'receipt.json').read_bytes())
assert ds['originalTicket']==dh['ticket']=='ZG-K01-HAB-H23-DINING-ASSEMBLY'
assert ds['ticket']=='ZG-K01-HAB-H23-DINING-FINISH' and not dh['delete'] and not dc['fails']
lib=dine/dh['library']
assert sha(lib)==dh['librarySHA256']==dc['librarySHA256']==ds['librarySHA256']=='9ed3262605e90656bad03a8edab14b5b27b3735aeb480466b26cc7a9fd39957d'
assert sha(original/dh['baseline']['model'])==dh['baseline']['modelSHA256']
assert sha(original/'changes.json')==dh['baseline']['changesSHA256']
probe=root/'probe42-M02R2-H08R3DHab14F18K19B22C21C22DE-C02/geometry.json'
a=json.loads(probe.read_bytes())['items'][0]
assert a['lod0NumTriangles']==261646 and a['queryId']=='part_00180' and a['visible']
assert a['materialSlots']==['mat_0020','mat_0031','mat_0233','mat_0023','mat_0019','mat_0000','mat_0002','mat_0130','mat_0132','M_K01_Breakfast']
assert a['tableSections']==[0,0,80,1,240,592,2,2016,2912,3,10752,3646,4,21690,1064,5,24882,864,6,27474,856,7,30042,2468,8,37446,124,9,37818,249040]
cursor=9874
for rec in sorted(dh['hide'],key=lambda x:x['triangles'][0]):
    assert rec['part']=='part_00180' and rec['triangles']==[cursor,cursor+rec['count']-1]
    cursor+=rec['count']
assert cursor==261646
restore_meal='23E' in out.name
if restore_meal:
    probe=root/'probe43-M02R2-H08R3DHab14F18K19B22C21C22DEF-C02/geometry.json'
    reread=json.loads(probe.read_bytes())['items'][0]
    for field in ['lod0Indices','lod0VerticesLocalCm','shipRelativeTransform','materialSlots','tableSections','queryId']:
        assert reread[field]==a[field],field
    assert reread['tableAttrs'][:len(a['tableAttrs'])]==a['tableAttrs']
    a=reread
verts=transforms(a)
all_faces=np.array(a['lod0Indices']).reshape(-1,3)
faces=all_faces[:9874]
if restore_meal:faces=np.concatenate((faces,all_faces[12606:]))
attr=np.array(a['tableAttrs']).reshape(-1,6)
idx=attr[:,0].astype(int)
assert np.array_equal(np.unique(faces),np.sort(idx))
ix=np.zeros(len(verts),int)
ix[idx]=np.arange(len(idx))
f=ix[faces]
v=verts[idx]
n=attr[:,1:4];uv=attr[:,4:6].copy()
tri=v[f[:9874]]
assert (np.sum(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])*n[f[:9874]].mean(1),axis=1)<0).all()
uv[:,1]=1-uv[:,1]
originals=bpy.data.collections.new("H23 | Original table")
bpy.context.scene.collection.children.link(originals)
retire.append('part_00180')
# Restored sections retain the original, already assembled interfaces. Test new
# additions against the recovered triangles rather than against the old meal.
# The seven retained sections in parts[:kept] are the collision reference.
for i in ([*range(7),9] if restore_meal else range(7)):
    _,start,count=a['tableSections'][i*3:i*3+3]
    if i==6:
        # The final 140 steel faces are the discarded flat fork.
        assert start//3==9158 and count==856
        count=9874-start//3
    if i==9:start=9874*3
    idxs,local=np.unique(f[start//3:start//3+count],return_inverse=True)
    pts=v[idxs]
    if i==9:
        # The inner floor of the thrown bowl sits lower. Seat the serving
        # on its bowl, including the difference between arcs and 96 chords.
        assert len(pts)==191638 and count==249040
        radial=np.hypot(pts[:,0]-184.2,pts[:,1]-227.9)
        angle=np.arctan2(pts[:,1]-227.9,pts[:,0]-184.2)
        radial*=np.cos((angle+np.pi/96)%(np.pi/48)-np.pi/96)/np.cos(np.pi/96)
        glaze=87.512+np.interp(radial,[0,4,6.2,8.2,9.9,10.95],[1.05,1.12,1.5,2.35,3.75,4.98])
        down=float(np.min(pts[:,2]-glaze))-.005
        assert .15<down<.18
        pts[:,2]-=down
        old['serving']=dict(originalTriangles=count,lowerCm=down,minGapToBowlCm=float(np.min(pts[:,2]-glaze)),probeSHA256=sha(probe))
    tris=local.reshape(-1,3)
    name='DiningFactory%d'%i
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata((pts*[1,-1,1]).tolist(),[],tris.tolist())
    mesh.update()
    mesh.polygons.foreach_set('use_smooth',np.ones(len(tris),dtype=bool))
    layer=mesh.uv_layers.new(name='Factory')
    layer.data.foreach_set('uv',uv[idxs][tris].astype('f4').ravel())
    mesh.normals_split_custom_set_from_vertices((n[idxs]*[1,-1,1]).tolist())
    # A one-slot baked fallback. The client requires and reuses the exact original material.
    mesh.materials.append(bpy.data.materials[satin])
    obj=bpy.data.objects.new('H23 | Table retained | '+a['materialSlots'][i],mesh)
    originals.objects.link(obj)
    parts.insert(kept,dict(object=obj.name,zone=name,action='add',finish=satin,stockMaterial=a['materialSlots'][i],
                          triangles=len(tris),boundsMin=pts.min(0).tolist(),boundsMax=pts.max(0).tolist(),support='part_00180 retained section'))
    kept+=1
entries={r['object']:r for r in dh['changes']}
assert len(entries)==41
with bpy.data.libraries.load(str(lib),link=False) as (dineSource,dineSink):
    assert set(dineSource.objects)==set(entries)==set(dh['append'])
    if restore_meal:
        entries={k:r for k,r in entries.items() if r['finish']!='M_K01_Breakfast'}
        assert len(entries)==29
    dineSink.objects=list(entries)
for ob in dineSink.objects:
    row=entries[ob.name]
    assert ob.type=='MESH' and not ob.modifiers and not ob.parent and not ob.animation_data
    assert row['action']=='add' and not row.get('movesWith')
    material=ob.data.materials[0]
    key=row['finish']
    assert material.name.split('.')[0]==key and len(ob.data.materials)==1
    if key in ('mat_0132','M_K01_Breakfast'):
        row.update(zone='DiningFactory%d'%a['materialSlots'].index(key),stockMaterial=key,finish=satin)
    ob.data.materials[0]=bpy.data.materials[row['finish']]
    if not material.users:bpy.data.materials.remove(material)
    coll.objects.link(ob)
    ob.data.calc_loop_triangles()
    assert len(ob.data.loop_triangles)==row['triangles']
    pts=np.array([tuple(ob.matrix_world@q.co) for q in ob.data.vertices])*[1,-1,1]
    assert np.allclose(pts.min(0),row['boundsMin'],atol=.001) and np.allclose(pts.max(0),row['boundsMax'],atol=.001)
    # Maintain a 0.02 mm assembly allowance against the float-quantised client
    # contact planes. Move related parts together so the fork still bears on the bowl.
    if '23A' not in out.name:
        if 'edge return' in ob.name:
            side=-1 if 'aft' in ob.name else 1
            model=ob.matrix_world.copy()
            inv=model.inverted()
            for corner in ob.data.vertices:
                q=model@corner.co
                q.x+=side*.002
                q.y+=.002
                corner.co=inv@q
        else:
            ob.location.z+=(-.002 if pts.max(0)[2]<50 else .002)
        if '23B' not in out.name:
            if 'seat rivet' in ob.name:ob.location.z-=.002
            if 'link pin head' in ob.name:
                cx=pts[:,0].mean()
                axis=min((209.4,246.6),key=lambda center: abs(cx-center))
                ob.location.x+=.002 if cx>axis else -.002
            if 'mug handle' in ob.name:ob.location.x+=.006
            if restore_meal and 'drink, half left' in ob.name:
                for q in ob.data.vertices:
                    elev=q.co.z-87.51
                    if elev<1.95:continue
                    up=min(1,(elev-1.25)/(4.4-1.25))*2.28
                    radius=math.hypot(q.co.x-201.8,q.co.y+237)
                    if radius>0.1:
                        scale=1+(.34/7.2)*up/radius
                        q.co.x=201.8+(q.co.x-201.8)*scale
                        q.co.y=-237+(q.co.y+237)*scale
                    q.co.z+=up
                row['purpose']='Coffee below the old tide line, 6.68 cm above foot'
            if 'fork tine' in ob.name:
                ob.location.x-=.004
                ob.location.y-=.0025
        ob.data.update()
        bpy.context.view_layer.update()
        pts=np.array([tuple(ob.matrix_world@q.co) for q in ob.data.vertices])*[1,-1,1]
        row.update(boundsMin=pts.min(0).tolist(),boundsMax=pts.max(0).tolist(),assemblyAllowanceCm=.002)
    parts.append(row)
if '23D' in out.name:
    from meal1043 import refine
    old['serving']=refine(entries)
old['diningLibrary']=dict(sha256=dh['librarySHA256'],ticket=ds['ticket'],author=dh['author'],sourceSHA256=sha(probe),kept=258914 if restore_meal else 9874,replaced=2732 if restore_meal else 251772,count=len(entries))

