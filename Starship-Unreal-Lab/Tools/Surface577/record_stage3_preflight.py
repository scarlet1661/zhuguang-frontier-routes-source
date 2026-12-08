"""Record the minimal stage-three integration path; do not change runtime code."""
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Surface577'
sys.path[:0]=[str(L/'Tools'),str(L/'Tools/Workflow')]
from Workflow import shared_markdown as md
read=lambda p:json.loads(p.read_bytes())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, value):
    assert not p.exists(),p
    p.write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())


contract=L/'Docs/ArtContracts/ART-WORLD-14-pad-supports-main577.json'
c=read(contract)
for source in c['sources']:
    assert sha(Path(source['path']))==source['sha256'],source['path']
code=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterArt.cpp'
s=code.read_text('utf8')
assert 'Record.Collision=ECollisionEnabled::QueryOnly' in s
assert 'P.Mesh->GetBodySetup()->CollisionTraceFlag!=CTF_UseComplexAsSimple' in s
assert 'C->SetCollisionEnabled(ECollisionEnabled::NoCollision)' in s
write(E/'pad-integration-preflight.json',dict(task='MAIN577-stage3',contractSHA=sha(contract),
    source=dict(path=str(code),sha256=sha(code)),
    currentBehaviour='All ordinary outer-assembly rows require query collision and become QueryOnly when their site is enabled. Simply adding support rows would change collision despite the author NoCollision recommendation.',
    chosenPath='Once a candidate is visually admissible, use an explicit narrowly scoped visual-only case for its two belt_mine support IDs. Keep default row validation/query and all existing IDs unchanged. Do not add a general collision override or second scene loader.',
    requiredNewChecks=['Native source-to-engine axis/bounds/material and reopen.',
        'Both new components remain NoCollision before/after site activation; original pad/equipment/mother query stays unchanged.',
        'Intentional top/rock contact versus unintended overlap and protected approach volumes.',
        'One normal approach pair at 720/1080. Reuse unchanged berth evidence if supports are hidden; no cargo/replay/ship regression expansion.'],
    candidateExists=False,runtimeChanged=False,unrealVerified=False,gpuVerified=False))
canonical=E/'desktop-installation.json'
write(canonical,read(E/'desktop-installation-r2.json'))
block='''MAIN577 第三阶段接口预检：ART-WORLD-14-pad-supports-main577.json（3f1fbd8a）已在磁盘，作者可开工。两侧范围X[-65,65]m、Y[-59,-47]m或[47,59]m、Z[-6.5,-2.15]m；顶面只允许列明0.1cm接触，底面按旧母岩实面接合。162个有限竖向采样间隙3.28–3.85m，不充当连续座合/净空验收。主项最多2网格/2实例/2000三角、只复用MineFrame；完整场景正常进近先判可见性，无收益即停。

原装配加载器会把新增行变成QueryOnly，所以不能只加数据行就宣称NoCollision。待候选后仅为这两个明确ID做显示层分支，旧默认query不变；不新增通用碰撞开关或重复加载器。当前只写预检，没有新运行时代码、原生导入或实拍。备用为000装载门架/004矿料储存区的原图尺度核对，无确证问题即停。对照与接入要求见Surface577/pad-integration-preflight.json；当前桌面MAIN577 r2已发布，红隼与母岩失败候选不在发布内。
'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',block,identity='MAIN577 第三阶段接口预检：')
print('Stage-three NoCollision admission gap recorded; canonical desktop receipt ready for version index.')
