"""Close the sole extra panel version with the actual ordinary-client evidence."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,A,E,read,write,ref,sha
sys.path.insert(0,str(L/'Tools/Workflow'))
import shared_markdown as md
import handoff

O=E/'normal-r7';P=A/'ART-K01-01-exterior-refinement-v1/candidate-large-panels-p2'
assert read(O/'acceptance-verified.json')['passed'] and read(O/'installed.json')['installed']
desktop=read(E/'desktop-installation-r7.json');assert desktop['revision']=='r7'
receipt=L/'Docs/ArtContracts/ART-K01-01-large-panels-main577-review.json'
r=read(receipt)
r.update(status='Accepted after engineering winding correction; desktop MAIN577 r7 published',
    decision='Only the corrected private mesh is accepted; original author FBX still has E577-02.',
    gpuVerified=True,installed=True,visual=ref(E/'visual-observations-panels.json'),
    originals=ref(E/'originals-panels-for-claude.json'),release=ref(E/'desktop-installation-r7.json'),
    integration=read(E/'production-panels-install.json'),
    authorNext='此局部一版额度已结束；保持冻结，不重渲、重包或继续深化。E577-02由工程副本修正。',
    allowedNext='No additional version of this local panel task. Keep the original author package frozen; engineering correction and native evidence are separate.')
write(receipt,r)
handoff.record(P,sha(P/'SHA256SUMS.txt'),receipt=receipt)
prompt='''请读 ArtRequests N577-18 与 ART-K01-01-large-panels-main577-review.json。用户额外批准的一版大块面已完成，工程修正版在普通720/1080整船前后对照通过，桌面MAIN577 r7已发布。

candidate-large-panels-p2（de737cda）保持冻结，不重渲、不重包、不再继续本局部。原FBX有283个收边面绕序及法线反向，明细见Surface577/large-panels/winding-failure.json；工程副本5b48a588仅修角点次序/法线与UV切线关联，造型、顶点位置、五槽和贴图未变。以后新的实际制作中，收边的绕序应与原源面比较，不要拿已反向的裁切多边形作自身基准。

实拍与SHA只读引用Surface577/originals-panels-for-claude.json。收益只限右舷型号上方两块板面的宽收边，不宣称整船质感完成。旧面位置精确保持，但法线/UV有12位小数舍入，不能再称位相同。作者包的三个标记保持false；工程回执单列修正版的原生/普通客户端/安装状态。本轮无作者返修，也不追加第二版或为了保持忙碌另出样板。
'''
write(E/'claude-panels-close.json',dict(prompt=prompt,review=ref(receipt),noNewArtTask=True))
(E/'claude-panels-close.txt').write_bytes(prompt.encode('utf8'))
block=f'''MAIN577 工程补充 N577-18：用户批准的额外一版红隼大块面已收口。工程修正版5b48a588在普通Shipping MAIN577 r7（{desktop['executableSha256'][:8]}）720/1080两机位前后8张原图通过：型号上方宽收边与内凹在正常整船视距可辨，未见新增露缝、反向黑面或串色，前后机位/曝光/材料/会话/NoCollision一致。收益只限该局部；整船大片平色、动力肩旧折面与母岩限制仍在，整体六方向目标未完成。

一件私有网格已安装至Inspection577/K01LargePanels，旧Exterior417网格与五个材质全部保留；运行时只替换此visual路径与三角计数。桌面稳定程序已更新r7，快捷方式SHA及原存档参数保持，个人档未访问；两档客户端均已退出。回执large-panels-main577-review、原图索引Surface577/originals-panels-for-claude.json、发布/回退desktop-installation-r7与production-panels-install。30帧稳定采样未见明显新增开销，不称完整性能验收。

原candidate-large-panels-p2仍有E577-02但冻结不改；工程修正单独留证，作者无返修/重渲/重包或额外造型版本。N577-17玻璃诊断未随版接入。给Claude收口提示词Surface577/claude-panels-close.txt；下一制作域尚未签发，不为保持忙碌追加重复样板。只复用了未受影响r6验收，没有重跑货运/存档/航路全回归。Unity与所有冻结包保持。
'''
current='**当前有效状态（N577-18，2026-11-16）**：桌面MAIN577 r7已更新：右舷前壳两块宽收边在两档正常整船实拍可辨；原283个反向收边面由工程包外修正，冻结包不改、不重出。旧设备接合、泊位铺板和基座保持；玻璃反射与旧母岩失败候选不接入。收益为局部改善，整体六方向目标未完成。下方旧记录按时序保留。'
for p in (L/'Docs/ArtRequests.md',A.parents[1]/'docs/并行开发.md'):
    md.insert_before(p,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',block,identity='MAIN577 工程补充 N577-18：')
    raw=p.read_bytes();s=raw.decode('utf8');old=next(x for x in s.splitlines() if x.startswith('**当前有效状态（N577-17'))
    assert s.count(old)==1;md.atomic_write(p,md.crlf(s.replace(old,current,1)),expected=raw)
p=L/'Docs/美术资源与优化清单.md';raw=p.read_bytes();s=raw.decode('utf8')
old=next(x for x in s.splitlines() if x.startswith('| 2 | 红隼正常游玩'))
new='| 2 | 红隼正常游玩可见硬表面及材料层次 | 原4cm两试停止；额外批准12cm的一版大块面，经工程修正283面绕序后原生/普通720和1080整船8图通过，桌面r7。两块上部宽收边有局部收益，周界/轮廓/内饰/标识保持；此局部收口，不继续精修，整船材料层次仍未完成 |'
s=s.replace(old,new,1)
old=next(x for x in s.splitlines() if x.startswith('| 4 | 光照/反射'))
new=old.replace('完整材料/正常观感目标未完成','N577-17玻璃前层反射720独立对照整船收益小、驾驶座模糊反光更差，停止不装且不补1080重复；完整材料/正常观感目标未完成')
s=s.replace(old,new,1);md.atomic_write(p,md.crlf(s),expected=raw)
print('N577-18 recorded; r7 published; author local task closed, overall goal remains active.')
