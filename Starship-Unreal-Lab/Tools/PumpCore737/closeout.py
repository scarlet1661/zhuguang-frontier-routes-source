"""Keep authored inputs and an accurate project checkpoint after native review."""
import shutil
from pathlib import Path

from client import LAB, OUT, game
from Workflow.shared_markdown import insert_before


def main():
    review=game.read(OUT/'normal/visual-review.json')
    assert review['passed'] and len(review['images'])==15
    meshes=game.read(OUT/'reopen.json')
    assert meshes==game.read(OUT/'import.json')
    for spec in meshes.values():
        relative=Path('Content',spec['path'][6:]+'.uasset')
        src=LAB/'Automation/Work/Release382Assets'/relative
        dst=LAB/relative
        dst.parent.mkdir(parents=True,exist_ok=True)
        if not dst.exists():
            with src.open('rb') as original,dst.open('xb') as target:
                shutil.copyfileobj(original,target)
        assert game.digest(src)==game.digest(dst)
    demo=OUT/'试玩/开始 C-02 换芯试玩.lnk'
    assert demo.is_file()
    installed=(OUT/'desktop-installation.json').is_file()
    native=game.read(OUT/'native-737/result.json') if (OUT/'native-737/result.json').is_file() else {}
    result=dict(task='MAIN737',feature='K-01 medical cold cargo C-02 circulating pump cartridge',
       installedDesktop=installed,ordinaryClientVerified=True,fixtureDriven=True,
       nativeResult=native.get('passed'),unexpectedNativeAssertions=native.get('failedChecks',[]),
       visualReview=str(OUT/'normal/visual-review.json'),demo=str(demo),sourceBlend=str(OUT/'C02-service.blend'),
       playerRoute=['系统诊断台诊断并隔离','备件柜领取泵芯','C-02 更换泵芯','系统诊断台恢复供电并复测'],
       initializedShots=[str(OUT/'720/rack-stock.png'),str(OUT/'720/pump-ready.png'),str(OUT/'reload/reopened.png')],
       personalSaveAccessed=False,phaseReloadIdentical=True,priorDesktop=731)
    game.write(OUT/'review.json',result)
    status=('桌面已更新，原存档参数及 MAIN731 程序回退已核对。' if installed
            else '独立普通客户端可试玩。原生全量回归与正式桌面发布状态见回执，当前桌面仍为 MAIN731。')
    block='''## MAIN737 · 红隼冷链泵芯的存放、拆装与复测

K-01 中舱备件柜原黄筒 part_02651 改为 C-02 循环泵芯。柜架与检修架承托，泵顶有三耳旋锁接口。随身件在维修位入架，换芯提交后旧芯提离、新芯对槽压入并旋转 30°，旧件落架。复测后恢复主冷却。采购、领用和安装沿用原账目与守卫。

普通 Shipping 720p、1080p 各七帧，另开进程一帧；启明出港医疗货，购买 120 CR、领用与安装各一笔 0 CR，余额 3980。原位拒写、重试、重复输入与修复档重进均核对。测试用独立档和程序内指令，未访问个人存档。原图与回执在 Automation/Evidence/PumpCore737/，可编辑模型为 C02-service.blend。'''+status+'\n'
    for doc in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        insert_before(doc,'## MAIN736 · 红隼驾驶舱地板导轨与门脚端座',block,
                      identity='## MAIN737 · 红隼冷链泵芯的存放、拆装与复测')


if __name__=='__main__':
    main()
