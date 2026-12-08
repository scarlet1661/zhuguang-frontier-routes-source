"""Compare both ordinary client captures against MAIN995 without grading the images."""
from pathlib import Path
import sys
from PIL import Image
import numpy as np

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShingleEdge996.client import previous, base, out, pipeline
from K01ShoulderKeeper991 import review as sheet
from Workflow.shared_markdown import insert_before

def run(out=out):
    game=pipeline.game
    mount=Path(game.read(out/'selected-assets.json')['directory'])
    assert game.read(mount/'create.json')==game.read(mount/'reopen.json')
    folders=[previous.out/'shipping'/base.name,out/'shipping'/mount.name]
    cameras={}
    for sub in ('','720'):
        logs=[game.read(d/sub/'capture_summary.json') for d in folders]
        for k in ('binarySha256','seedSha256','localEye','localAim','height','fov'):
            assert logs[0][k]==logs[1][k],k
        for k in ('camera','rotation','exposure','fov','extension','vpHeight','vpWidth'):
            assert logs[0]['samples'][0][k]==logs[1]['samples'][0][k],k
        phase=game.read(folders[1]/sub/'phase-110.json')
        assert phase['actualPackagedClient'] and phase['passed'] and not phase['personalSaveAccessed']
        assert logs[1]['mountFilesSha256']==game.digest(mount/'mounted/files.json')
        photos=[Image.open(d/sub/'ground.png').convert('RGB') for d in folders]
        w,h=photos[0].size
        box=tuple(round(a*w/1920) for a in (378,394,1306,773))
        crops=[im.crop(box) for im in photos]
        diff=np.abs(np.asarray(crops[0],int)-np.asarray(crops[1],int)).max(2)
        cameras[h]=dict(sourceFiles=[str(d/sub/'ground.png') for d in folders],
                        sha256=[game.digest(d/sub/'ground.png') for d in folders],
                        crop=box,changedOver12=int((diff>12).sum()))
        assert cameras[h]['changedOver12']>0
        if h==1080:
            sheet.dest=out/'review'
            names=['改前 · MAIN995','改后 · MAIN996']
            sheet.strip(list(zip(photos,names)),710,'boarding.jpg')
            sheet.strip(list(zip(crops,names)),640,'surround.jpg')
            sheet.strip([(im.crop((506,532,810,750)),name) for im,name in zip(photos,names)],410,'latch.jpg')
            for crop,label in [((382,528,607,757),'aft-jamb'),((1055,397,1301,713),'forward-corner')]:
                sheet.strip([(im.crop(crop),name) for im,name in zip(photos,names)],368,label+'.jpg')
    sheet.strip([(Image.open(out/'review'/image),title) for image,title in
                 [('grey-mounted.png','灰模 · 登船侧斜视'),('grey-edge.png','灰模 · 反向斜视')]],485,'grey.jpg')
    game.write(out/'review/comparison.json',dict(cameras=cameras,mount=mount.name,installedOnDesktop=False))
    if '--record' in sys.argv:
        title='## MAIN996 · 红隼检修护瓦框边与分板缝（隔离）'
        note=title+'\n\n从 MAIN995 续改 part_02488。按现装框口放样，修净尾侧回边与外框的相交，五块护瓦分板缝改为等宽。按保留的 246 个框面与泵盖扣件检查均无交线。登船侧普通客户端 720p、1080p 同机位实拍、前后局部和双角度灰模见 Starship-Unreal-Lab/Automation/Evidence/K01ShingleEdge996/review；隔离挂载 '+mount.name+'。'
        insert_before(here.parents[2]/'Starship-Interior/docs/并行开发.md','## MAIN995 ·',note,identity=title)

if __name__=='__main__':
    run()
