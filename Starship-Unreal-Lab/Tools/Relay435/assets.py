"""One private restored array, imported/reopened in the existing NullRHI asset host."""
import os,json,hashlib
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];HOST=LAB/'Automation/Work/Exterior427Assets'
ART=LAB.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-06-relay-restoration-v1/candidate-p0'
OUT=LAB/'Automation/Evidence/Relay435/assets'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    import unreal as u
    assert Path(u.Paths.project_dir()).resolve()==HOST.resolve() and '-nullrhi' in u.SystemLibrary.get_command_line().lower()
    phase=os.environ['WF435_ASSET_PHASE'];assert phase in ('create','reload')
    source=ART/'fbx/SM_W06_Relay_ArrayRestored.fbx'
    expected=json.loads((OUT/'inputs.json').read_bytes());assert sha(source)==expected['fbxSHA256']
    lib=u.EditorAssetLibrary;sub=u.get_default_object(u.StaticMeshEditorSubsystem)
    path='/Game/Relay435/Meshes/SM_W06_Relay_ArrayRestored'
    if phase=='create':
        assert not lib.does_asset_exist(path),'Do not silently overwrite a previously imported candidate'
        opt=u.FbxImportUI()
        for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,import_materials=False,import_textures=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH).items():opt.set_editor_property(k,v)
        for k,v in dict(combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=False,import_uniform_scale=1.0,convert_scene=True,convert_scene_unit=True,force_front_x_axis=False,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS).items():opt.static_mesh_import_data.set_editor_property(k,v)
        t=u.AssetImportTask();t.filename=str(source);t.destination_path='/Game/Relay435/Meshes';t.automated=True;t.save=True;t.options=opt;t.factory=u.FbxFactory()
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]);mesh=u.load_asset(path);assert mesh
        for i,s in enumerate(mesh.static_materials):
            slot=str(s.get_editor_property('imported_material_slot_name'));assert slot in ('MI_W04_GreyPanel','MI_W04_GreyDark')
            mat=u.load_asset('/Game/World428/Materials/'+slot);assert mat;mesh.set_material(i,mat)
        sub.remove_collisions(mesh);mesh.set_editor_property('allow_cpu_access',True)
        mesh.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_DEFAULT)
        assert lib.save_loaded_asset(mesh,False)
    mesh=u.load_asset(path);original=u.load_asset('/Game/World428/Placed/SM_W04_Relay_TornPanel');assert mesh and original
    sections=[u.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,i) for i in range(mesh.get_num_sections(0))]
    assert sum(len(s[1])//3 for s in sections)==180
    bounds=mesh.get_bounding_box();old=original.get_bounding_box()
    deviation=max((bounds.min-old.min).length(),(bounds.max-old.max).length());assert deviation<.01,deviation
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert slots==['MI_W04_GreyPanel','MI_W04_GreyDark']
    assert sub.get_simple_collision_count(mesh)==0
    assets={p.relative_to(HOST).as_posix():sha(p) for p in (HOST/'Content/Relay435').rglob('*.uasset')}
    assert len(assets)==1
    report=dict(passed=True,phase=phase,triangles=180,slots=slots,originalBoundsMaxDifferenceCm=deviation,assets=assets,originalMesh=original.get_path_name(),collision='visual component must be NoCollision; original collider retained',gpuVerified=False,installed=False)
    (OUT/(phase+'.json')).write_bytes(json.dumps(report,ensure_ascii=False,indent=2).encode('utf8'))
if __name__=='__main__':main()
