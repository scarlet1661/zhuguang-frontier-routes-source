# ART-WORLD-01-P1 (Claude, MAIN257): top-down DIFFUSE-COLOUR bake of the frozen Qinghe ground (the near layer's linked 006C terrain /
# facilities / river and the 005 pad, exactly as w01s_near.py links them) - the albedo the planet shell must continue so the terrain square
# does not read as a pale tile from altitude. Opens work-p1/blend/W01S_qinghe_approach_scene.blend (w01s_near.py build), puts the site
# instance back at the origin, hides the ship, renders an orthographic Cycles view straight down (10 m pixels, +-18.56 km, 4 samples) with
# the Diffuse Color pass only (no lighting, no exposure), and saves it as float32 numpy (rgb + coverage) for w01s_region.py.
# Usage: blender -b --factory-startup <scene blend> --python w01s_region_bake.py -- <source dir> <游戏 root> <work dir>
import bpy, sys, os, json
import numpy as np
import OpenImageIO as oiio
from mathutils import Matrix
SRC, ROOT, WORK = sys.argv[sys.argv.index('--') + 1:][:3]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C
PIX, EXTB = 10.0, 18560.0; NPX = int(round(2 * EXTB / PIX))
sc = bpy.context.scene; vl = bpy.context.view_layer
inst = next(o for o in bpy.data.objects if o.name.startswith('SITE_instance')); inst.matrix_world = Matrix.Identity(4)
for lc in vl.layer_collection.children:
    if lc.name.startswith('SHIP'):
        lc.exclude = True
for o in bpy.data.objects:
    if o.type == 'LIGHT' and 'CABIN' in o.name:
        o.hide_render = True
cd = bpy.data.cameras.new('W01S_BAKE_ORTHO'); cd.type = 'ORTHO'; cd.ortho_scale = 2 * EXTB; cd.clip_start = 1.0; cd.clip_end = 20000.0
cam = bpy.data.objects.new('W01S_BAKE_ORTHO', cd); sc.collection.objects.link(cam); cam.matrix_world = Matrix.Translation((0.0, 0.0, 9000.0)); sc.camera = cam
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 4; sc.cycles.use_denoising = False; sc.cycles.filter_width = 1.5
sc.render.resolution_x = sc.render.resolution_y = NPX; sc.render.resolution_percentage = 100; sc.render.film_transparent = True
vl.use_pass_diffuse_color = True; vl.material_override = None
ims = sc.render.image_settings
if hasattr(ims, 'media_type'):                                            # Blender 5: choose the multilayer media type first
    ims.media_type = 'MULTI_LAYER_IMAGE'
ims.file_format = 'OPEN_EXR_MULTILAYER'
ims.color_depth = '32'
sc.render.use_compositing = False; sc.render.use_sequencer = False       # write the raw render layer (all passes), not a composite
exr = os.path.join(WORK, 'near', 'region_bake.exr'); bpy.ops.render.render()
bpy.data.images['Render Result'].save_render(exr, scene=sc)
inp = oiio.ImageInput.open(exr); chans = {}; si = 0                     # Blender writes one EXR part (subimage) per pass
while inp.seek_subimage(si, 0):
    spec = inp.spec(); px = np.asarray(inp.read_image(si, 0, 0, spec.nchannels, 'float')).reshape(spec.height, spec.width, spec.nchannels)
    for j, n in enumerate(spec.channelnames):
        chans[n] = px[..., j]
    si += 1
inp.close(); names = sorted(chans); print('W01S_REGION_CHANNELS', names, flush=True)
ch = lambda suf: chans[next(n for n in names if n.endswith(suf))]
dc = np.stack([ch('Diffuse Color.R'), ch('Diffuse Color.G'), ch('Diffuse Color.B'), ch('Combined.A')], -1).astype(np.float32)
np.save(os.path.join(WORK, 'near', 'region_diffcol.npy'), dc); os.remove(exr)                # EXR rows are top-down already (OIIO)
libs = [{'path': os.path.relpath(bpy.path.abspath(l.filepath), ROOT).replace('\\', '/'), 'sha256': C.sha(bpy.path.abspath(l.filepath))} for l in bpy.data.libraries]
json.dump({'schema': 'world01-region-bake/1', 'scene': os.path.relpath(bpy.data.filepath, WORK).replace('\\', '/'), 'libraries': libs, 'pixel_m': PIX, 'extent_m': EXTB,
           'size': [NPX, NPX], 'samples': 4, 'pass': 'Diffuse Color (Cycles DiffCol) + Combined alpha as coverage', 'rows': 'row 0 = +y (forward), column 0 = -x',
           'channels': names, 'coverage': float((dc[..., 3] > 0.5).mean()), 'meanDiffCol': dc[..., :3][dc[..., 3] > 0.5].mean(0).round(4).tolist()},
          open(os.path.join(WORK, 'reports', 'region-bake.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('W01S_REGION_BAKE', NPX, 'coverage', round(float((dc[..., 3] > 0.5).mean()), 4), 'mean', dc[..., :3][dc[..., 3] > 0.5].mean(0).round(4).tolist(), flush=True)
