# Synthetic travelling gap (Claude), functional check of the review only: copy cpu/loop and, for every frame t and path probe tau whose
# release time t - tau falls in [G0, G1], replace a 3 x 3 pixel block at the projected probe with the same pixels of a frame WITHOUT the feeder
# (Bench706/baseline/720/berth-wide.png, same camera and exposure): the batch released in that window is missing all the way down.
# Usage: python b2_synthetic_gap.py <cpu/loop dir> <baseline png> <out dir> <G0> <G1>   (needs WF711_LAB for the review module)
import sys, json, shutil
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).parent)); import feeder712_fall_review as R
SRC, BASE, OUT, G0, G1 = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
frames, size = R.capture(SRC, 'rotor-*.png'); px = R.projector(frames[0], size); OUT.mkdir(parents=True, exist_ok=True); shutil.copyfile(SRC / 'phase-108.json', OUT / 'phase-108.json')
tr = json.loads(Path(R.FAMILY / 'motion-stream-fall-p0/data/unreal-stream-fall.json').read_bytes())['trajectory']
lip = np.array(tr['lipUeCm']) / 100; vel = np.array(tr['dirUnit']) * tr['v0CmPerSec'] / 100; g = np.array([0, 0, -tr['gravityCmPerSec2'] / 100])
tau = np.arange(0, 0.8201, 0.005); P = np.round(px(lip + tau[:, None] * vel + .5 * tau[:, None] ** 2 * g)).astype(int); base = np.asarray(Image.open(BASE).convert('RGB'))
touched = []
for f in frames:
    im = np.asarray(Image.open(f['file']).convert('RGB')).copy(); sel = (f['t'] - tau >= G0) & (f['t'] - tau <= G1); n = 0
    for x, y in P[sel]: im[y - 1:y + 2, x - 1:x + 2] = base[y - 1:y + 2, x - 1:x + 2]; n += 1
    Image.fromarray(im).save(OUT / Path(f['file']).name); touched.append(n)
print('SYNTH_OK', 'frames touched', sum(1 for n in touched if n), 'gap release window', G0, G1)
