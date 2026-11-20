# Functional check input (Claude): two capture folders in the review's input format from CPU material.
# still/ = the engineering capture Feeder711/uv/720/berth-wide.png that the CPU preview was composited on (static original stream = continuous
# reference); loop/ = the 90 frames of the frozen motion-stream-fall-p0/views/stream-fall-720.mp4 (intermittent lumps). phase-108.json samples
# carry the berth-wide camera of the client-r2 Shipping capture and rotorSeconds = frame / 30. CPU material, not Shipping.
# Usage: python b1_cpu_capture.py <mp4> <client-r2 720 dir> <ffmpeg> <out dir> <base png>
import sys, json, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
MP4, CR2, FF, OUT, BASE = sys.argv[1:6]; OUT = Path(OUT)
cam = next(s for s in json.loads((Path(CR2) / 'phase-108.json').read_bytes())['presentationMetrics']['samples'] if s['file'] == 'rotor-000.png')
raw = subprocess.run([FF, '-v', 'error', '-i', MP4, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, 720, 1280, 3); assert len(fr) == 90
base = np.asarray(Image.open(BASE).convert('RGB'))
for name, imgs in (('still', [base]), ('loop', list(fr))):
    d = OUT / name; d.mkdir(parents=True, exist_ok=True); samples = []
    for k, im in enumerate(imgs):
        fn = 'rotor-%03d.png' % k; Image.fromarray(im).save(d / fn)
        samples.append(dict(file=fn, rotorSeconds=k / 30.0, siteCameraCm=cam['siteCameraCm'], rotation=cam['rotation'], fov=cam['fov'], siteRoot=cam['siteRoot'], exposure=cam.get('exposure')))
    (d / 'phase-108.json').write_text(json.dumps(dict(presentationMetrics=dict(samples=samples))), 'utf8')
print('CPU_CAPTURE_OK')
