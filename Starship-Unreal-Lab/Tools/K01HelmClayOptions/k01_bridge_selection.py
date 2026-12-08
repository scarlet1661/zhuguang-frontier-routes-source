"""Record the isolated native hand-off against the frozen seat-workshop file."""
import bpy
import hashlib
import json
import sys
from pathlib import Path

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()
candidate=Path(bpy.data.filepath).resolve()
baseline=Path(sys.argv[sys.argv.index("--")+1]).resolve()
def state():
    return {o.name:(o.type,o.hide_render,(len(o.data.vertices),len(o.data.polygons)) if o.type=="MESH" else None)
            for o in bpy.context.scene.objects}
after=state()
sets={c.name:sorted(o.name for o in c.objects) for c in bpy.data.collections if c.get("inspectionBatch")=="K01 freight bridge"}
bpy.ops.wm.open_mainfile(filepath=str(baseline))
before=state()
report={"ticket":"ZG-ART-K01-FREIGHT-BRIDGE-NATIVE","candidate":str(candidate),"candidateSHA256":sha(candidate),
        "before":str(baseline),"beforeSHA256":sha(baseline),"units":"ship cm; retain the project's existing K01 conversion",
        "privateArtCollections":sets,"newSceneLights":sorted(n for n in after.keys()-before.keys() if after[n][0]=="LIGHT"),
        "withdrawnVisibleObjects":sorted(n for n in before.keys()&after.keys() if not before[n][1] and after[n][1]),
        "existingMeshesWithChangedCounts":{n:{"before":before[n][2],"after":after[n][2]}
          for n in sorted(before.keys()&after.keys()) if before[n][2]!=after[n][2]},
        "displaySource":"Two newly drawn, packed textures. ground_power drives local light and pixels in Blender; no runtime telemetry binding is claimed.",
        "integration":"Use this final candidate fingerprint. Reuse the existing wing desks, chair, glazing and camera; do not blindly export hidden legacy modules. Validate actual view, transforms and power/material appearance in the private client."}
(candidate.parent/"selection.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
