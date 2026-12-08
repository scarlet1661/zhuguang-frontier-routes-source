"""Edit only the final cross-section of the side returns and the depth of two bow shoes."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from door_glass_clearance import EVIDENCE, SOURCE, WINDSCREENS, emit, native_triangles, tree, unit


def evaluated_triangles(obj):
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        vertices=np.asarray([ev.matrix_world @ v.co for v in mesh.vertices])*[1,-1,1]
        indices=np.asarray([list(p.vertices) for p in mesh.loop_triangles])
        return vertices[indices]
    finally:
        ev.to_mesh_clear()


def main():
    native_source=Path(json.loads((EVIDENCE.parent/"native/source-map.json").read_bytes())["sourceFile"])
    source=Path(bpy.data.filepath)
    assert source.resolve() == native_source.resolve()
    old_checks=EVIDENCE/"door-glass-clearance.json"
    previous=EVIDENCE/"door-glass-clearance-before.json"
    if not previous.exists():
        previous.write_bytes(old_checks.read_bytes())
    rows=json.loads((SOURCE/"import-manifest.json").read_bytes())["parts"]
    glass=native_triangles([r for r in rows if r["id"] in WINDSCREENS])
    changes=[]
    for suffix in ["",".001"]:
        for name,window in [("Side console | formed cabin return","part_01821" if not suffix else "part_01823"),
                            ("Lower sill | folded shoe","part_01822")]:
            obj=bpy.data.objects[name+suffix]
            initial=evaluated_triangles(obj)
            # Measured original signed depths of each side return are 5.60 and 3.90 cm;
            # equal terminal profiles retain bilateral symmetry (the stock panes are asymmetric).
            if obj.data.users>1:
                obj.data=obj.data.copy()
            source_matrix=obj.matrix_world.copy()
            inverse=source_matrix.inverted()
            changed=0
            for vert in obj.data.vertices:
                pt=source_matrix @ vert.co
                if name.startswith("Side"):
                    fraction=min(max((pt.x-858.)/47.,0.),1.)
                    upper=min(max((pt.z-39.)/43.,0.),1.)
                    offset=Vector((0,0,-9.0*fraction*upper))
                else:
                    # Move the shoe as a rigid body toward the cabin by 0.70 cm along the pane normal.
                    fixed_plane=glass[window][0]
                    normal=unit(np.cross(fixed_plane[1]-fixed_plane[0],fixed_plane[2]-fixed_plane[0]))
                    offset=Vector(normal*[1,-1,1])*.70
                if offset.length>1.e-6:
                    vert.co=inverse @ (pt+offset)
                    changed+=1
            obj.data.update()
            bpy.context.view_layer.update()
            final=evaluated_triangles(obj)
            face=glass[window]
            clearance=min(((final.reshape(-1,3)-t[0])@unit(np.cross(t[1]-t[0],t[2]-t[0]))).min() for t in face)
            crossings=tree(final).overlap(tree(face))
            record={"name":obj.name,"window":window,"controlVerticesChanged":changed,
                    "minSeparationFromEveryExtendedGlassPlaneCm":float(clearance),"glassTriangleContacts":len(crossings),
                    "trianglesBeforeAfter":[len(initial),len(final)]}
            assert not crossings and clearance>.15,record
            if name.startswith("Lower"):
                # A shoe with no contact to the windshield bow would visually float.
                bow=evaluated_triangles(bpy.data.objects["Windshield bow | stepped inner extrusion"+suffix])
                before_pairs=len(tree(initial).overlap(tree(bow)))
                after_pairs=len(tree(final).overlap(tree(bow)))
                record["bowAttachmentTrianglePairsBeforeAfter"]=[before_pairs,after_pairs]
                assert after_pairs>0,record
            changes.append(record)
    bpy.context.scene["k01_source_root"]=str(source.parent)
    out=EVIDENCE/"K01-line-flightdeck-glass-fit.blend"
    assert out.resolve()!=source.resolve()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out),relative_remap=True,compress=False)
    emit("window-fitting-edits.json",{"source":str(source),"editableCandidate":str(out),"changes":changes})
    print(json.dumps(changes,ensure_ascii=False),flush=True)


if __name__=="__main__":
    main()
