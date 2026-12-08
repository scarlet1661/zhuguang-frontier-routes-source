"""Create two small racks of flat material chips in the isolated asset host."""
import json
import os
from pathlib import Path
import unreal as u

lab=Path(os.environ['WF676_LAB'])
receiver=os.environ.get('WF677_RECEIVER')=='1'
out=lab/'Automation/Evidence/Pickup675'/('receiver' if receiver else 'material')
window=os.environ.get('WF682_WINDOW')=='1'
if window:
    out=lab/'Automation/Evidence/WatchWindow682/glazing'
skip=os.environ.get('WF684_SKIP')=='1'
if skip:
    out=lab/'Automation/Evidence/Dispatch684/skips'
collar=os.environ.get('WF689_COLLAR')=='1'
if collar:
    out=lab/'Automation/Evidence/BinCollar689'
transfer=os.environ.get('WF694_TRANSFER') in ('1','2')
if transfer:
    out=lab/'Automation/Evidence/Workface694'
    if os.environ['WF694_TRANSFER']=='2':
        out=out/'open-bunker'
assert Path(u.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
spec=json.loads((out/'spec.json').read_bytes())
asset=spec['asset']
lib=u.EditorAssetLibrary
sub=u.get_default_object(u.StaticMeshEditorSubsystem)
materials=[u.load_asset(p) for p in spec['materials']]
expected_asset=('/Game/World428/Receiver677/SM_WorkfaceReceiver' if receiver else '/Game/World428/Study676/SM_ReceivingMaterialTest')
if window:
    expected_asset='/Game/World428/Study682/SM_WindowMaterialTest'
if skip:
    expected_asset='/Game/World428/Dispatch684/SM_DispatchSkips'
if collar:
    expected_asset='/Game/World428/BinCollar689/SM_OreBinEave'
if transfer:
    expected_asset='/Game/World428/Workface694/SM_WorkfaceTransfer'
    if os.environ['WF694_TRANSFER']=='2':
        expected_asset='/Game/World428/Workface694/SM_OpenBunkerTransfer'
assert all(materials) and asset==expected_asset
phase=os.environ['WF676_PHASE']
if phase=='create':
    assert not lib.does_asset_exist(asset)
    buf=u.GeometryScriptSimpleMeshBuffers()
    vertices=[]; normals=[]; uv=[]; faces=[]; slots=[]
    for face in spec.get('faces',[]):
        p,q,r=[u.Vector(*[v*100 for v in pt]) for pt in face['points']]
        normal=(q-p).cross(r-p)
        scaled=normal/normal.length()
        a=len(vertices)
        vertices.extend([p,q,r])
        normals.extend([scaled]*3)
        uc,vc=face['uv']
        texcoords=face.get('uvCorners',[(uc+du,vc+dv) for du,dv in ((-.004,-.004),(.004,-.004),(.004,.004))])
        uv.extend([u.Vector2D(x,y) for x,y in texcoords])
        faces.append(u.IntVector(a,a+2,a+1));slots.append(face['slot'])
    for chip in spec.get('chips',[]):
        x,y,z=chip['centreM']
        uc,vc=chip['centreUV']
        for dx,dz in ((-1,-1),(1,-1),(1,1),(-1,1)):
            vertices.append(u.Vector(100*(x+dx),100*y,100*(z+dz)))
            normals.append(u.Vector(0,-1,0))
            uv.append(u.Vector2D(uc+.012*dx,vc-.012*dz))
        a=len(vertices)-4
        faces.extend([u.IntVector(a,a+2,a+1),u.IntVector(a,a+3,a+2)])
        slots.extend([chip['slot']]*2)
    buf.vertices,buf.normals,buf.uv0,buf.triangles=vertices,normals,uv,faces
    dyn=u.DynamicMesh()
    u.GeometryScript_MeshEdits.append_buffers_to_mesh(dyn,buf)
    enable,=[k for k in dir(u.GeometryScript_Materials) if k.replace('_','').lower()=='enablematerialids']
    getattr(u.GeometryScript_Materials,enable)(dyn)
    for i,slot in enumerate(slots):
        _,ok=u.GeometryScript_Materials.set_triangle_material_id(dyn,i,slot,True)
        assert ok
    lib.make_directory(asset.rsplit('/',1)[0])
    mesh=lib.duplicate_asset('/Game/World428/RockStation613/SM_W14_MotherRock',asset)
    opts=u.GeometryScriptCopyMeshToAssetOptions()
    opts.enable_recompute_tangents=True
    _,result=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,mesh,opts,u.GeometryScriptMeshWriteLOD())
    assert result==u.GeometryScriptOutcomePins.SUCCESS
    table=[]
    for m in materials:
        row=u.StaticMaterial();row.material_slot_name=m.get_name();row.material_interface=m;table.append(row)
    mesh.set_editor_property('static_materials',table)
    mesh.set_editor_property('allow_cpu_access',True)
    sub.remove_collisions(mesh)
    mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    for i in range(len(table)):
        sub.enable_section_collision(mesh,False,0,i)
    assert lib.save_loaded_asset(mesh,False)
mesh=u.load_asset(asset)
assert mesh.get_num_lods()==1 and sub.get_simple_collision_count(mesh)==0
for i,m in enumerate(materials):
    verts,indices,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i)
    expected=(sum(f['slot']==i for f in spec['faces'])*3 if 'faces' in spec else sum(c['slot']==i for c in spec['chips'])*6)
    assert mesh.get_material(i)==m and len(indices)==expected
    assert not sub.is_section_collision_enabled(mesh,0,i)
box=mesh.get_bounding_box()
if window:
    modes=[]
    for interface in materials:
        base=interface
        while isinstance(base,u.MaterialInstanceConstant):
            base=base.parent
        modes.append(dict(material=interface.get_path_name(),base=base.get_path_name(),
                          baseBlend=str(base.get_editor_property('blend_mode'))))
    (out/'blend.json').write_text(json.dumps(modes,indent=2),'utf8')
(out/(phase+'.json')).write_text(json.dumps(dict(asset=asset,materials=[m.get_path_name() for m in materials],
    boundsCm=[[getattr(p,i) for i in 'xyz'] for p in (box.min,box.max)],testOnly=True),indent=2),'utf8')
