"""Compare the selected concept to matched Shipping captures of the shoulder."""
from pathlib import Path
import hashlib
import json
import sys
from PIL import Image

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShoulderKeeper991 import review as old

def review():
    out=old.ev/here.name
    before=old.ev/'K01ShoulderKeeper991'
    dest=out/'review'
    old.dest=dest
    paths=[p/'shipping'/Path(old.read(p/'selected-assets.json')['directory']).name for p in (before,out)]
    material=Path(old.read(out/'selected-assets.json')['directory'])
    assert old.read(material/'create.json')==old.read(material/'reopen.json')
    verified={}
    for h,folder in [(1080,''),(720,'720')]:
        frames=[p/folder for p in paths]
        logs=[old.read(p/'capture_summary.json') for p in frames]
        for p in frames:
            phase=old.read(p/'phase-110.json')
            assert phase['passed'] and phase['actualPackagedClient']
        for k in ('binarySha256','seedSha256','localEye','localAim','fov','height'):
            assert logs[0][k]==logs[1][k],k
        for k in ('camera','rotation','fov','exposure','extension','vpHeight','vpWidth'):
            assert logs[0]['samples'][0][k]==logs[1]['samples'][0][k],k
        assert logs[1]['samples'][0]['vpHeight']==h
        assert Path(logs[1]['mountDir']).parent==material
        assert logs[1]['mountFilesSha256']==hashlib.sha256((material/'mounted/files.json').read_bytes()).hexdigest()
        verified[h]=[hashlib.sha256((p/'ground.png').read_bytes()).hexdigest() for p in frames]
    images=[Image.open(p/'ground.png').convert('RGB') for p in paths]
    reference=Path.home()/'.codex/generated_images/01a147cd-16e2-7792-aa7f-c2d6f0243b2b/exec-e25c0ae0-485c-43e4-b534-669cff5f8a4c.png'
    labels=('改前 · MAIN991 实拍','改后 · MAIN992 实拍')
    region=(378,394,1306,773)
    old.strip([(Image.open(reference).crop((251,0,1335,443)),'E2-A · 选定原图')]+
              [(im.crop(region),t) for im,t in zip(images,labels)],680,'reference-before-after.jpg')
    old.strip([(im.crop((434,451,1204,744)),t) for im,t in zip(images,labels)],770,'boarding-close.jpg')
    old.strip(list(zip(images,labels)),780,'boarding-full.jpg')
    old.strip([(Image.open(dest/(f+'.png')),t) for f,t in [
        ('grey-mounted','装配灰模 · 登船侧'),('grey-oblique','装配灰模 · 反向斜看'),
        ('grey-liner','拆去面瓦与泵盖 · 整圈内翻边')]],460,'clay.jpg')
    (dest/'comparison.json').write_text(json.dumps(dict(reference=str(reference),sources=[str(p/'ground.png') for p in paths],
        imageHashes=verified,crop=region,nativeBundle=material.name,installedOnDesktop=False),indent=2),encoding='utf-8')
    if '--record' in sys.argv:
        from Workflow.shared_markdown import insert_before
        assert Path(old.read(out/'playable.json')['launcher']).is_file()
        title='## MAIN992 · 红隼 E2-A 护瓦整圈收边与泵盖暖金属（隔离）'
        note=title+'\n\n'+(
            '登船侧 part_02488 的大护瓦改成夹角约 23.6° 的两片连续折面。圆口的内翻边绕泵盖一整圈，'
            '底部护瓦延至支脚旁；2,160 条正斜射线复核无漏，折面与环绕件均为闭合网格。'
            '泵盖使用私有暖灰金属，实拍对色后降低了黄调。原生导入、重开通过，普通 Shipping 复用 MAIN991 '
            '同机位改前，已拍 720p 与 1080p。E2-A 原图对照、原片与拆去面瓦的灰模见 '
            'Starship-Unreal-Lab/Automation/Evidence/K01ShoulderWrap992/review。隔离挂载 '
            +material.name+'，回退 '+paths[0].name+'，待玩家审看。')
        insert_before(here.parents[2]/'Starship-Interior/docs/并行开发.md','## MAIN991 ·',note,identity=title)

if __name__=='__main__':
    review()
