"""Record the directly inspected isolated P10 views, preserving failed attempts."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Plume476/r3'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import shared_markdown as md
images=[]
for height in (720,1080):
    folder=E/f'shipping/{height}';r=read(folder/'status.json')
    assert r['passed'] and r['pid'] is None and r['testOnly'] and r['nativeWindows']==0
    assert r['sha256']=='a9c4bf704672130a296dd0e78a275b7f1789e1c06d86753ffa8b4b1679fa3c75'
    for name,digest in read(folder/'originals.json').items():
        p=folder/name;assert sha(p)==digest
        images.append(dict(height=height,state=p.stem,path=str(p),sha256=digest))
assert len(images)==6
review=dict(task='MAIN478',passed=True,directlyInspected=True,testOnly=True,ordinaryClient=False,
    installed=False,sha256=r['sha256'],images=images,
    scope='Actual Shipping berth lighting, fixed stationary output 0/1; no ordinary flown voyage.',
    findings=['Both outlets attach and point aft at 720p and 1080p; zero output hides the effect.',
              'No new hull intersection or floating gap observed; shared hull material is not made emissive.',
              'Bright white cores inherit the existing GP008 material; this is fit acceptance, not a new art style.'],
    priorAttempts=[dict(path=str(E.parent/'shipping/720'),result='Failed lazy visual initialization; no visual approval.'),
                   dict(path=str(E.parent/'r2/shipping/720'),result='Structural checks passed but berth wall occluded camera; visual failure retained.')],
    remaining=['Ordinary client actual navigation output and pause behavior, then desktop publication.'])
write(E/'visual-review.json',review)
write(E/'originals-for-claude.json',dict(task='MAIN478',testOnly=True,ordinaryClient=False,sha256=r['sha256'],images=images))
write(L/'Docs/ArtContracts/ART-SHIP-C03-plume-fit-main478-review.json',dict(
    task='MAIN478',package='candidate-p10-plume-fit',packageSHA256SUMS='c5c52ee898be0deaaa22b8b70ad8097509e28c7c68a6f65105b7d4e8d9c29a18',
    decision='Isolated appearance accepted; no author correction or repack.',
    nativeReview='Docs/ArtContracts/ART-SHIP-C03-plume-fit-main475-review.json',
    visualReview=dict(path=str(E/'visual-review.json'),sha256=sha(E/'visual-review.json')),
    integration=dict(sourceOverlay='Tools/Plume475/overlay.json',assetChanges=False,ordinaryFlightPending=True),
    authorPackageFlagsUnchanged=True,installed=False))
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    raw=p.read_text('utf-8-sig');start='## MAIN478 · 恢复MAIN474普通客户端实拍与发布（Codex，2026-11-12）';end='## MAIN477 · MAIN474同源编辑器模块已准备（Codex，2026-11-12）'
    block=raw[raw.index(start):raw.index(end)]
    paragraphs=block.strip().split('\n\n')
    paragraphs[-1]='P10 隔离实拍现已完成两档各3图，双喷口贴合、方向与关闭态通过，未修改共享船壳发光。首轮懒初始化缺失、r2机位被泊位墙遮挡的失败证据保留；r3用真实相机碰撞收臂后完成，未藏墙或改灯。回执 ART-SHIP-C03-plume-fit-main478-review.json，原图 Plume476/r3/originals-for-claude.json。仅为真实泊位光照下固定出力隔离验收，普通航行接入与发布接着做；无作者返修、重渲或重包，P7/P8另待验、P9只留档。'
    md.replace_section(p,start,end,'\n\n'.join(paragraphs)+'\n\n')
print('MAIN478 isolated visual evidence recorded; author packages untouched.')
