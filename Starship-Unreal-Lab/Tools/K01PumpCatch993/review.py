"""Review the attachment-sized issue at the original boarding eye point."""
import json
from pathlib import Path
import sys
from PIL import Image

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShoulderKeeper991 import review as sheet
from K01PumpCatch993.client import camera,game,out,before,prior
from Workflow.shared_markdown import insert_before

def review():
    dest=out/'review'
    dest.mkdir(exist_ok=True)
    sheet.dest=dest
    mount=Path(game.read(out/'selected-assets.json')['directory'])
    assert game.read(mount/'create.json')==game.read(mount/'reopen.json')
    paths=[prior.source.out/'shipping'/before.name,out/'shipping'/mount.name]
    for folder in ('','720'):
        reports=[game.read(p/folder/'capture_summary.json') for p in paths]
        for field in ('localEye','localAim','height','fov','seedSha256','binarySha256'):
            assert reports[0][field]==reports[1][field]
        for field in ('camera','rotation','exposure','extension','vpHeight','vpWidth'):
            assert reports[0]['samples'][0][field]==reports[1]['samples'][0][field]
        assert reports[1]['mountFilesSha256']==game.digest(mount/'mounted/files.json')
        phase=game.read(paths[1]/folder/'phase-110.json')
        assert phase['actualPackagedClient'] and phase['passed'] and not phase['personalSaveAccessed']
    photos=[Image.open(p/'ground.png').convert('RGB') for p in paths]
    labels=['改前 · 截图里的原护瓦','改后 · 泵盖右侧固定扣座']
    for box,width,name in [((527,538,814,739),490,'catch.jpg'),((378,394,1306,773),640,'surround.jpg')]:
        sheet.strip([(im.crop(box),t) for im,t in zip(photos,labels)],width,name)
    sheet.strip([(Image.open(dest/(n+'.png')),l) for n,l in
                [('grey-attachment','灰模 · 装配斜视'),('grey-receiver','灰模 · 单看压扣与固定座')]],495,'grey.jpg')
    game.write(dest/'capture-sources.json',dict(paths=[str(p/'ground.png') for p in paths],mount=mount.name,
        sha=[game.digest(p/'ground.png') for p in paths],installedOnDesktop=False))
    if '--record' in sys.argv:
        assert Path(game.read(out/'playable.json')['launcher']).is_file()
        title='## MAIN993 · 红隼泵盖右侧固定扣座（隔离）'
        note=title+'\n\n'+('按玩家截图回到 MAIN991 护瓦轮廓与折面，沿用 MAIN992 暖灰泵盖材质。'
            '在泵盖右边空位增设固定扣座，围绕原压扣落点布置承力筋与三个安装点。静态外观，'
            '原生导入及重开、普通 Shipping 同机位 720p 与 1080p 已验。原图及灰模在 '
            'Starship-Unreal-Lab/Automation/Evidence/K01PumpCatch993/review。隔离挂载 '+mount.name+'。')
        insert_before(here.parents[2]/'Starship-Interior/docs/并行开发.md','## MAIN992 ·',note,identity=title)

if __name__=='__main__':
    review()
