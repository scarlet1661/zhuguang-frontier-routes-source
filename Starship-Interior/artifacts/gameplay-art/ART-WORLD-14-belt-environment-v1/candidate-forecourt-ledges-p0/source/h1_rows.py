# ART-WORLD-14 candidate-forecourt-ledges-p0 (Claude, MAIN614): the belt_mine rows of the current assembly.json that have an FBX source in the
# frozen art packages, placed in site metres. Read only. Used by the render (context) and by the check (distance of equipment to the patch).
import os
import numpy as np
from h1_common import *
W11 = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1'); W13 = os.path.join(GA, 'ART-WORLD-13-belt-mine-rocks-v1'); W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'fbx')
SRCF = {'SM_W04_Mine_LoaderGantry': os.path.join(W11, 'candidate-main-p0', 'fbx'), 'SM_W04_Mine_Conveyor': os.path.join(W11, 'candidate-main-p0', 'fbx'), 'SM_W04_Mine_Crusher': os.path.join(W11, 'candidate-main-p0', 'fbx'), 'SM_W04_Mine_Derrick': os.path.join(W11, 'candidate-main-p0', 'fbx'),
        'SM_W04_Mine_OreBin': os.path.join(W11, 'candidate-main-p0', 'fbx'), 'SM_W04_Mine_CutFace': os.path.join(W11, 'candidate-cutface-p0', 'fbx'), 'SM_W04_Mine_DeckSouth': os.path.join(W13, 'candidate-decks-p0', 'fbx'), 'SM_W04_Mine_DeckNorth': os.path.join(W13, 'candidate-decks-p0', 'fbx'),
        'SM_W04_Mine_RockC': os.path.join(W13, 'candidate-rockc-p1', 'fbx'), 'SM_W04_Mine_RockMain': os.path.join(W13, 'candidate-rockmain-p1', 'fbx'), 'SM_W04_Mine_RockB': os.path.join(W13, 'candidate-rocks-p0', 'fbx'), 'SM_W04_Mine_Boulder': os.path.join(W13, 'candidate-rocks-p0', 'fbx'),
        'SM_W04_ApproachBuoy': W04, 'SM_W14_PadBaseN': os.path.join(W14, 'candidate-pad-supports-p0-r1', 'fbx'), 'SM_W14_PadBaseS': os.path.join(W14, 'candidate-pad-supports-p0-r1', 'fbx')}
PAGE_PIECES = {'SM_W04_Mine_LoaderGantry', 'SM_W04_Mine_Conveyor', 'SM_W04_Mine_Crusher', 'SM_W04_Mine_Derrick', 'SM_W04_Mine_OreBin'}; TEX = os.path.join(W11, 'candidate-main-p0', 'textures'); ASMP = os.path.join(LAB, 'Content', 'World428', 'Data', 'assembly.json')
def read_fbx(path):
    """triangles (n, 3, 3) in the asset's UE metres and their UV0 (or None); polygons are fan-triangulated"""
    d = K.read(path); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]
    V = ar(g.one('Vertices')).reshape(-1, 3); P = np.asarray(ar(g.one('PolygonVertexIndex'))); ends = np.where(P < 0)[0]; starts = np.r_[0, ends[:-1] + 1]; c = np.where(P < 0, -P - 1, P); T = []; CI = []
    for s, e in zip(starts, ends):
        for j in range(s + 1, e): T.append([c[s], c[j], c[j + 1]]); CI.append([s, j, j + 1])
    lu = g.one('LayerElementUV'); UV = None
    if lu is not None and K.value(lu.one('MappingInformationType').props[0]) == b'ByPolygonVertex': UT = ar(lu.one('UV')).reshape(-1, 2); UI = np.asarray(ar(lu.one('UVIndex'))); UV = UT[UI][np.array(CI)]
    return V[np.array(T)][:, :, [1, 0, 2]] / 100.0, UV
def rows():
    """id -> (triangles in site metres, UV0 or None, asset name) for the belt_mine rows with a source (the mother rock row itself is left out); and the rows without one"""
    ASM = jl(ASMP); out = {}; skipped = {}; cache = {}
    for row in [r for r in ASM['pieces'] if r['site'] == 'belt_mine' and 'foundation574' not in r['id']]:
        name = row['asset'].rsplit('/', 1)[1]; path = os.path.join(SRCF[name], name + '.fbx') if name in SRCF else None
        if not path or not os.path.exists(path): skipped[row['id']] = name; continue
        if path not in cache: cache[path] = read_fbx(path)
        T, UV = cache[path]; Rm = np.array([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']]).T; out[row['id']] = ((T.reshape(-1, 3) @ Rm.T * row.get('scale', 1.0) + np.array(row['locationUeCm']) / 100.0).reshape(-1, 3, 3), UV, name)
    return out, skipped
