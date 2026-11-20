# MAIN703 package (Claude): analysis-crusher-intake-face-p0.building (README written separately is kept), summary, SHA256SUMS.
# Usage: python e1_package.py <work dir> <photo> <pkg.building dir>
import sys, os, shutil, hashlib, json
WK, PH, PK = sys.argv[1:4]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def cp(a, b):
    os.makedirs(os.path.dirname(os.path.join(PK, b)), exist_ok=True); shutil.copyfile(os.path.join(WK, a), os.path.join(PK, b))
cp('review-sheet.png', r'views\review-sheet.png'); cp('berth-wide_annotated_2x.png', r'views\berth-wide_annotated_2x.png')
for f in ('regions.json', 'crusher.json'): cp(f, 'data\\' + f)
for f in ('r1_tri_bl.py', 'a1_crusher.py', 'a2_regions.py', 's1_annot.py', 'e1_package.py'): cp(f, 'source\\' + f)
RG = json.load(open(os.path.join(WK, 'regions.json'))); hu = RG['head unit top-north (156-183) / east (+X)']; bd = RG['body (112-155) / east (+X)']; tp = RG['head unit top-north (156-183) / up']
SUM = {'photo': {'path': 'Automation/Evidence/Access698/normal/shipping/720/mine/berth-wide.png', 'sha256': sha(PH), 'camera': 'MAIN665 berth-wide: eye (109.82372, -109.82372, 39.4383) site m, P -13.900670, Y 135, fovH 52'},
       'crusherSource': 'site.npz 002 = WORLD-11 candidate-connections-p1 SM_W04_Mine_Crusher.fbx (f7a2a120)', 'gantry': 'site.npz 000 (installed)',
       'verdict': 'no player-visible receiving face on the cut-face (north) side: the north face (y 127, x +-12.5, z 7-29) faces away from the berth camera and the body (to y 127) and head unit (to y 130) run into the cut face 004 (y >= 126); the head-unit inlet top (x +-7, y 123-130, z 35) is hidden by gantry 000 for 90 / 90 samples -> first occluder gantry 000; no sketch',
       'visibleNearCutFace': {'headUnitEastFlank': {'site': 'x 7, y 123.0-130.0, z 29.3-32.0', 'visPx': hu['visPx'], 'bboxPx': hu['bboxPx'], 'samples': hu['samplesBy']},
                              'bodyEastFace': {'site': 'x 12.5, y 108.0-123.8 visible, z 7.0-29.0', 'visPx': bd['visPx'], 'bboxPx': bd['bboxPx']},
                              'headUnitTop': {'visPx': tp['visPx'], 'samples': tp['samplesBy']}, 'pxPerM': '5.4-5.8 (232-246 m)'},
       'feedDirection': 'from the cut face 004 (y 126-162) southwards into the head unit; the whole path lies behind the crusher body and gantry 000 in this view',
       'likelyMisread': {'part': 'conveyor belt_mine/001 head chute frame against the crusher south face', 'site': 'x +-3.2, y 105.5-107.6, z 23.0-28.1', 'screen720': '~(183-205, 100-135)', 'why': 'a dark rectangular frame at the crusher top reads as an intake; it feeds from the gantry (south) side, opposite to the cut face'}}
json.dump(SUM, open(os.path.join(PK, 'data', 'summary.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
L = []
for r, _, fs in os.walk(PK):
    for f in fs:
        if f != 'SHA256SUMS.txt': p = os.path.join(r, f); L.append((os.path.relpath(p, PK).replace('\\', '/'), sha(p)))
L.sort(); open(os.path.join(PK, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, n) for n, h in L))
print('PKG_OK', len(L) + 1, sha(os.path.join(PK, 'SHA256SUMS.txt')))
