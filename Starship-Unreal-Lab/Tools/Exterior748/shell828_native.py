"""Run the 748 LOD0 importer against the four meshes in the isolated 828 stage."""
import json
import os
from pathlib import Path
import runpy
import sys

directory = Path(os.environ["WF_EXTERIOR_LAB"])/"Tools/Exterior748"
sys.path.insert(0,str(directory))
import shell828_assets as assets
sys.modules["assets"] = assets
context = runpy.run_path(str(directory/"native.py"))
phase, sub, lib = (context[k] for k in ("phase","sub","lib"))
report = {}
authored = {}
stock_sections = json.loads((assets.OUT/"stock-sections.json").read_bytes()) if phase=="import" else {}
for key,path in assets.NAMES.items():
    mesh = lib.load_asset(path)
    slot_names = [str(s.material_slot_name) for s in mesh.static_materials]
    if phase == "import":
        src = lib.load_asset("/Game/Exterior748Work/"+key)
        imported = [str(s.get_editor_property("imported_material_slot_name")) for s in src.static_materials]
        assert src.get_num_sections(0) == mesh.get_num_sections(0)
        authored[key] = []
        for index in range(src.get_num_sections(0)):
            source_slot = imported[sub.get_lod_material_slot(src,0,index)]
            authored[key].append(source_slot)
            # The installed starboard shoulder deliberately points both sections to
            # one material index. The two FBX groups remain separate geometry.
            desired = stock_sections[key][0] if len(set(stock_sections[key]))==1 else source_slot
            if sub.get_lod_material_slot(mesh,0,index) != slot_names.index(desired):
                sub.set_lod_material_slot(mesh,slot_names.index(desired),0,index)
        assert lib.save_loaded_asset(mesh,False)
    report[key] = [slot_names[sub.get_lod_material_slot(mesh,0,i)] for i in range(mesh.get_num_sections(0))]
(assets.OUT/(phase+"-sections.json")).write_text(json.dumps(report,indent=2),encoding="utf8")
if phase=="import":
    (assets.OUT/"fbx-sections.json").write_text(json.dumps(authored,indent=2),encoding="utf8")
