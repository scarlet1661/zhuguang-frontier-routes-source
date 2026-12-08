import hashlib
import json
import os
from pathlib import Path
import unreal as ue

dest=Path(os.environ['WF_948_OUT'])
assert Path(ue.Paths.project_dir()).resolve()==Path(os.environ['WF_948_HOST']).resolve()
phase=os.environ['WF_948_PHASE']
r=json.loads((dest/'recipe.json').read_bytes())
lib,edit,prop=ue.EditorAssetLibrary,ue.MaterialEditingLibrary,ue.MaterialProperty
old_mat,old_mask=r['originalMaterials']
mp,tp=r['privateMaterial'],r['privateMask']
instances=[lib.load_asset(path) for path in r['frameInstances']]
original=lib.load_asset(old_mat)
def weights(mat):
    pending=[edit.get_material_property_input_node(mat,prop.MP_BASE_COLOR)]
    seen={}
    while pending:
        node=pending.pop()
        if node and node.get_path_name() not in seen:
            seen[node.get_path_name()]=node
            pending.extend(edit.get_inputs_for_material_expression(mat,node))
    nodes=list(seen.values())
    return next(n for n in nodes if isinstance(n,ue.MaterialExpressionCustom) and
        n.get_editor_property('description')=='Pressed lap joint and exposed rim'),nodes

base_code=weights(original)[0].get_editor_property('code')
old='float relief=reach*(-.72*shadow+.32*bevel);'
new='float relief=(Top>.5 ? reach : 0.)*(-.72*shadow+.32*bevel);'
assert base_code.count(old)==1
if phase=='create':
    assert all(inst.parent==original for inst in instances)
    assert hashlib.sha256(Path(r['maskPNG']).read_bytes()).hexdigest()==r['pngSha']
    task=ue.AssetImportTask()
    task.filename=r['maskPNG']
    task.destination_path,task.destination_name=tp.rsplit('/',1)
    task.automated=True
    ue.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assert len(task.imported_object_paths)==1
    clean=lib.load_asset(tp)
    source=lib.load_asset(old_mask)
    for attr in ['srgb','compression_settings','compression_no_alpha','never_stream','address_x','address_y','mip_gen_settings','lod_group']:
        clean.set_editor_property(attr,source.get_editor_property(attr))
    assert lib.save_loaded_asset(clean,False)
    assert lib.duplicate_asset(old_mat,mp)
    mat=lib.load_asset(mp)
    relief,nodes=weights(mat)
    samples=[n for n in nodes if isinstance(n,ue.MaterialExpressionTextureSample) and n.get_editor_property('texture')==source]
    assert len(samples)==1
    samples[0].set_editor_property('texture',clean)
    relief.set_editor_property('code',base_code.replace(old,new))
    edit.recompile_material(mat)
    assert lib.save_loaded_asset(mat,False)
    for inst in instances:
        edit.set_material_instance_parent(inst,mat)
        edit.update_material_instance(inst)
        assert lib.save_loaded_asset(inst,False)
mat,clean=lib.load_asset(mp),lib.load_asset(tp)
relief,nodes=weights(mat)
assert all(inst.parent==mat for inst in instances) and relief.get_editor_property('code')==base_code.replace(old,new)
assert any(isinstance(n,ue.MaterialExpressionTextureSample) and n.get_editor_property('texture')==clean for n in nodes)
assert not clean.srgb and clean.compression_settings==ue.TextureCompressionSettings.TC_MASKS
assert (clean.blueprint_get_size_x(),clean.blueprint_get_size_y())==(2048,2048)
record=dict(instances=[i.get_path_name() for i in instances],parent=mat.get_path_name(),mask=clean.get_path_name(),sideReliefRemoved=True)
(dest/(phase+'.json')).write_text(json.dumps(record,indent=2),encoding='utf-8')
