import sys, math
sys.dont_write_bytecode = True
from pathlib import Path
import bpy
from mathutils import Vector
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "source"))
import r30_cabin as cab
out = HERE / "quick"; out.mkdir(exist_ok=True)
scene = cab.room.preview.render_setup(); scene.cycles.device = "CPU"; scene.cycles.samples = 14
scene.render.resolution_x, scene.render.resolution_y = 960, 540
cab.room.preview.select_visor(False)
cam = bpy.data.cameras.new("q"); obj = bpy.data.objects.new("q", cam); scene.collection.objects.link(obj)
cam.sensor_fit = "HORIZONTAL"; cam.clip_start, cam.clip_end = .15, 9000; scene.camera = obj
for name in sys.argv[sys.argv.index("--") + 1:]:
    eye, aim, angle = cab.CAMERAS[name]
    obj.location = eye; obj.rotation_euler = (Vector(aim) - obj.location).to_track_quat("-Z", "Y").to_euler()
    cam.angle = math.radians(angle); scene.render.filepath = str(out / (name + ".png"))
    bpy.ops.render.render(write_still=True); print("QUICK", name, flush=True)