from pathlib import Path
import sys
from PIL import Image

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ShingleReach994.client import previous,out,base
from K01ShoulderKeeper991 import review as sheet
from Workflow.shared_markdown import insert_before

def main():
    g=previous.game
    mount=Path(g.read(out/'selected-assets.json')['directory'])
    assert g.read(mount/'create.json')==g.read(mount/'reopen.json')
    sources=[previous.prior.source.out/'shipping'/previous.before.name,
             previous.out/'shipping'/base.name,out/'shipping'/mount.name]
    for sub in ('','720'):
        logs=[g.read(p/sub/'capture_summary.json') for p in sources]
        for log in logs[:2]:
            assert all(log[k]==logs[2][k] for k in ['binarySha256','seedSha256','localEye','localAim','height','fov'])
            assert all(log['samples'][0][k]==logs[2]['samples'][0][k]
                       for k in ['camera','rotation','fov','extension','vpHeight','vpWidth','exposure'])
        assert logs[2]['mountFilesSha256']==g.digest(mount/'mounted/files.json')
        phase=g.read(sources[2]/sub/'phase-110.json')
        assert phase['actualPackagedClient'] and phase['passed'] and not phase['personalSaveAccessed']
    dest=out/'review'
    sheet.dest=dest
    pics=[Image.open(p/'ground.png').convert('RGB') for p in sources]
    region=(527,538,814,739)
    labels=['原先的空隙','上版 · 外加扣座','这版 · 原护瓦向内延伸']
    sheet.strip([(pics[i].crop(region),labels[i]) for i in (0,2)],455,'pump-gap.jpg')
    sheet.strip([(p.crop(region),title) for p,title in zip(pics,labels)],374,'three-states.jpg')
    sheet.strip([(pics[i].crop((378,394,1306,773)),labels[i]) for i in (0,2)],640,'surround.jpg')
    sheet.strip([(Image.open(dest/'grey-fitted.png'),'装配灰模'),(Image.open(dest/'grey-cut.png'),'单看延伸后的护瓦内沿')],480,'grey.jpg')
    g.write(dest/'comparison.json',dict(sources=[str(p/'ground.png') for p in sources],crop=region,
        hashes=[g.digest(p/'ground.png') for p in sources],installedOnDesktop=False))
    if '--record' in sys.argv:
        assert Path(g.read(out/'playable.json')['launcher']).is_file()
        title='## MAIN994 · 红隼泵盖侧护瓦内沿延伸（隔离）'
        note=title+'\n\n'+('撤去 MAIN993 外加扣座。延伸现有右侧大瓦与相邻上下板的泵侧内沿，'
             '绕过原有锁脚与密封圈，橙色拨片从延长后的瓦面前方经过。沿用原折线与 MAIN992 暖灰泵盖。'
             '3 块瓦逐件闭合，导出面与原泵盖及扣件交线 0，9 个原空位均命中瓦面。'
             '普通 Shipping 同机位同曝光 720p、1080p 已验。原图、局部和多视角灰模见 '
             'Starship-Unreal-Lab/Automation/Evidence/K01ShingleReach994/review。隔离挂载 '+mount.name+'。')
        insert_before(here.parents[2]/'Starship-Interior/docs/并行开发.md','## MAIN993 ·',note,identity=title)

if __name__=='__main__':main()
