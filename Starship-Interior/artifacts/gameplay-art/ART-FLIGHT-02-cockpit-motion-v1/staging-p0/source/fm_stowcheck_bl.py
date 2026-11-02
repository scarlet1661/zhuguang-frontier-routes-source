# ART-FLIGHT-02 (Claude, MAIN289 follow-up): which chase frames can see the K-01 parts that are stowed in flight (stairs, gear, freight
# lift). Background Blender through run_bl.ps1: the stowed parts alone, the rest of the hull as holdout, from the fm_chase.py camera at a
# quarter of the clip size (240 x 135), 1 sample, no denoise. Writes {k: visible pixel count} for the given frames to a json; fm_adopt.py
# keeps a legacy frame (rendered while those parts were still deployed) only where the count is 0.
# Usage: blender -b --factory-startup --python fm_stowcheck_bl.py -- <source dir> <游戏 root> <work dir> <frames json list> <out json>
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index('--') + 1:]; SRC, ROOT, WORK, KS, OUTJ = argv[:5]; sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import fm_frameplan as FP
P = json.load(open(os.path.join(SRC, 'fm_params.json'), encoding='utf-8')); TR = json.load(open(os.path.join(WORK, 'data', 'track.json'), encoding='utf-8'))
CA = json.load(open(os.path.join(WORK, 'data', 'chase.json'), encoding='utf-8'))['frames']; CH = P['chase']; KL = json.load(open(KS, encoding='utf-8'))
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene


def to_bl(v):
    v = np.asarray(v, float); return Vector((float(v[0]), float(-v[2]), float(v[1])))


def m_from(cols, loc):
    m = Matrix.Identity(4)
    for j in range(3):
        c = to_bl(cols[j])
        for i in range(3):
            m[i][j] = c[i]
    m[0][3], m[1][3], m[2][3] = to_bl(loc)
    return m


def soup(name, tris):
    me = bpy.data.meshes.new(name); n = len(tris); me.vertices.add(n * 3); me.vertices.foreach_set('co', tris.reshape(-1))
    me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
    me.update(calc_edges=True); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob


Z = np.load(FP.asset_paths(ROOT)['ship']); T = Z['tris'].astype(np.float32) / 100.0; cats = [str(c) for c in Z['cats']]
stowed = np.isin(Z['cat'], [cats.index(c) for c in CH['hiddenShipCategories']])
hull = soup('hull', T[~stowed]); hull.is_holdout = True; parts = soup('stowed', T[stowed])
cam_d = bpy.data.cameras.new('cam'); cam_d.sensor_fit = 'HORIZONTAL'; cam_d.angle = math.radians(CH['fovDeg']); cam_d.clip_start = 0.5; cam_d.clip_end = 1.0e4
cam = bpy.data.objects.new('cam', cam_d); SC.collection.objects.link(cam); SC.camera = cam
r = SC.render; r.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 1; SC.cycles.use_denoising = False; SC.cycles.use_adaptive_sampling = False
r.resolution_x, r.resolution_y, r.resolution_percentage = CH['width'] // 4, CH['height'] // 4, 100; r.film_transparent = True
r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGBA'
import OpenImageIO as oiio
res = {}
for k in KL:
    fr = TR['frames'][k]; c = CA[str(k)]; anchor = np.array(fr['ship']['position']); f = np.array(fr['ship']['forward']); u = np.array(fr['ship']['up']); rr = np.cross(f, u)
    hull.matrix_world = parts.matrix_world = m_from([f, -rr, u], np.zeros(3))
    cf, cu = np.array(c['forward']), np.array(c['up']); cam.matrix_world = m_from([np.cross(cf, cu), cu, -cf], np.array(c['eye']) - anchor)
    path = os.path.join(os.path.dirname(OUTJ), '_stow_%05d.exr' % k); r.filepath = path; bpy.ops.render.render(write_still=True)
    im = oiio.ImageInput.open(path); sp = im.spec(); px = np.array(im.read_image(0, 0, 0, sp.nchannels, 'float')).reshape(sp.height, sp.width, sp.nchannels); im.close(); os.remove(path)
    a = px[..., list(sp.channelnames).index('A')]; res[str(k)] = int((a > 0.02).sum())
json.dump(res, open(OUTJ, 'w', encoding='utf-8'))
print('FM_STOWCHECK_OK', len(res), 'frames,', sum(v > 0 for v in res.values()), 'with stowed parts in view', flush=True)
