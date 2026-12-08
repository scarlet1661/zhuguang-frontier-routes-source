"""Fixed six representative LOD colour clones in MAIN206's isolated host."""
import os,json
from pathlib import Path
import unreal as U
R=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_COCKPIT206_ASSEMBLY')=='MAIN206'
assert json.loads((R/'cockpit-p1-marker.json').read_text())['task']=='MAIN206-P234'
E=U.EditorAssetLibrary; S=U.get_default_object(U.StaticMeshEditorSubsystem)
at=U.AssetToolsHelpers.get_asset_tools();me=U.MaterialEditingLibrary
base='/Game/Cockpit206';slots=[]
for i,color in enumerate(((1,0,0),(0,1,0),(0,0,1))):
    mat=U.load_asset(base+'/ProbeLOD'+str(i)) if E.does_asset_exist(base+'/ProbeLOD'+str(i)) else None
    if mat is None:
        mat=at.create_asset('ProbeLOD'+str(i),base,U.Material,U.MaterialFactoryNew())
        mat.set_editor_property('shading_model',U.MaterialShadingModel.MSM_UNLIT)
        node=me.create_material_expression(mat,U.MaterialExpressionConstant3Vector)
        node.set_editor_property('constant',U.LinearColor(*color,1))
        assert me.connect_material_property(node,'',U.MaterialProperty.MP_EMISSIVE_COLOR)
        me.recompile_material(mat);assert E.save_loaded_asset(mat,False)
    assert mat.get_editor_property('shading_model')==U.MaterialShadingModel.MSM_UNLIT
    slot=U.StaticMaterial();slot.set_editor_property('material_interface',mat);slots.append(slot)
rows=[]
for part in ('part_00080','part_00092','part_00133','part_00134','part_00142','part_00143'):
    src=U.load_asset(base+'/'+part);dst=base+'/Probe_'+part
    assert src
    diag=U.load_asset(dst) if E.does_asset_exist(dst) else E.duplicate_asset(src.get_path_name(),dst)
    diag.set_editor_property('static_materials',slots)
    for i in range(3):S.set_lod_material_slot(diag,i,i,0)
    assert S.set_lod_screen_sizes(diag,list(S.get_lod_screen_sizes(src)))
    assert E.save_loaded_asset(diag,False)
    assert [diag.get_num_triangles(i) for i in range(3)]==[src.get_num_triangles(i) for i in range(3)]
    assert list(S.get_lod_screen_sizes(diag))==list(S.get_lod_screen_sizes(src))
    assert S.get_simple_collision_count(diag)==0
    rows.append(dict(part=part,triangles=[diag.get_num_triangles(i) for i in range(3)],screenSizes=list(S.get_lod_screen_sizes(diag))))
(R/'probes206-result.json').write_text(json.dumps(dict(passed=True,parts=rows,materialOnlyClones=True,installed=False)),encoding='utf-8')
