# ART-GP-006D r5 (Claude): parity check of the Blender node graph against field_r5_reference.py - renders M_QH_R5_Debug (emission:
# crop random, edge distance / 4 m, frac(row frame angle / 2 pi)) on a flat plane in site coordinates, top orthographic 600 m, 512 px,
# Cycles CPU, ONE sample per pixel with a 0.01 px box filter (pixel centres), Raw view transform, 16-bit PNG. parity_compare.py then
# compares every pixel with the numpy reference. Usage: blender -b <r5 .blend> --python parity_r5.py -- <out png> <cx> <cy> <width m>
import bpy, sys, os
a = sys.argv[sys.argv.index("--") + 1:]; OUT = os.path.abspath(a[0]); cx, cy, wd = float(a[1]), float(a[2]), float(a[3])
sc = bpy.data.scenes.new("Parity")
me = bpy.data.meshes.new("ParityPlane"); h = wd * .6; me.from_pydata([(cx - h, cy - h, 0), (cx + h, cy - h, 0), (cx + h, cy + h, 0), (cx - h, cy + h, 0)], [], [(0, 1, 2, 3)])
me.uv_layers.new(name="UVMap"); me.materials.append(bpy.data.materials["M_QH_R5_Debug"]); ob = bpy.data.objects.new("ParityPlane", me); sc.collection.objects.link(ob)   # object at the origin: Object coords = site metres
cam = bpy.data.objects.new("ParityCam", bpy.data.cameras.new("ParityCam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = wd; cam.location = (cx, cy, 100.0); cam.rotation_euler = (0, 0, 0); cam.data.clip_end = 1000
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 1; sc.cycles.use_adaptive_sampling = False; sc.cycles.use_denoising = False
sc.cycles.pixel_filter_type = "BOX"; sc.cycles.filter_width = .01; sc.render.resolution_x = sc.render.resolution_y = 512; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "Raw"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0; sc.view_settings.gamma = 1; sc.render.dither_intensity = 0
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"; sc.render.image_settings.color_mode = "RGB"; sc.render.filepath = OUT
w = bpy.data.worlds.new("Black"); sc.world = w
os.makedirs(os.path.dirname(OUT), exist_ok=True); bpy.ops.render.render(write_still=True, scene=sc.name)
import numpy as np                                                                               # PIL reads 16-bit RGB PNG as 8-bit: hand the
im = bpy.data.images.load(OUT); im.colorspace_settings.name = "Non-Color"; a = np.empty(len(im.pixels), np.float32); im.pixels.foreach_get(a)   # values on as .npy
np.save(OUT[:-4] + ".npy", a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3]); print("PARITY_RENDER_OK", OUT, im.is_float)
