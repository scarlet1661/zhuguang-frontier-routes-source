"""Build the equipment-rack pocket in the playable map. Author assets stay intact."""
import json
import os
from pathlib import Path
import unreal as u

out=Path(os.environ['WF_INSET_OUT'])
phase=os.environ['WF_INSET_PHASE']
level='/Game/Wayfarer/Maps/WayfarerPlay'
folder='/Game/Inset333'
editor=u.get_editor_subsystem(u.LevelEditorSubsystem)
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
lib=u.EditorAssetLibrary
assert editor.load_level(level)
world=actors.get_all_level_actors()
def tagged(tag):
    a,=[a for a in world if tag in [str(t) for t in a.tags]]
    return a
def cmp(a):return a.get_component_by_class(u.StaticMeshComponent)
rack,face,shelf,wall=[tagged(k) for k in ('part_00240','part_00241','part_00243','contact_0207')]
origin=u.Vector(-929.5,229,13)
assets=u.GeometryScript_AssetUtils
identity=u.Transform()
def dynamic(mesh):
    d=u.DynamicMesh()
    _,outcome=assets.copy_mesh_from_static_mesh(mesh,d,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    assert outcome==u.GeometryScriptOutcomePins.SUCCESS
    return d
def store(name,source,geom):
    dst=folder+'/'+name
    m=u.load_asset(dst) if lib.does_asset_exist(dst) else lib.duplicate_asset(source.get_path_name(),dst)
    assert m
    _,outcome=assets.copy_mesh_to_static_mesh(geom,m,u.GeometryScriptCopyMeshToAssetOptions(),u.GeometryScriptMeshWriteLOD())
    assert outcome==u.GeometryScriptOutcomePins.SUCCESS
    # The robot samples the rack at floor height in ordinary cooked clients.
    if name in ('SM_ServiceRackPocket','SM_ServiceFacePocket'):
        m.set_editor_property('allow_cpu_access',True)
    assert lib.save_loaded_asset(m,False)
    return m
names=('SM_ServiceRackPocket','SM_ServiceFacePocket','SM_ServiceCollisionPocket','SM_KitDrawerInsert')
if phase=='build':
    lib.make_directory(folder)
    for actor,name in zip((rack,face,wall),names[:3]):
        c=cmp(actor); source=c.static_mesh
        rotation=c.get_world_rotation()
        assert max(abs(rotation.pitch),abs(rotation.yaw),abs(rotation.roll))<.01, (name,rotation)
        d=dynamic(source)
        # 0.2 cm perimeter allowance to the sleeve. Pocket stops behind the cassette.
        cut=u.DynamicMesh()
        local=c.get_world_transform().inverse_transform_location(u.Vector(origin.x,224,105.85))
        u.GeometryScript_Primitives.append_box(cut,u.GeometryScriptPrimitiveOptions(),u.Transform(location=local),38.4,62,46.9,origin=u.GeometryScriptPrimitiveOriginMode.CENTER)
        u.GeometryScript_MeshBooleans.apply_mesh_boolean(d,identity,cut,identity,u.GeometryScriptBooleanOperation.SUBTRACT,u.GeometryScriptMeshBooleanOptions())
        mesh=store(name,source,d)
        if actor==wall:
            mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            assert lib.save_loaded_asset(mesh,False)
        assert c.set_static_mesh(mesh)
    source=u.load_asset('/Game/Locker331/SM_KitLocker2')
    d=dynamic(source)
    _,pieces=u.GeometryScript_MeshDecomposition.split_mesh_by_vertex_overlap(d,None)
    insert=u.DynamicMesh()
    removed=[]
    for piece in pieces:
        bounds=u.GeometryScript_MeshQueries.get_mesh_bounding_box(piece)
        if bounds.min.z<10:
            removed.append([bounds.min.z,bounds.max.z]);continue
        u.GeometryScript_MeshEdits.append_mesh(insert,piece,identity)
    assert len(removed)==2 and len(pieces)>10, (removed,len(pieces))
    mesh=store(names[3],source,insert)
    c=cmp(shelf);assert c.set_static_mesh(mesh)
    c.set_editor_property('override_materials',[])
    shelf.set_actor_location_and_rotation(origin,u.Rotator(yaw=-90),False,True)
    shelf.set_editor_property('tags',[*shelf.tags,u.Name('WayfarerKitBay')])
    # Retire only the old blind door's decorative grip, including its binding.
    grip=tagged('part_01607')
    mech,=[a for a in world if a.get_class().get_name()=='WayfarerMechanisms']
    bind=json.loads(mech.get_editor_property('BindingData'))
    row,=[v for v in bind['actors'] if v['actor']=='part_01607']
    assert row['kind']=='visual' and not row['mechanism'] and not row['blocksPawn']
    bind['actors'].remove(row)
    mech.set_editor_property('BindingData',json.dumps(bind,separators=(',',':'),ensure_ascii=False))
    assert actors.destroy_actor(grip)
    assert editor.save_current_level()
else:
    assert 'WayfarerKitBay' in [str(t) for t in shelf.tags]
    assert not any('part_01607' in [str(t) for t in a.tags] for a in world)
result={}
for actor,name in zip((rack,face,wall,shelf),names):
    c=cmp(actor); m=c.static_mesh
    assert m.get_name()==name
    if name in names[:2]:assert m.get_editor_property('allow_cpu_access')
    tris=[]
    for section in range(m.get_num_sections(0)):
        vs,idx,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(m,0,section)
        pts=[c.get_world_transform().transform_location(v) for v in vs]
        tris.extend([[[pts[j].x,pts[j].y,pts[j].z] for j in idx[k:k+3]] for k in range(0,len(idx),3)])
    assert tris
    result[name]=tris
kit=u.load_asset('/Game/Locker331/SM_RepairKit')
kit_tris=[]
for section in range(kit.get_num_sections(0)):
    vs,idx,*_=u.ProceduralMeshLibrary.get_section_from_static_mesh(kit,0,section)
    kit_tris.extend([[[vs[j].x,vs[j].y,vs[j].z] for j in idx[k:k+3]] for k in range(0,len(idx),3)])
(out/'kit-local.json').write_text(json.dumps(kit_tris,separators=(',',':')),encoding='utf8')
assert (shelf.get_actor_location()-origin).length()<.01
(out/(phase+'-geometry.json')).write_text(json.dumps(result,separators=(',',':')),encoding='utf8')
