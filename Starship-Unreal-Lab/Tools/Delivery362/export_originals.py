"""Export only measured, hash-verified MAIN362 Shipping originals for Claude."""
from pathlib import Path
import hashlib
import json

LAB = Path(__file__).resolve().parents[2]
OUT = LAB/'Automation/Evidence/Delivery362'
read = lambda p: json.loads(p.read_text('utf-8-sig'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    exe_sha = read(OUT/'normal-r3/plan.json')['normalExecutableSHA']
    images = {}
    for height in (720,1080):
        images[str(height)] = {}
        for folder in (OUT/f'shipping/{height}', OUT/f'supplement-r3/{height}/br3', OUT/f'supplement-r3/{height}/br4'):
            status = read(folder/'status.json')
            assert status['passed'] and status['pid'] is None and status['sha256']==exe_sha
            assert not status['osInput'] and not status['nativeWindows'] and not status['personalSaveAccessed']
            for name,digest in read(folder/'originals.json').items():
                p = folder/name
                assert sha(p)==digest and p.suffix=='.png'
                assert p.stem not in images[str(height)]
                images[str(height)][p.stem] = dict(path=str(p),sha256=digest)
    mapping = {
        's8-done':'relay-empty-ready','hv-settled':'hv-settled',
        'b4-arrive':'dv-arrive','b4-save-failed':'dv-deliver-failed',
        'b4-unloading':'dv-unloading-why','b4-offbay':'dv-in-transit',
        'b4-first':'dv-first-received','b4-returning':'dv-returning-why',
        'b4-done':'dv-unloaded','b4-yard':'dv-f2-yard','b4-ledger':'dv-ledger',
        'b4-bill':'dv-receipt','b4-history':'dv-history','b4-reopened':'dv-reopened'}
    assert all(stem in images[str(h)] for stem in mapping.values() for h in (720,1080))
    data = dict(task='MAIN362', version=362, normalExecutableSHA=exe_sha,
        actualShipping=True, offscreen=True, manualDriving=False, syntheticSaves=True,
        acceleratedSimulation=True, sourceImagesUnedited=True, images=images,
        replacementMap=mapping,
        notes=[
            'hv-settled 是 BR-003 合作社收成回运，余额4871；不是 BR-004 作业页。',
            's8-done 是远望清仓后空舱已归位，不是下一单12U已装好。',
            'BR-004 交付实收1130，余额6073；归位与退出重进不新增结算。',
            '首车入库帧没有按C；其还要卸4U的拒绝原因来自同一DepartureCause规则，不冒称本帧按键实测。',
            'b4-bill 使用原生展开结算单；b4-reopened 为同一游戏二进制第二进程的首屏。',
            '图中文字、数字和仪表不允许重绘修改；需要时按同分辨率SHA引用。',
            '作者包验证标记不改；这些是游戏工程的实际Shipping证据。'])
    dst=OUT/'originals-for-claude.json'
    dst.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf-8')
    print(json.dumps(dict(path=str(dst),files=sum(map(len,images.values())),sha256=sha(dst)),ensure_ascii=False))

if __name__=='__main__':main()
