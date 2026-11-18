# ART-WORLD-14 candidate-cavern-station-p0 (Claude, MAIN613): the installed belt_mine rows as geometry (site metres), shared by the render and
# the site check. Sources are the frozen packages the rows were installed from; nothing is copied.
import os, sys, json
import numpy as np
sys.dont_write_bytecode = True
from g1_design import *
sys.path.insert(1, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
W11 = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1'); W13 = os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1'); W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'fbx')
SRCF = {'SM_W04_Mine_LoaderGantry': os.path.join(W11, 'candidate-main-p0', 'fbx'), 'SM_W04_Mine_Conveyor': os.path.join(W11, 'candidate-main-p0', 'fbx'), 'SM_W04_Mine_Crusher': os.path.join(W11, 'candidate-main-p0', 'fbx'), 'SM_W04_Mine_Derrick': os.path.join(W11, 'candidate-main-p0', 'fbx'),
        'SM_W04_Mine_OreBin': os.path.join(W11, 'candidate-main-p0', 'fbx'), 'SM_W04_Mine_CutFace': os.path.join(W11, 'candidate-cutface-p0', 'fbx'), 'SM_W04_Mine_DeckSouth': os.path.join(W13, 'candidate-decks-p0', 'fbx'), 'SM_W04_Mine_DeckNorth': os.path.join(W13, 'candidate-decks-p0', 'fbx'),
        'SM_W04_Mine_RockC': os.path.join(W13, 'candidate-rockc-p1', 'fbx'), 'SM_W04_Mine_RockMain': os.path.join(W13, 'candidate-rockmain-p1', 'fbx'), 'SM_W04_Mine_RockB': os.path.join(W13, 'candidate-rocks-p0', 'fbx'), 'SM_W04_Mine_Boulder': os.path.join(W13, 'candidate-rocks-p0', 'fbx'),
        'SM_W04_ApproachBuoy': W04, 'SM_W14_PadBaseN': os.path.join(W14, 'candidate-pad-supports-p0-r1', 'fbx'), 'SM_W14_PadBaseS': os.path.join(W14, 'candidate-pad-supports-p0-r1', 'fbx')}
PAGE_PIECES = {'SM_W04_Mine_LoaderGantry', 'SM_W04_Mine_Conveyor', 'SM_W04_Mine_Crusher', 'SM_W04_Mine_Derrick', 'SM_W04_Mine_OreBin'}; TEX11 = os.path.join(W11, 'candidate-main-p0', 'textures')
def read_fbx(path):
    """triangles in piece-local UE metres (fan triangulation), slot index per triangle, per-corner UV0 or None"""
    d = K.read(path); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]; ar = lambda nd: K.value(nd.props[0])
    V = ar(g.one('Vertices')).reshape(-1, 3); P = np.asarray(ar(g.one('PolygonVertexIndex'))); ends = np.where(P < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; c = np.where(P < 0, -P - 1, P); T = []; CI = []; PI = []
    for k, (s, e) in enumerate(zip(starts, ends)):
        for j in range(s + 1, e): T.append([c[s], c[j], c[j + 1]]); CI.append([s, j, j + 1]); PI.append(k)
    lm = g.one('LayerElementMaterial'); mi = np.asarray(ar(lm.one('Materials'))).astype(int); mi = np.zeros(len(starts), int) if K.value(lm.one('MappingInformationType').props[0]) == b'AllSame' else mi
    lu = g.one('LayerElementUV'); UV = None
    if lu is not None and K.value(lu.one('MappingInformationType').props[0]) == b'ByPolygonVertex': UT = ar(lu.one('UV')).reshape(-1, 2); UI = np.asarray(ar(lu.one('UVIndex'))); UV = UT[UI][np.array(CI)]
    return V[np.array(T)][:, :, [1, 0, 2]] / 100.0, mi[np.array(PI)], UV
def place(T, row): Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; return T @ Rm.T * row.get('scale', 1.0) + np.array(row['locationUeCm']) / 100.0
REUSE = {}
try:
    for r in jl(os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'data', 'assembly.json'))['sites']['belt_mine']['reuse']: REUSE[r['id']] = os.path.join(GAME, *r['fbx'].split('/'))
except Exception as ex: print('reuse table not read:', repr(ex)[:100])
def row_meshes():
    """{row id: (site-metre triangles, slot per triangle, uv or None, asset name)} for every belt_mine row with a source; and the rows without one"""
    out = {}; skipped = {}; cache = {}
    for rid, row in ROWS.items():
        name = row['asset'].rsplit('/', 1)[1]
        if 'foundation574' in rid: continue
        path = os.path.join(SRCF[name], name + '.fbx') if name in SRCF else REUSE.get(rid)
        if not path or not os.path.exists(path): skipped[rid] = name; continue
        if path not in cache: cache[path] = read_fbx(path)
        T, MI, UV = cache[path]; out[rid] = (place(T.reshape(-1, 3), row).reshape(-1, 3, 3), MI, UV, name)
    return out, skipped
OLD_ROCK_ROWS = ['belt_mine/005', 'belt_mine/006', 'belt_mine/007'] + ['belt_mine/%03d' % i for i in range(13, 20)]
