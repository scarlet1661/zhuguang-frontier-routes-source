"""Make the review media from the recorded client frames, preserving the fixed camera."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
from PIL import Image

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01RoofTurret842R1 import review as reference

p=reference.photo
case=p.EVIDENCE/HERE.name
selected=p.read(case/'selected-assets.json')
case_id=Path(selected['directory']).name
old=case/'shipping/R5/1080'
new=case/'shipping'/case_id/'1080'
p.OUT=case/'review'
baseline=p.read(old/'phase-110.json')['presentationMetrics']['samples'][0]
samples=p.read(new/'phase-110.json')['presentationMetrics']['samples']
assert len(samples)==33 and all(all(row[k]==baseline[k] for k in
    ('camera','rotation','fov','exposure','vpWidth','vpHeight')) for row in samples)
assert baseline['pitch']==samples[0]['pitch']==-6
assert abs(samples[-1]['pitch']+6)<.00001 and abs(samples[16]['pitch']-48)<.00001
frames=[p.picture(new/row['file']) for row in samples]
close=(546,285,1374,861)
p.board('before-after.jpg',[('改前 · 远侧',p.picture(old/baseline['file']).crop(close)),
                            ('改后 · 同机位同姿态',frames[0].crop(close))],595,414,2)
p.board('clay-views.jpg',[(label,p.picture(p.OUT/'clay'/(name+'.png'))) for label,name in
    [('下俯 · 灰模','side-low'),('抬起 · 同机位','side-high'),('斜后方 · 仅摆臂与上罩','return')]],420,280,3)
motion=[f.crop((300,145,1644,901)).resize((896,504),Image.Resampling.LANCZOS) for f in frames]
sheet=Image.new('RGB',(448,252*5))
for j,i in enumerate((0,4,8,12,16)):
    sheet.paste(motion[i].resize((448,252)),(0,252*j))
palette=sheet.quantize(256)
gif=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in motion]
gif[0].save(p.OUT/'far-arm-motion.gif',save_all=True,append_images=gif[1:-1],loop=0,
            duration=[320 if i in (0,16) else 80 for i in range(32)],optimize=False)
subprocess.run([shutil.which('ffmpeg'),'-hide_banner','-loglevel','error','-y','-framerate','12',
                '-i',str(new/'pitch-%02d.png'),'-an','-c:v','libx264','-crf','17','-pix_fmt','yuv420p',
                '-movflags','+faststart',str(p.OUT/'far-arm-1080p.mp4')],check=True)
with Image.open(p.OUT/'far-arm-motion.gif') as result:
    assert result.n_frames==32
wide=case/'shipping'/case_id/'720'
if (wide/'captures.json').is_file():
    states=p.read(wide/'phase-110.json')['presentationMetrics']['samples']
    assert [r['pitch'] for r in states]==[-6,21,48]
    p.board('full-sweep.jpg',[(label,p.picture(wide/r['file'])) for label,r in
            zip(['下俯 6°','途中 21°','抬起 48°'],states)],496,279,3)
    (p.OUT/'review.json').write_text(json.dumps(dict(
        before=str(old),after=str(new),wide=str(wide),reviewPosesInShipping=True,
        poseSource='WFFreightPursuit::FState.Run.Gun.Pitch → PresentFreightGun405',
        fixedPart='SM_K01Def_arm',movingPart='SM_K01Def_carrier',frames=len(samples),
        sweep=p.read(HERE/'model/manifest.json')['sweep'],desktopInstalled=False),indent=2),encoding='utf8')
print(p.OUT)
