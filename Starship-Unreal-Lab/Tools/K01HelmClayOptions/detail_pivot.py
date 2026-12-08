"""Put the editable throttle origin on the through-shaft and sweep the twin cranks."""
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from detail_measure import deck

def set_axis():
    parent=bpy.data.objects["throttle"]
    children=list(parent.children)
    old={ob:ob.matrix_world.copy() for ob in children}
    origin,axes=deck(-1)
    pivot=Matrix(axes.T).to_4x4()
    pivot.translation=Vector(origin)+20*Vector(axes[0])+8.4*Vector(axes[1])+110.75*Vector(axes[2])
    parent.matrix_world=pivot
    for ob in children:
        ob.matrix_parent_inverse=pivot.inverted()@old[ob]@ob.matrix_basis.inverted()
    bpy.context.view_layer.update()
    drift=max((abs(ob.matrix_world[r][c]-old[ob][r][c]) for ob in children
               for r in range(4) for c in range(4)),default=0)
    assert drift<.0002,drift
    return parent,drift

def tree(ob):
    return BVHTree.FromPolygons([ob.matrix_world@v.co for v in ob.data.vertices],
                                [p.vertices[:] for p in ob.data.polygons])

if __name__=="__main__":
    parent,drift=set_axis()
    parent["pivotDescription"]="Local X is the axis of the common transverse shaft."
    zero=parent.matrix_world.copy()
    shells=[ob for ob in bpy.context.scene.objects if ob.name.startswith(
        ("Reference rack, pedal shaft and side stations","Lever travel | deep slot","Throttle track |"))]
    shells=[(ob.name,tree(ob)) for ob in shells]
    contacts=[]
    for angle in range(-12,13):
        parent.matrix_world=zero@Matrix.Rotation(math.radians(angle),4,"X")
        bpy.context.view_layer.update()
        for ob in parent.children:
            mov=tree(ob)
            for name,fixed in shells:
                intersections=mov.overlap(fixed)
                if intersections:contacts.append([angle,ob.name,name,len(intersections)])
    parent.matrix_world=zero
    bpy.context.view_layer.update()
    folder=Path(bpy.data.filepath).parent
    (folder/"throttle-sweep.json").write_text(json.dumps({
        "restWorldMatrixMaxEntryChange":drift,"previewAnglesDeg":[-12,12],
        "poses":25,"movingComponents":len(parent.children),"checkedFixed":len(shells),
        "intersections":contacts},indent=2),encoding="utf8")
    print("Static model inspection:",len(contacts),"intersections",contacts[:3])
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)
