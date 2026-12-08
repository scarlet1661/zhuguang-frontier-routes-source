"""Validate the new pressings against the actual R10 cabin, without saving the blend."""
import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from r11_overhead import BRACKET_STATIONS, GROUP, LAMP_CENTRES, build


def ray(obj, start, direction):
    m = obj.matrix_world
    inv = m.inverted()
    ok, point, _, _ = obj.ray_cast(inv @ Vector(start),inv.to_3x3() @ Vector(direction))
    return m @ point if ok else None


def interval(obj, x, y):
    lo = ray(obj,(x,y,220),(0,0,1))
    hi = ray(obj,(x,y,253),(0,0,-1))
    if lo is None or hi is None:
        raise ValueError(("No solid at the footing",obj.name,x,y))
    return [lo.z, hi.z]


def geometry_before_after(verify_only):
    original_lights = {o.name:tuple(o.matrix_world.translation) for o in bpy.context.scene.objects
                       if o.type=="LIGHT" and o.name.startswith("Liner | reading practical")}
    lenses = [o for o in bpy.context.scene.objects if o.name.startswith("Headliner | frosted lens")]
    assert len(lenses)==4 and len(original_lights)==4
    group = bpy.data.collections[GROUP] if verify_only else build()
    bpy.context.view_layer.update()
    added=list(group.objects)
    problem_edges = []
    degenerate = []
    points = []
    triangles=0
    for ob in added:
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        if any(not e.is_manifold for e in bm.edges):
            problem_edges.append(ob.name)
        if any(p.calc_area() < .00000025 for p in bm.faces):
            degenerate.append(ob.name)
        bm.free()
        ob.data.calc_loop_triangles()
        triangles+=len(ob.data.loop_triangles)
        points.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
    assert not problem_edges and not degenerate,(problem_edges,degenerate)
    door_clear = min(p.x for p in points)-451.5
    corridor_edge = min(abs(p.y) for p in points)
    assert door_clear>125 and corridor_edge>128
    clear = []
    stations = []
    for s,side in ((-1,"Starboard"),(1,"Port")):
        for x in LAMP_CENTRES:
            samples=0
            selected=None
            for offset in (-15,-10,-5,0,5,10,15):
                for dy in (-.75,0,.75):
                    pos=(x+offset,s*(134+dy),235)
                    lens=[o for o in lenses if ray(o,pos,(0,0,1)) is not None]
                    assert len(lens)==1
                    target=ray(lens[0],pos,(0,0,1))
                    for origin in (pos,(x-31,s*100,175)):
                        direction=(target-Vector(origin)).normalized()
                        dist=(target-Vector(origin)).length
                        for ob in added:
                            hit=ray(ob,origin,direction)
                            if hit is not None and (hit-Vector(origin)).length<dist-.006:
                                raise ValueError(("Luminous aperture obscured",side,x,origin,ob.name))
                        samples+=1
                    selected=lens[0].name
            clear.append({"lens":selected,"perpendicularAndObliqueRays":samples})
        cover=bpy.data.objects[side+" | pressed cable-access cover with captive lip"]
        cove=bpy.data.objects[side+" | returned ceiling-to-cabinet molding"]
        for x in BRACKET_STATIONS:
            shoe=bpy.data.objects[side+f" | formed cabinet take-up shoe {int(x)}"]
            h=[]
            for host,y in ((cover,149.90),(cove,163.60)):
                a=interval(shoe,x,s*y)
                b=interval(host,x,s*y)
                overlap=min(a[1],b[1])-max(a[0],b[0])
                if overlap<.015:
                    raise ValueError(("Disconnected shoe",shoe.name,host.name,overlap,a,b))
                h.append(round(overlap,4))
            stations.append({"shoe":shoe.name,"innerOuterOverlapCm":h})
    for name,xyz in original_lights.items():
        assert xyz==tuple(bpy.data.objects[name].matrix_world.translation)
    report={"source":Path(bpy.data.filepath).name,"group":GROUP,"count":len(added),
        "triangles":triangles,"boundaryEdges":problem_edges,"degenerateFaces":degenerate,
        "newBoundsCm":[[round(min(p[i] for p in points),3) for i in range(3)],
                       [round(max(p[i] for p in points),3) for i in range(3)]],
        "minimumAbsYCm":round(corridor_edge,3),"minimumHeightCm":round(min(p.z for p in points),3),
        "doorPlaneCm":451.5,"minimumAxialDistanceToDoorCm":round(door_clear,3),
        "unobstructedOriginalLenses":clear,"endAndMidspanSeats":stations,
        "originalLightCoordinatesCm":original_lights,"newMaterials":0}
    return report


def render_pair(out):
    scene=bpy.context.scene
    group=bpy.data.collections[GROUP]
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=6
    scene.cycles.max_bounces=1
    scene.cycles.use_denoising=True
    scene.render.resolution_x,scene.render.resolution_y=900,506
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.view_settings.view_transform="Standard"
    scene.view_settings.exposure=0
    material=bpy.data.materials.new("Inspection only | ceiling and service rails")
    material.use_nodes=True
    nodes=material.node_tree.nodes
    links=material.node_tree.links
    nodes.clear()
    geom=nodes.new("ShaderNodeNewGeometry")
    light=nodes.new("ShaderNodeVectorMath")
    light.operation="DOT_PRODUCT"
    links.new(geom.outputs["Normal"],light.inputs[0])
    light.inputs[1].default_value=(-.56,-.68,-.47)
    energy=nodes.new("ShaderNodeMath")
    energy.operation="MULTIPLY_ADD"
    links.new(light.outputs["Value"],energy.inputs[0])
    energy.inputs[1].default_value=.32
    energy.inputs[2].default_value=.36
    ao=nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples=8
    ao.inputs["Distance"].default_value=3.3
    shaded=nodes.new("ShaderNodeMath")
    shaded.operation="MULTIPLY"
    links.new(energy.outputs[0],shaded.inputs[0])
    links.new(ao.outputs["AO"],shaded.inputs[1])
    emit=nodes.new("ShaderNodeEmission")
    links.new(shaded.outputs[0],emit.inputs[0])
    output=nodes.new("ShaderNodeOutputMaterial")
    links.new(emit.outputs["Emission"],output.inputs["Surface"])
    bpy.context.view_layer.material_override=material
    camera=bpy.data.objects.new("Inspection ceiling camera",bpy.data.cameras.new("Ceiling optics"))
    scene.collection.objects.link(camera)
    scene.camera=camera
    camera.data.sensor_fit="HORIZONTAL"
    camera.data.clip_start=.5
    camera.data.clip_end=1400
    # Player-sized eye behind the seat with a simple head turn to port.
    camera.location=(593,25,169)
    camera.rotation_euler=(Vector((657,150,241))-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.angle=math.radians(64)
    for label in ("before","after"):
        group.hide_render=label=="before"
        scene.render.filepath=str(out/f"overhead-shoulder-{label}.png")
        bpy.ops.render.render(write_still=True)


if __name__=="__main__":
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    result=geometry_before_after("--verify-existing" in args)
    out=HERE.parents[2]/"Automation/Evidence/K01HelmIntegration/craft-r11/overhead"
    out.mkdir(parents=True,exist_ok=True)
    (out/"geometry.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result,ensure_ascii=True))
    if "--preview" in args:
        render_pair(out)
