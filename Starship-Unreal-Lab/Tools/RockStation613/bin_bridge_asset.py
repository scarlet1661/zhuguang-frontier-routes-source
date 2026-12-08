"""Create or read back one independent display mesh inside the isolated editor."""
import hashlib
import json
import os
import struct
from collections import Counter
from pathlib import Path
import unreal as u

lab=Path(os.environ['WF637_LAB'])
base=lab/'Automation/Evidence/BinBridge637'
ends_only=os.environ.get('WF637_FINISH')=='ends'
out=base/'ends' if ends_only else base
assert Path(u.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
source=base/'ore-bin-bridge.obj'
path='/Game/World428/BinBridge637/SM_OreBinAccessBridge'+('Ends' if ends_only else '')
lib=u.EditorAssetLibrary
profile=os.environ.get('WF_BRIDGE_PROFILE')=='1'
if profile:
    assert ends_only and not os.environ.get('WF698_LADDER') and not os.environ.get('WF711_FEEDER')
    out=base/'girder-profile'
    source=out/'bridge-profile.obj'
edit=u.get_default_object(u.StaticMeshEditorSubsystem)
positions=[]; groups=[]; faces=[]
job=os.environ.get('WF698_LADDER')
exit_rails=os.environ.get('WF698_EXIT_RAILS')=='1'
if exit_rails:assert job=='mine'
feeder=os.environ.get('WF711_FEEDER')=='1'
atlas=feeder and os.environ.get('WF711_ATLAS')=='1'
split=os.environ.get('WF711_SPLIT')
shield=atlas and os.environ.get('WF711_SHIELD')=='1'
batch=os.environ.get('WF711_BATCH')
if split:assert atlas and (split in ('drum','fixed','fixed-fit') or (split=='batch' and batch))
scale=100
slots_by_group={'walk':0,'rail':2,'girder':1,'foot':1}
mat_paths=['/Game/Wayfarer/Materials/Instances/MI_mat_'+n for n in ('0238','0237','0242')]
slot_names=('Deck','Supports','Guardrail')
if job or feeder:
    assert not ends_only and (job in ('haven','mine') or (not job and feeder))
    out=lab/'Automation/Evidence/Feeder711' if feeder else lab/'Automation/Evidence/Access698'/job
    if exit_rails:out=base/'ladder-exit-rail'
    if atlas:out=out/'uv'
    if shield:out=out/'splash'
    if split:out=Path(batch) if split=='batch' else out/'split'/split
    spec=json.loads((out/'input.json').read_bytes())
    path,source=spec['asset'],Path(spec['obj']['path'])
    expected='/Game/World428/Feeder711/' if feeder else '/Game/Inspection698/'
    assert path.startswith(expected) and hashlib.sha256(source.read_bytes()).hexdigest()==spec['obj']['sha256']
    scale,slots_by_group,mat_paths,slot_names=spec['scale'],spec['groups'],spec['materials'],spec['slots']
if os.environ.get('WF_ROOF_RAIL_ONLY')=='1':
    assert not any((job,feeder,ends_only,profile))
    out=base/'ladder-exit-rail/private'
    source=out.parent/'bin011-exit-rails.obj'
    path='/Game/World428/RoofRail/SM_ExitRails'
    mat_paths=['/Game/Wayfarer/Materials/Instances/MI_mat_0237']
    slots_by_group={'rail':0,'girder':0}
    slot_names=('Supports',)
for line in source.read_text('ascii').splitlines():
    t=line.split()
    if not t:continue
    if t[0]=='v': positions.append(u.Vector(*[scale*float(v) for v in t[1:]]))
    if t[0]=='g': group=t[1]
    if t[0]=='f':
        for j in range(2,len(t)-1):
            faces.append([int(t[i])-1 for i in (1,j+1,j)])
            groups.append(slots_by_group[group])
if ends_only:
    for i in range(0,len(faces),12):
        if groups[i]!=2:continue
        assert groups[i:i+12]==[2]*12
        box=[positions[j] for face in faces[i:i+12] for j in face]
        end_post=any(all(abs(p.x/100-end)<.04 for p in box) for end in (77,93))
        high=min(p.z for p in box)/100>28
        slot=2 if end_post else (0 if high else 1)
        groups[i:i+12]=[slot]*12
materials=[u.load_asset(p) for p in mat_paths]
assert all(materials)
phase=os.environ['WF637_PHASE']
if atlas:
    uvfile=Path(spec['uv0']['path'])
    assert hashlib.sha256(uvfile.read_bytes()).hexdigest()==spec['uv0']['sha256']
    uvdata=json.loads(uvfile.read_bytes())
    expected_faces=spec['faces'] if split=='batch' else {'drum':144,'fixed':1928,'fixed-fit':1928}.get(split,2084 if shield else 2072)
    assert uvdata['obj']['sha256']==spec['obj']['sha256'] and len(uvdata['uv0PerFace'])==len(faces)==expected_faces
    face_uv=uvdata['uv0PerFace']
if phase=='create':
    if profile:
        baseline=Path(u.Paths.project_content_dir()).resolve()/(path[6:]+'.uasset')
        assert hashlib.sha256(baseline.read_bytes()).hexdigest()==json.loads((base/'ends/release-input.json').read_bytes())['meshSHA']
    elif (atlas and not split) or exit_rails:
        baseline=Path(u.Paths.project_content_dir()).resolve()/(path[6:]+'.uasset')
        assert hashlib.sha256(baseline.read_bytes()).hexdigest()==spec['hostBaselineSHA']
    else:assert not lib.does_asset_exist(path)
    v=[];n=[];uv=[];ix=[]
    for i,face in enumerate(faces):
        p,q,r=[positions[j] for j in face]
        normal=(r-p).cross(q-p)
        size=(normal.x**2+normal.y**2+normal.z**2)**.5
        assert size>0
        normal=u.Vector(normal.x/size,normal.y/size,normal.z/size)
        drop=max(range(3),key=lambda a:abs((normal.x,normal.y,normal.z)[a]))
        axes=[k for j,k in enumerate('xyz') if j!=drop]
        for pt in (p,q,r):
            v.append(pt);n.append(normal)
            uv.append(u.Vector2D(*face_uv[i]) if atlas else u.Vector2D(*[getattr(pt,k)/200 for k in axes]))
        ix.append(u.IntVector(3*i,3*i+1,3*i+2))
    buf=u.GeometryScriptSimpleMeshBuffers()
    buf.vertices,buf.normals,buf.uv0,buf.triangles=v,n,uv,ix
    dyn=u.DynamicMesh()
    u.GeometryScript_MeshEdits.append_buffers_to_mesh(dyn,buf)
    enable,=[key for key in dir(u.GeometryScript_Materials) if key.replace('_','').lower()=='enablematerialids']
    getattr(u.GeometryScript_Materials,enable)(dyn)
    for i,slot in enumerate(groups):
        _,ok=u.GeometryScript_Materials.set_triangle_material_id(dyn,i,slot,True)
        assert ok
    lib.make_directory(path.rsplit('/',1)[0])
    mesh=u.load_asset(path) if profile or (atlas and not split) or exit_rails else lib.duplicate_asset('/Game/World428/RockStation613/SM_W14_MotherRock',path)
    opts=u.GeometryScriptCopyMeshToAssetOptions()
    opts.enable_recompute_tangents=True
    _,result=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,mesh,opts,u.GeometryScriptMeshWriteLOD())
    assert result==u.GeometryScriptOutcomePins.SUCCESS
    slots=[]
    for name,material in zip(slot_names,materials):
        slot=u.StaticMaterial();slot.material_slot_name=name;slot.material_interface=material;slots.append(slot)
    mesh.set_editor_property('static_materials',slots)
    mesh.set_editor_property('allow_cpu_access',True)
    edit.remove_collisions(mesh)
    mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    for i in range(len(materials)):edit.enable_section_collision(mesh,False,0,i)
    assert lib.save_loaded_asset(mesh,False)
