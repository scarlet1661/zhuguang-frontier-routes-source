# collision proxy proposal for the ADDED rock (display-only otherwise): one convex hull per added block, vertices in site m and UE cm
# (site m x 100, same axes), plus where it sits relative to the berth / pad / passage. Removed volume keeps the old query collision.
# Usage: python w18_proxies.py <params json> <blocks npz> <out json>
import sys, json
import numpy as np
PR = json.load(open(sys.argv[1])); Z = np.load(sys.argv[2]); CV = Z['CV']; out = []
offs = np.cumsum([0] + [len(b['points']) if 'points' in b else 0 for b in PR['blocks']])
# rebuild per-block vertex sets: hull points directly; polytopes from CF/CB
faces = np.split(Z['CF'], np.cumsum(Z['CL'])[:-1]) if len(Z['CL']) else []
for bi, b in enumerate(PR['blocks']):
    if b['kind'] != 'add': continue
    if 'points' in b: P = np.array(b['points'], float)
    else: P = CV[np.unique(np.concatenate([faces[k] for k in range(len(faces)) if Z['CB'][k] == bi]))]
    out.append(dict(name=b['name'], convexVerticesSiteM=np.round(P, 3).tolist(), convexVerticesUeCm=np.round(P * 100, 1).tolist(),
                    bboxSiteM=[np.round(P.min(0), 2).tolist(), np.round(P.max(0), 2).tolist()]))
json.dump(dict(note='proposal only; per-element convex proxies (no padded group boxes); the bench / step sit at the pad west edge (ship-side), the roof chunks over the mouth (underside z >= 109.5 m, far above the berthing path)',
               removedVolume='N1-N3 carve: the old query collision still fills it (off the approach path; old collision floating = inside the carved notch only)', proxies=out),
          open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print([(o['name'], o['bboxSiteM']) for o in out])
