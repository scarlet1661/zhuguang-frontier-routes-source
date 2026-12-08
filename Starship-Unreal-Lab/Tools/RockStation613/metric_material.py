"""Private material calibration for the 16 metre projected cavern; no changes to MAIN578 assets."""
import json
import math
import os
from pathlib import Path
import unreal as u

lab=Path(os.environ['WF_CAVERN613_LAB'])
assert Path(u.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in u.SystemLibrary.get_command_line().lower()
e=lab/'Automation/Evidence/RockStation613'
out=e/'metric-surface'
source=json.loads((e/'lighting-study/asset.json').read_bytes())
recipe=json.loads((lab.parent/'Starship-Interior/artifacts/gameplay-art/ART-WORLD-14-belt-environment-v1/candidate-material-rebuild-p0/data/material-recipe.json').read_bytes())
lib=u.EditorAssetLibrary
edit=u.MaterialEditingLibrary
base=u.load_asset(source['asset'])
old=base.get_material(0)
folder='/Game/World428/Cavern613Metric'
mat_name=folder+'/MI_CavernMetric'
mesh_name=folder+'/SM_Cavern613Metric'
intended={}
original={}
for param in ('DetailTiling','SecondTiling'):
    v=edit.get_material_instance_scalar_parameter_value(old,param)
    assert math.isclose(v,recipe['parameters'][param])
    original[param]=v
    intended[param]=v*16/recipe['uvMetresPerUnit']
# The old macro atlas encodes a different rock in 0..1. Keep both existing photographic layers.
intended.update(ToneAmount=0,CrackDarken=0,MacroNormal=0,DetailNormalCrack=0,CrackRough=0)
if not lib.does_asset_exist(mat_name):
    lib.make_directory(folder)
    mat=lib.duplicate_asset(old.get_path_name(),mat_name)
    for name,v in intended.items():
        # UE 5.8 returns false even after writing; verify the actual stored parameter below.
        edit.set_material_instance_scalar_parameter_value(mat,name,v)
    edit.update_material_instance(mat)
    assert lib.save_loaded_asset(mat,False)
mat=u.load_asset(mat_name)
assert all(math.isclose(edit.get_material_instance_scalar_parameter_value(mat,k),v,rel_tol=1e-6) for k,v in intended.items())
if not lib.does_asset_exist(mesh_name):
    mesh=lib.duplicate_asset(source['asset'],mesh_name)
    mesh.set_material(0,mat)
    assert lib.save_loaded_asset(mesh,False)
mesh=u.load_asset(mesh_name)
assert mesh.get_material(0)==mat and mesh.get_material(1)==base.get_material(1)
def bounds(asset):
    box=asset.get_bounding_box()
    return (box.min.to_tuple(),box.max.to_tuple())
assert bounds(mesh)==bounds(base),(bounds(mesh),bounds(base))
def section_data(asset,slot):
    points,triangles,normals,uv,tangents=u.ProceduralMeshLibrary.get_section_from_static_mesh(asset,0,slot)
    return ([p.to_tuple() for p in points],list(triangles),[n.to_tuple() for n in normals],
            [p.to_tuple() for p in uv],[(v.tangent_x.to_tuple(),v.flip_tangent_y) for v in tangents])
for slot in range(2):
    assert section_data(base,slot)==section_data(mesh,slot),slot
source.update(asset=mesh_name,sourceMaterials=source['materials'],materials=[mesh.get_material(i).get_name() for i in range(2)],
              privateDependencies=[mat_name.removeprefix('/Game/')],
              privateScalars=intended,originalTiling=original,macroAtlas='neutral on this study',
              visual='Same geometry, UV0 and material textures; photographic layer periods 3 m and 7.5 m along projected axes.',
              beforeMetres=[16/v for v in original.values()],afterMetres=[16/intended[k] for k in original])
(out/'asset.json').write_text(json.dumps(source,indent=2),'utf8')
