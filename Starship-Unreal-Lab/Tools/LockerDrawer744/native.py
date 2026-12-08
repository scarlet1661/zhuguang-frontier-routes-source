"""Import and re-open privately bound assemblies in the isolated Unreal host."""
import json
import os
from pathlib import Path
import unreal as ue

LAB = Path(os.environ['WF_DRAWER_LAB'])
KEY = os.environ.get('WF_DRAWER_KEY','LockerDrawer744')
assert KEY in ('LockerDrawer744','LockerWorktop745')
OUT = LAB/'Automation/Evidence'/KEY
HOST = LAB/'Automation/Work'/(KEY+'Host')
assert Path(ue.Paths.project_dir()).resolve() == HOST.resolve()
assert '-nullrhi' in ue.SystemLibrary.get_command_line().lower()
ROOT = '/Game/Wayfarer/PumpCore737/'+KEY
G = json.loads((OUT/'geometry.json').read_bytes())
lib = ue.EditorAssetLibrary
edit = ue.MaterialEditingLibrary
sub = ue.get_default_object(ue.StaticMeshEditorSubsystem)
phase = os.environ['WF_DRAWER_PHASE']


def matpath(slot):
    return '/Game/Wayfarer/PumpCore737/LockerDrawer744/Materials/MI_C02Drawer_'+slot


if phase == 'import':
    for slot, values in G['materials'].items():
        if KEY=='LockerWorktop745':
            assert lib.does_asset_exist(matpath(slot)),slot
            continue
        mi = lib.duplicate_asset('/Game/Wayfarer/Materials/Instances/MI_mat_0250',matpath(slot))
        assert mi,slot
        edit.set_material_instance_vector_parameter_value(mi,'Tint',ue.LinearColor(*values['color'],1))
        for key, val in [('Roughness',values['roughness']),('Metallic',values['metallic']),
                         ('Patterned',0),('Stain',0),('Variation',0),('Broad',0)]:
            edit.set_material_instance_scalar_parameter_value(mi,key,val)
        edit.update_material_instance(mi)
        assert lib.save_loaded_asset(mi,False)
    for name,spec in G['meshes'].items():
        options = ue.FbxImportUI()
        options.automated_import_should_detect_type = False
        options.import_as_skeletal = options.import_materials = options.import_textures = False
        options.mesh_type_to_import = ue.FBXImportType.FBXIT_STATIC_MESH
        data = options.static_mesh_import_data
        data.combine_meshes = data.convert_scene = data.convert_scene_unit = data.transform_vertex_to_absolute = True
        data.generate_lightmap_u_vs = data.auto_generate_collision = data.remove_degenerates = False
        data.normal_import_method = ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
        task=ue.AssetImportTask()
        task.filename=str(OUT/'fbx'/(name+'.fbx'))
        task.destination_path,task.destination_name=ROOT,name
        task.automated,task.factory,task.options=True,ue.FbxFactory(),options
        ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh=lib.load_asset(ROOT+'/'+name)
        assert mesh,name
        mesh.set_editor_property('allow_cpu_access',True)
        sub.remove_collisions(mesh)
        for idx,m in enumerate(mesh.static_materials):
            slot=str(m.get_editor_property('imported_material_slot_name'))
            assert slot in spec['slots'],(name,slot)
            mesh.set_material(idx,lib.load_asset(matpath(slot)))
        settings=sub.get_lod_build_settings(mesh,0)
        settings.recompute_normals=False
        settings.recompute_tangents=True
        settings.remove_degenerates=False
        sub.set_lod_build_settings(mesh,0,settings)
        if spec['triangles']>20000:
            lods=ue.StaticMeshReductionOptions()
            lods.auto_compute_lod_screen_size=False
            levels=[]
            for fraction,screen in [(1.0,1.0),(.35,.13),(.10,.045)]:
                level=ue.StaticMeshReductionSettings()
                level.percent_triangles,level.screen_size=fraction,screen
                levels.append(level)
            lods.reduction_settings=levels
            assert sub.set_lods(mesh,lods)==3
        assert lib.save_loaded_asset(mesh,False)

report={}
for name,spec in G['meshes'].items():
    mesh=lib.load_asset(ROOT+'/'+name)
    assert isinstance(mesh,ue.StaticMesh)
    count=[]
    points=[]
    for k in range(mesh.get_num_lods()):
        tris=0
        for j in range(mesh.get_num_sections(k)):
            vertices,indices,*_ = ue.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,k,j)
            if k==0: points.extend(vertices)
            tris+=len(indices)//3
        count.append(tris)
    bounds=[[round(f(getattr(v,k) for v in points),3) for k in 'xyz'] for f in (min,max)]
    assert max(abs(a-b) for row,ideal in zip(bounds,spec['bounds']) for a,b in zip(row,ideal))<.055,(name,bounds,spec['bounds'])
    # Triangulation merges a few zero-area bevel cap triangles during import.
    assert spec['triangles']*.99<=count[0]<=spec['triangles'],(name,count,spec['triangles'])
    assert count==sorted(count,reverse=True) and sub.get_simple_collision_count(mesh)==0
    slots=[str(s.get_editor_property('imported_material_slot_name')) for s in mesh.static_materials]
    assert set(slots)==set(spec['slots'])
    for i,slot in enumerate(slots):
        assert mesh.get_material(i).get_path_name().split('.')[0]==matpath(slot)
    report[name]=dict(boundsCm=bounds,triangles=count,slots=slots)
(OUT/(phase+'.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
