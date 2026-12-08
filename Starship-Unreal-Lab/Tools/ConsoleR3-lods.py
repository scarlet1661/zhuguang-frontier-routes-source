"""MAIN202 fixed isolated LOD assembly; never load or save a production map."""
import unreal as U
import json, os
from pathlib import Path
R=Path(U.Paths.project_dir()).resolve()
assert os.environ.get('WAYFARER_CONSOLE202_FIXED')=='MAIN202' and (R/'console202-marker.json').is_file()
E=U.EditorAssetLibrary; S=U.get_default_object(U.StaticMeshEditorSubsystem)
B='/Game/Console198'; D='/Game/Console202'
if not E.does_asset_exist(D+'/B'):
    m=E.duplicate_asset(B+'/Meshes/SM_ConsoleShell_B_LOD0',D+'/B')
    for i in (1,2):
        src=U.load_asset(B+'/Meshes/SM_ConsoleShell_B_LOD'+str(i))
        assert S.set_lod_from_static_mesh(m,i,src,0,True)==i
    assert S.set_lod_screen_sizes(m,[1.1,1.0,.5])
    counts=[m.get_num_triangles(i) for i in range(3)]
    assert counts==[1114,732,112],counts
    assert S.get_simple_collision_count(m)==0
    assert E.save_loaded_asset(m,False)
    # Diagnostic clone has identical buffers and thresholds, only three unlit
    # colours. Automatic selection can thus be observed in GPU pixels rather than
    # inferred solely from CPU distance or forced LOD settings.
    diag=E.duplicate_asset(D+'/B',D+'/LODProbe')
    at=U.AssetToolsHelpers.get_asset_tools(); me=U.MaterialEditingLibrary
    slots=[]
    for i,color in enumerate([(1,0,0),(0,1,0),(0,0,1)]):
        mat=at.create_asset('LOD'+str(i),D,U.Material,U.MaterialFactoryNew())
        mat.set_editor_property('shading_model',U.MaterialShadingModel.MSM_UNLIT)
        node=me.create_material_expression(mat,U.MaterialExpressionConstant3Vector)
        node.set_editor_property('constant',U.LinearColor(*color,1))
        assert me.connect_material_property(node,'',U.MaterialProperty.MP_EMISSIVE_COLOR)
        me.recompile_material(mat); assert E.save_loaded_asset(mat,False)
        slot=U.StaticMaterial();slot.set_editor_property('material_interface',mat);slots.append(slot)
    diag.set_editor_property('static_materials',slots)
    for i in range(3):S.set_lod_material_slot(diag,i,i,0)
    assert E.save_loaded_asset(diag,False)
    assert [diag.get_num_triangles(i) for i in range(3)]==counts
else:
    m=U.load_asset(D+'/B');diag=U.load_asset(D+'/LODProbe')
    counts=[m.get_num_triangles(i) for i in range(3)]
    assert counts==[1114,732,112] and [diag.get_num_triangles(i) for i in range(3)]==counts
    assert all(S.get_lod_material_slot(diag,i,0)==i for i in range(3))
    assert S.get_simple_collision_count(m)==0
(R/'lods.json').write_text(json.dumps(dict(passed=True,triangles=counts,screenSizes=list(S.get_lod_screen_sizes(m)),collisionCount=0,installed=False,diagnosticOnlyMaterialChanged=True)),encoding='utf-8')
