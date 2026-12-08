# ART-GP-006C (Claude, MAIN-176): exact render parameters of the delivered CPU previews. Runs the very render script that made them
# (previews-near/source/render_qinghe.py) inside the same read-only 005 port scene, with each bpy.ops.render.render(...) call replaced
# by a recorder - so the cameras, exposure, view transform, sampling, world and every light are read from the live scene at the moment
# each image would be rendered, not re-typed. Nothing is rendered or saved.
# Usage: blender -b <005 port .blend> --python render_params_dump.py -- <pack staging> <render dir> <render script> <out json>
import bpy, sys, os, json, math
A = sys.argv[sys.argv.index("--") + 1:]; SCRIPT, OUTJ = A[2], A[3]
REC = []
def RECORD():
    scn = bpy.context.scene; cam = scn.camera; vs = scn.view_settings
    lights = [{"name": o.name, "type": o.data.type, "energy": o.data.energy, "colour": list(o.data.color), "locationM": [round(v, 4) for v in o.location],
               "rotationEulerDeg": [round(math.degrees(v), 4) for v in o.rotation_euler], **({"angleDeg": round(math.degrees(o.data.angle), 4)} if o.data.type == "SUN" else {}),
               "hideRender": o.hide_render} for o in scn.objects if o.type == "LIGHT"]
    bg = scn.world.node_tree.nodes.get("Background") if scn.world and scn.world.node_tree else None
    REC.append({"file": os.path.basename(scn.render.filepath), "cameraLocationM": [round(v, 4) for v in cam.location], "cameraRotationEulerDeg": [round(math.degrees(v), 4) for v in cam.rotation_euler],
                "fovDeg": round(math.degrees(cam.data.angle), 4), "clipEndM": cam.data.clip_end, "resolution": [scn.render.resolution_x, scn.render.resolution_y, scn.render.resolution_percentage],
                "engine": scn.render.engine, "device": scn.cycles.device, "samples": scn.cycles.samples, "denoise": scn.cycles.use_denoising,
                "viewTransform": vs.view_transform, "look": vs.look, "exposure": vs.exposure, "gamma": vs.gamma, "filmTransparent": scn.render.film_transparent,
                "world": {"colour": list(bg.inputs[0].default_value) if bg else None, "strength": bg.inputs[1].default_value if bg else None}, "lights": lights,
                "hiddenFromRender": sorted(o.name for o in scn.objects if o.hide_render and o.name.startswith("SM_AGP005"))})
src = open(SCRIPT, encoding="utf-8").read(); n = src.count("bpy.ops.render.render(write_still=True)"); assert n >= 1
exec(compile(src.replace("bpy.ops.render.render(write_still=True)", "RECORD()"), SCRIPT, "exec"), {"__name__": "__main__", "RECORD": RECORD, "bpy": bpy})
json.dump({"method": "the render script executed with its render calls replaced by a recorder (same scene, same order); nothing rendered or saved", "renderScript": os.path.basename(SCRIPT),
           "renderCalls": n, "views": REC}, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("RENDER_PARAMS_OK", len(REC))
