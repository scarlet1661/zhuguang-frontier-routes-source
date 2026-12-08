"""Compare the selected client mount with MAIN997 at identical exposure and camera."""
from pathlib import Path
import sys

import numpy as np
from PIL import Image

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01PlainOuterFrame998.client import game,previous,base,out
from K01ShoulderKeeper991 import review as sheet
from Workflow.shared_markdown import insert_before

mount=Path(game.read(out/'selected-assets.json')['directory'])
assert game.read(mount/'create.json')==game.read(mount/'reopen.json')
paths=[previous.out/'shipping'/base.name,out/'shipping'/mount.name]
sheet.dest=out/'review'
sheet.dest.mkdir(exist_ok=True)
labels=['改前 · MAIN997','改后 · MAIN998']
data={}
for sub in ('','720'):
    a,b=[game.read(d/sub/'capture_summary.json') for d in paths]
    for key in ('binarySha256','seedSha256','localEye','localAim','fov','height'):
        assert a[key]==b[key],key
    for key in ('camera','rotation','fov','exposure','vpWidth','vpHeight','extension'):
        assert a['samples'][0][key]==b['samples'][0][key],key
    assert b['mountFilesSha256']==game.digest(mount/'mounted/files.json')
    phase=game.read(paths[1]/sub/'phase-110.json')
    assert phase['actualPackagedClient'] and phase['passed'] and not phase['personalSaveAccessed']
    ims=[Image.open(d/sub/'ground.png').convert('RGB') for d in paths]
    ratio=ims[0].width/1920
    lum=[np.asarray(i.convert('L'),dtype=float) for i in ims]
    contrasts=[]
    # At each station compare the dark stroke to the median of the shoulder paint above it.
    for x,mid in [(427,487),(449,464),(491,423),(552,413),(700,412),(923,412),(1140,412)]:
        xx=round(x*ratio); yy=round(mid*ratio)
        def local_contrast(v):
            delta=max(2,round(4*ratio))
            area=v[yy-delta:yy+delta+1,xx-1:xx+2]
            paint=v[yy-round(10*ratio):yy-round(7*ratio)+1,xx-1:xx+2]
            return round(float(np.median(paint)-np.percentile(area,10)),1)
        contrasts.append([x,local_contrast(lum[0]),local_contrast(lum[1])])
    assert all(c[1]>34 and abs(c[2])<c[1]*.44 for c in contrasts),contrasts
    data[b['height']]=dict(files=[str(d/sub/'ground.png') for d in paths],contrastBeforeAfter=contrasts,
                           hashes=[game.digest(d/sub/'ground.png') for d in paths])
    if b['height']==1080:
        for box,width,file in [((374,386,1312,771),620,'opening.jpg'),((399,392,857,518),510,'corner.jpg')]:
            sheet.strip([(i.crop(box),l) for i,l in zip(ims,labels)],width,file)
        sheet.strip(list(zip(ims,labels)),725,'boarding.jpg')
game.write(sheet.dest/'comparison.json',dict(mount=mount.name,cameras=data,installedOnDesktop=False))
if '--record' in sys.argv:
    title='## MAIN998 · 红隼检修外框去掉上方附加折线（隔离）'
    note=(title+'\n\n沿用 MAIN997 网格，专门去除登船侧灰绿外框上方独立的斜折和横向暗线。'
          '私有材质同步移除遮罩线稿及远距明暗，沿用实体卷边和原扣位。'
          '普通客户端登船侧 720p、1080p 同机位同曝光对照见 Starship-Unreal-Lab/Automation/Evidence/K01PlainOuterFrame998/review。'
          '隔离挂载 '+mount.name+'。')
    insert_before(here.parents[2]/'Starship-Interior/docs/并行开发.md','## MAIN997 ·',note,identity=title)
print(data)
