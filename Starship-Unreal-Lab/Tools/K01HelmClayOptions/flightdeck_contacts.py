"""Check foot-to-cowl seating on the final evaluated geometry, not the generating profiles."""
import json
from pathlib import Path
import bpy
from mathutils import Vector

scene=bpy.context.scene
deps=bpy.context.evaluated_depsgraph_get()
deck=bpy.data.objects["Sill | developed anti-glare surface"].evaluated_get(deps)
feet=[o.evaluated_get(deps) for o in scene.objects if o.name.startswith("Windscreen bow | forged mounting foot")]
def vertical_hit(obj,x,y,start,sign):
    inv=obj.matrix_world.inverted()
    hit,p,_,_=obj.ray_cast(inv@Vector((x,y,start)),(inv.to_3x3()@Vector((0,0,sign))).normalized())
    return (obj.matrix_world@p).z if hit else None

result={}
for y in (-75.658,78.166):
    depths=[]
    for x in (902,904,906,909,912):
        for offset in (-5.7,-3.1,0,3.1,5.7):
            z=vertical_hit(deck,x,y+offset,175,-1)
            bottom=next((v for foot in feet if (v:=vertical_hit(foot,x,y+offset,130,1)) is not None),None)
            assert z is not None and bottom is not None,(x,y,offset,z,bottom)
            depths.append(z-bottom)
    assert min(depths)>0 and max(depths)<.40,depths
    result[str(y)]={"samples":len(depths),"minSeatingCm":round(min(depths),3),"maxSeatingCm":round(max(depths),3)}
data={}
for state in (1,0,1):
    scene["ground_power"]=float(state);scene.update_tag();bpy.context.view_layer.update()
    data[str(state)]={}
    for name in ("mfd-0-attitude","mfd-1-systems","mfd-2-nav"):
        mat=bpy.data.objects[name].material_slots[0].material.evaluated_get(deps)
        emission=round(mat.node_tree.nodes["Surface"].inputs["Emission Strength"].default_value,3)
        packed=next(n for n in mat.node_tree.nodes if n.type=="TEX_IMAGE").image.packed_file is not None
        assert packed and emission==state*1.3
        data[str(state)][name]=[emission,packed]
report={"footSeating":result,"powerAfterNativeReopen":data}
(Path(bpy.data.filepath).parent/"native-check.json").write_text(json.dumps(report,indent=2))
print(report)
