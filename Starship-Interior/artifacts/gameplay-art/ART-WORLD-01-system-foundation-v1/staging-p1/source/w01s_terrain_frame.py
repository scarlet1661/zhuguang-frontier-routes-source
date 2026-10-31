# ART-WORLD-01-P1 (Claude, MAIN257): evidence for the raw-FBX -> site mapping used by w01s_qinghe.py. Links the frozen 006C far blend
# collection AGP006C_TerrainComplete_36chunks (read only), reads every chunk's world vertices and compares them, vertex for vertex, with
# the frozen FBX chunks mapped by site = (-y_raw, x_raw, z_raw) (the same files w01s_qinghe.py reads: far pack, the 4 central ones from
# near-r2). Writes reports/terrain-frame-check.json; fails (exit 1) on any difference over 1 mm.
# Usage: blender -b --factory-startup --python w01s_terrain_frame.py -- <source dir> <游戏 root> <work dir>
import bpy, sys, os, glob, json, importlib.util
import numpy as np
SRC, ROOT, WORK = sys.argv[sys.argv.index('--') + 1:][:3]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C
_spec = importlib.util.spec_from_file_location('fbx_raw_flight01', os.path.join(ROOT, C.FLIGHT01, 'source', 'fbx_raw.py'))
FR = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(FR)
GA = os.path.join(ROOT, *C.GA.strip('/').split('/'))
FARB = os.path.join(GA, 'ART-GP-006C-qinghe', 'staging-far', 'source', 'ART-GP-006C_qinghe.blend')
fbx = {}
for pack in ('staging-far', 'staging-near-r2'):
    for p in sorted(glob.glob(os.path.join(GA, 'ART-GP-006C-qinghe', pack, 'fbx', 'SM_AGP006_Qinghe_Terrain_*_LOD0.fbx'))):
        fbx[os.path.basename(p)[:-4]] = p


def raw(path):
    objs = FR.find(FR.parse_fbx(path), 'Objects')[0][2]
    return np.vstack([np.array(FR.find(g[2], 'Vertices')[0][1][0], float).reshape(-1, 3) for g in FR.find(objs, 'Geometry') if FR.find(g[2], 'Vertices')])


with bpy.data.libraries.load(FARB, link=True) as (s, d):
    d.collections = ['AGP006C_TerrainComplete_36chunks']
rows, worst = [], 0.0
for o in sorted(d.collections[0].objects, key=lambda o: o.name):
    me = o.data; v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', v); M = np.array(o.matrix_world)
    b = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; key = o.name.replace('_editableOnly', ''); r = raw(fbx[key])
    site = np.stack([-r[:, 1], r[:, 0], r[:, 2]], 1); dd = float(np.abs(site - b).max()) if len(site) == len(b) else float('inf')
    worst = max(worst, dd); rows.append({'blendObject': o.name, 'fbx': os.path.relpath(fbx[key], ROOT).replace('\\', '/'), 'vertices': len(b), 'maxAbsDiff_m': dd})
rep = {'schema': 'world01-terrain-frame-check/1', 'blend': {'path': os.path.relpath(FARB, ROOT).replace('\\', '/'), 'sha256': C.sha(FARB), 'collection': 'AGP006C_TerrainComplete_36chunks'},
       'mapping': 'site (x right, y forward, z up) = (-y_raw, x_raw, z_raw)', 'chunks': rows, 'worstMaxAbsDiff_m': worst, 'pass': worst <= 1e-3}
os.makedirs(os.path.join(WORK, 'reports'), exist_ok=True)
json.dump(rep, open(os.path.join(WORK, 'reports', 'terrain-frame-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('W01S_TERRAIN_FRAME', len(rows), 'worst', worst, flush=True)
sys.exit(0 if rep['pass'] else 1)
