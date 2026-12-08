from pathlib import Path
import sys

from PIL import Image
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01OuterFrame997.client import previous, base, out, pipeline
from K01ShoulderKeeper991 import review as sheet

game = pipeline.game
mount = Path(game.read(out/'selected-assets.json')['directory'])
assert game.read(mount/'create.json')==game.read(mount/'reopen.json')
folders=[previous.out/'shipping'/base.name,out/'shipping'/mount.name]
sheet.dest=out/'review'
labels=['改前 · MAIN996','改后 · MAIN997']
cams={}
for sub in ('','720'):
    logs=[game.read(d/sub/'capture_summary.json') for d in folders]
    for k in ('binarySha256','seedSha256','localEye','localAim','height','fov'):
        assert logs[0][k]==logs[1][k],k
    for k in ('camera','rotation','exposure','fov','extension','vpHeight','vpWidth'):
        assert logs[0]['samples'][0][k]==logs[1]['samples'][0][k],k
    phase=game.read(folders[1]/sub/'phase-110.json')
    assert phase['actualPackagedClient'] and phase['passed'] and not phase['personalSaveAccessed']
    assert logs[1]['mountFilesSha256']==game.digest(mount/'mounted/files.json')
    ims=[Image.open(d/sub/'ground.png').convert('RGB') for d in folders]
    w,h=ims[0].size
    def region(coords):return [im.crop(tuple(round(v*w/1920) for v in coords)) for im in ims]
    local=region((475,397,885,480))
    diff=np.abs(np.array(local[0],int)-np.array(local[1],int)).max(2)
    cams[h]=dict(files=[str(d/sub/'ground.png') for d in folders],changedOver12=int((diff>12).sum()),
                 sha256=[game.digest(d/sub/'ground.png') for d in folders],eye=logs[1]['localEye'],exposure=logs[1]['samples'][0]['exposure'])
    assert cams[h]['changedOver12']>0
    if h==1080:
        sheet.strip(list(zip(region((446,398,675,503)),labels)),460,'joint.jpg')
        sheet.strip(list(zip(local,labels)),580,'upper-rail.jpg')
        sheet.strip(list(zip(region((371,388,1311,774)),labels)),570,'opening.jpg')
        sheet.strip(list(zip(ims,labels)),680,'boarding.jpg')
if (sheet.dest/'grey-b.png').exists():
    sheet.strip([(Image.open(sheet.dest/n),s) for n,s in [('grey-a.png','灰模 · 从前方看'),('grey-b.png','灰模 · 反向看')]],430,'clay.jpg')
game.write(sheet.dest/'comparison.json',dict(cameras=cams,mount=mount.name,installedOnDesktop=False))
if '--record' in sys.argv:
    from Workflow.shared_markdown import insert_before
    title='## MAIN997 · 红隼检修口外框左上转角（隔离）'
    note=(title+'\n\n按玩家截取的外框单独续修。圆顺斜边接水平上沿的实体回边，'
          '统一转角高光，保留外侧窄缝、泵盖和五块护瓦。原有护瓦 2918 个三角沿用，'
          '重导模型中与返修框边相交为 0。隔离挂载 '+mount.name+'。'
          '登船侧 720p、1080p 普通客户端同机位同曝光；前后局部和多视角灰模见 '
          'Starship-Unreal-Lab/Automation/Evidence/K01OuterFrame997/review。')
    insert_before(here.parents[2]/'Starship-Interior/docs/并行开发.md','## MAIN996 ·',note,identity=title)
print(cams)
