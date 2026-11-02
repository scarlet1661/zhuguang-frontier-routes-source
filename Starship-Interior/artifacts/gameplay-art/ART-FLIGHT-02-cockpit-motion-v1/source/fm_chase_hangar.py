# ART-FLIGHT-02 (Claude): read-only check of the chase objects pass at the hangar, for the uncovered items of staging-p0.
#   wallBlocksShip  the rebuilt chase camera keeps its 31 m arm, while WayfarerCharacter.cpp UpdateOrbit sweeps a 22 cm sphere from the
#                   pivot and pulls the camera in at once when blocked; here the station wall sits between the camera and the ship
#                   (inside the 300 m local gate, depth at the screen centre more than 12 m short of the arm; farther out a short
#                   centre depth is the ship's own hull seen end-on)
#   hangarUnlit     the station .blend carries no hangar lights; inside, the objects layer falls to a small fraction of the sunlit hull
#                   (median luminance of the drawn pixels under 0.01 linear while they fill the frame)
# Writes work/boards/chase-hangar-check.json. Usage: python fm_chase_hangar.py <work dir> <clip id>
import sys, os, json
import numpy as np
WORK, CLIP = sys.argv[1:3]
F = json.load(open(os.path.join(WORK, 'frames', CLIP + '-chase', 'frames.json'), encoding='utf-8')); rows = []
for x in F:
    z = np.load(os.path.join(WORK, 'objects', 'chase', 'k%05d.npz' % x['k'])); rgba = z['rgba'].astype(np.float32); a = rgba[..., 3]; dep = z['depth']
    H, W = dep.shape; arm = float(np.linalg.norm(x['cameraShipCm'])) / 100.
    centre = float(np.median(dep[H // 2 - 10:H // 2 + 11, W // 2 - 10:W // 2 + 11]))
    lum = (0.2126 * rgba[..., 0] + 0.7152 * rgba[..., 1] + 0.0722 * rgba[..., 2])[a > 0.5]; med = float(np.median(lum)) if lum.size else None
    rows.append({'frame': x['frame'], 't': x['t'], 'phase': x['phase'], 'armM': round(arm, 2), 'centreDepthM': round(centre, 2), 'alphaMean': round(float(a.mean()), 3),
                 'lumMedian': None if med is None else round(med, 5), 'wallBlocksShip': bool(x['distanceM'] <= 300. and centre < arm - 12.),
                 'hangarUnlit': bool(med is not None and a.mean() > 0.9 and med < 0.01)})


def spans(key):
    out, start = [], None
    for r in rows + [{key: False, 't': None, 'frame': None}]:
        if r[key] and start is None:
            start = r
        if not r[key] and start is not None:
            out.append({'frames': [start['frame'], prev['frame']], 'planS': [round(start['t'], 3), round(prev['t'], 3)], 'n': prev['frame'] - start['frame'] + 1}); start = None
        prev = r
    return out


lit = [r['lumMedian'] for r in rows if r['lumMedian'] is not None and not r['hangarUnlit']]; dark = [r['lumMedian'] for r in rows if r['hangarUnlit']]
out = {'clip': CLIP, 'view': 'chase', 'wallBlocksShip': spans('wallBlocksShip'), 'hangarUnlit': spans('hangarUnlit'),
       'lumMedianLit': round(float(np.median(lit)), 4) if lit else None, 'lumMedianUnlit': round(float(np.median(dark)), 5) if dark else None,
       'cause': {'wallBlocksShip': 'no camera collision sweep in fm_chase.py (engine: WayfarerCharacter.cpp UpdateOrbit, SweepSingleByChannel ECC_Camera, sphere 22 cm, pull in at once, recover 600 cm/s)',
                 'hangarUnlit': 'station_relay.blend has no hangar lights; MAIN288 external frames show a lit hangar'},
       'rows': rows}
json.dump(out, open(os.path.join(WORK, 'boards', 'chase-hangar-check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('FM_CHASE_HANGAR', json.dumps({k: out[k] for k in ('wallBlocksShip', 'hangarUnlit', 'lumMedianLit', 'lumMedianUnlit')}))
