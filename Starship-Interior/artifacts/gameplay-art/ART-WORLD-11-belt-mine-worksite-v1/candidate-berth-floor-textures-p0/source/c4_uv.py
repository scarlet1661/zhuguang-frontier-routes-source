# MAIN711 berth floor textures (Claude): world <-> UV0 samples for engineering readback. Cube top UV0 (verified, Surface577 cubeTop):
# u = x / 140 + 0.5, v = y / 120 + 0.5 (site metres = UE cm / 100, pad centred at the site origin); UE V = 0 is the PNG top row, so
# texel = (floor(u * 2048), floor(v * 2048)), row 0 = y -60 (south). Also: no marking colour baked (BC chroma) and value ranges.
# Usage: python c4_uv.py <new BC> <new ORM> <build.json> <out json>
import sys, json
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
NB, NO, BJ, OUT = sys.argv[1:5]
B = np.asarray(Image.open(NB).convert('RGB')).astype(int); O = np.asarray(Image.open(NO).convert('RGB')).astype(int); SJ = json.load(open(BJ))['snappedJoints']; N = 2048
pts = {'centre-strapInterior': (0.30, 20.0), 'centre-strapEdgeSeam': (SJ['strapX'][1], 20.0), 'centre-bearingPlate': (15.0, 20.0),
       'side-serviceInnerEdgeSeam': (-20.0, SJ['serviceInnerEdgeY'][1]), 'side-servicePlate': (-23.6, 53.0), 'side-serviceFrameJoint': (SJ['serviceX'][4], 53.0)}
rows = {}
for k, (x, y) in pts.items():
    u, v = x / 140 + 0.5, y / 120 + 0.5; c, r = int(np.floor(u * N)), int(np.floor(v * N))
    rows[k] = {'siteM': [round(x, 4), round(y, 4)], 'ueCm': [round(x * 100, 2), round(y * 100, 2), -165.0], 'uv0': [round(u, 6), round(v, 6)], 'texel': [c, r],
               'bcSRGB8': B[r, c].tolist(), 'ormLinear8': O[r, c].tolist(), 'bc3x3Mean': B[r - 1:r + 2, c - 1:c + 2].reshape(-1, 3).mean(0).round(1).tolist()}
chroma = (B.max(2) - B.min(2))
out = {'mapping': 'u = x / 140 + 0.5, v = y / 120 + 0.5; texel = floor(u * 2048), floor(v * 2048); PNG row 0 = y -60 (UE V = 0 at the top row)', 'samples': rows,
       'noMarkingBaked': {'bcChromaMax': int(chroma.max()), 'bcChromaP99': float(np.percentile(chroma, 99)), 'note': 'W10 steel is a cool grey (B > R by ~8); the yellow marking would be R - B > 100'},
       'ranges': {'bc': [int(B.min()), int(B.max())], 'ormR_AO': [int(O[..., 0].min()), int(O[..., 0].max())], 'ormG_rough': [int(O[..., 1].min()), int(O[..., 1].max())], 'ormB_metal': [int(O[..., 2].min()), int(O[..., 2].max())]}}
json.dump(out, open(OUT, 'w'), indent=1); print(json.dumps(out))
