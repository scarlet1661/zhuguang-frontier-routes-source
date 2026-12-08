"""Read the native UVs of the FBX control and the procedural swatch control."""
import json
import os
from collections import Counter
from pathlib import Path
import unreal

lab=Path(os.environ['WF711_LAB']).resolve()
assert Path(unreal.Paths.project_dir()).resolve()==lab/'Automation/Work/Release382Assets'
assert '-nullrhi' in unreal.SystemLibrary.get_command_line().lower()
samples={}
for label,asset in (
    ('fbx706','/Game/World428/Bench706/SM_W11_BenchChute706'),
    ('geometryScript676','/Game/World428/Study676/SM_ReceivingMaterialTest'),
):
    mesh=unreal.load_asset(asset)
    assert mesh
    sections=[]
    for index,slot in enumerate(mesh.static_materials):
        vertices,indices,normals,uvs,tangents=unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh,0,index)
        assert len(uvs)==len(vertices) and indices
        samples_uv=Counter((round(uvs[i].x,7), round(uvs[i].y,7)) for i in indices)
        sections.append(dict(slot=index,material=mesh.get_material(index).get_path_name(),triangles=len(indices)//3,
            uv0=[[u,v,n] for (u,v),n in sorted(samples_uv.items())]))
    samples[label]=dict(asset=asset,sections=sections)
(lab/'Automation/Evidence/Feeder711/native-uv.json').write_text(json.dumps(samples,indent=2),'utf8')
