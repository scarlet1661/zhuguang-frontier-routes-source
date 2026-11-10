# ART-K01-01 top aft R2 (Claude, MAIN422): the one author CPU pair. Copies the 720p before / after frames of k10_scene into the candidate's
# renders/cpu-720 folder and writes data/preview.json: sizes, SHAs, how many pixels the new slot owns in this view (from the mask frame, a work
# file that is not shipped) and how much those pixels change. numpy + PIL. These are Cycles CPU frames without the hangar: an author preview,
# not an Unreal capture and not evidence of an in-engine improvement.
# Usage: python k10_pstat.py <游戏 root> <work dir with fbx/ and data/> <render dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
G, OUT, REN = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__)); PR = json.load(open(os.path.join(SRC, 'k10_params.json'), encoding='utf-8')); V = PR['preview']['view']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
b = np.asarray(Image.open(os.path.join(REN, 'before_%s.png' % V)).convert('RGB')).astype(np.int16); a = np.asarray(Image.open(os.path.join(REN, 'after_%s.png' % V)).convert('RGB')).astype(np.int16)
m = np.asarray(Image.open(os.path.join(REN, 'mask_%s.png' % V)).convert('RGB'))[..., 0] > 127; w, h = (int(x) for x in PR['preview']['resolution'].split('x'))
assert a.shape == b.shape == (h, w, 3) and m.shape == (h, w) and m.any()
d = np.abs(a - b).max(-1); dst = os.path.join(OUT, 'renders', 'cpu-720'); os.makedirs(dst, exist_ok=True)
for src, name in (('before_%s.png' % V, 'rear_before.png'), ('after_%s.png' % V, 'rear_after.png')): shutil.copyfile(os.path.join(REN, src), os.path.join(dst, name))
logs = {t: json.load(open(os.path.join(REN, '%s-log.json' % t))) for t in ('before', 'after')}
ys, xs = np.nonzero(m)
R = {'what': 'author CPU preview (Cycles, no hangar, fixed lamps, AgX): not an Unreal capture', 'view': V, 'camera': json.load(open(os.path.join(SRC, 'k10_views.json'), encoding='utf-8'))['views'][V],
     'resolution': [w, h], 'samples': PR['preview']['samples'], 'before': {'file': 'renders/cpu-720/rear_before.png', 'sha256': sha(os.path.join(dst, 'rear_before.png')), 'state': 'installed MAIN421 (right-only hull)'},
     'after': {'file': 'renders/cpu-720/rear_after.png', 'sha256': sha(os.path.join(dst, 'rear_after.png')), 'state': 'the same with this candidate Hull_Main'},
     'candidateFbxSha256': sha(os.path.join(OUT, 'fbx', PR['part'] + '.fbx')), 'renderSeconds': {t: logs[t]['frames'][0]['seconds'] for t in logs}, 'totalSecondsOfTheTwoJobs': round(sum(logs[t]['totalSeconds'] for t in logs), 1),
     'newSlotPixels': int(m.sum()), 'newSlotPixelBox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'shareOfFrame': round(float(m.mean()), 4),
     'insideNewSlot': {'meanAbsDiff8bit': round(float(d[m].mean()), 2), 'shareOver12': round(float((d[m] > 12).mean()), 3), 'shareOver30': round(float((d[m] > 30).mean()), 3),
                       'meanRgbBefore': [round(float(x), 1) for x in b[m].mean(0)], 'meanRgbAfter': [round(float(x), 1) for x in a[m].mean(0)]},
     'outsideNewSlot': {'meanAbsDiff8bit': round(float(d[~m].mean()), 3), 'shareOver12': round(float((d[~m] > 12).mean()), 5),
                        'note': 'pixels outside the new slot differ only by render noise and by light bounced off the changed faces'}}
json.dump(R, open(os.path.join(OUT, 'data', 'preview.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K10_PSTAT', json.dumps({k: R[k] for k in ('newSlotPixels', 'insideNewSlot', 'outsideNewSlot', 'totalSecondsOfTheTwoJobs')}))
