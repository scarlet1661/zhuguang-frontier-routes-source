"""Publish the fixed-view turntable loop and the same three base crops."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01Nozzle832 import review as pictures

case = pictures.EVIDENCE / HERE.name
mounted = Path(pictures.read(case/'selected-assets.json')['directory'])
source = case/'shipping'/mounted.name/'yaw-clear/1080'
out = case/'review/yaw'
out.mkdir(exist_ok=True,parents=True)
metrics = pictures.read(source/'phase-110.json')['presentationMetrics']
samples = metrics['samples']
hashes = pictures.read(source/'captures.json')['images']
assert len(samples)==49 and metrics['normalSessionUnchanged']
for i, expected in ((0,0),(12,-52),(24,0),(36,52),(48,0)):
    assert abs(samples[i]['yaw']-expected)<.001
assert all(s['pitch']==12 for s in samples)
assert all(s[k]==samples[0][k] for s in samples for k in ('camera','rotation','fov','exposure'))

whole = (196,42,1772,1027)
foot = (449,570,1217,1018)
frames = []
for s in samples:
    path = source/s['file']
    assert hashes[s['file']]==pictures.sha(path)
    frames.append(pictures.picture(path).crop(whole).resize((896,560),Image.Resampling.LANCZOS))

swatch = Image.new('RGB',(448,280*5))
for j,i in enumerate((0,6,12,30,36)):
    swatch.paste(frames[i].resize((448,280)),(0,280*j))
palette = swatch.quantize(256)
# The last capture is the first pose again. Omit it from the looping copy.
gif = [f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames[:-1]]
gif[0].save(out/'base-turn.gif',save_all=True,append_images=gif[1:],loop=0,
            duration=[270 if i in (12,36) else 80 for i in range(48)],optimize=False)
pictures.OUT = out
pictures.board('base-positions.jpg',[(name,pictures.picture(source/samples[i]['file']).crop(foot))
               for i,name in [(12,'向左 52°'),(24,'居中'),(36,'向右 52°')]],480,280,3)
encode = ['-an','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart']
x,y,right,bottom = foot
subprocess.run([shutil.which('ffmpeg'),'-hide_banner','-loglevel','error','-y','-framerate','12',
                '-i',str(source/'yaw-%02d.png'),*encode,str(out/'base-turn-1080p.mp4'),
                '-vf',f'crop={right-x}:{bottom-y}:{x}:{y}',*encode,str(out/'base-turn-detail.mp4')],check=True)
with Image.open(out/'base-turn.gif') as im:
    assert im.n_frames==48 and im.info['loop']==0
(out/'review.json').write_text(json.dumps(dict(source=str(source),mount=mounted.name,
       fixedCamera=samples[0]['camera'],pitch=12,yawSequence=[0,-52,0,52,0],frames=len(samples),
       fullCrop=whole,baseCrop=foot,isolatedShippingPosePlayback=True),indent=2),encoding='utf8')