mesh=u.load_asset(path)
vertices=[]; counts=[]
for i,material in enumerate(materials):
    points,indices,_,uvs,_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
    if atlas:
        # Position plus UV identifies each wedge regardless of render-buffer reordering.
        def wedge(p,uv):
            return (struct.pack('3f',p.x,p.y,p.z),*(round(a*1024) for a in uv))
        expected=Counter(wedge(positions[v],face_uv[j]) for j,face in enumerate(faces) if groups[j]==i for v in face)
        actual=Counter(wedge(points[v],(uvs[v].x,uvs[v].y)) for v in indices)
        assert actual==expected,(i,(actual-expected).most_common(3),(expected-actual).most_common(3))
    assert mesh.get_material(i)==material and len(indices)==groups.count(i)*3
    assert not edit.is_section_collision_enabled(mesh,0,i)
    counts.append(len(indices)//3);vertices.extend(points)
assert edit.get_simple_collision_count(mesh)==0 and edit.get_lod_count(mesh)==1
bounds=[[fn(getattr(p,k) for p in vertices) for k in 'xyz'] for fn in (min,max)]
(out/(phase+'.json')).write_text(json.dumps(dict(asset=path,counts=counts,materials=[m.get_path_name() for m in materials],
    boundsCm=bounds,collisionTriangles=False,simpleColliders=0,objSHA=hashlib.sha256(source.read_bytes()).hexdigest()),indent=2),'utf8')
