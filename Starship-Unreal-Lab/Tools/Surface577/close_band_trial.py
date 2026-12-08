"""Reject the one bounded band correction; restore only its staged source edits."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
from diagnose import L,E,read,write,sha,ref
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
from check_band_frames import metrics
O=E/'normal-r11';B=E/'rock-band-fix'
receipt=read(O/'client720.json')
assert receipt['passed'] and receipt['pid'] is None and receipt['normalEntry']
out=Path(receipt['output']);p=read(out/'phase-108.json')['presentationMetrics'];metrics(p)
images=[dict(height=720,state=s['file'].removesuffix('.png'),**ref(out/s['file'])) for s in p['samples']]
review=dict(task='MAIN577 engineering rock-band correction',
    sourceCheck=ref(B/'source-review.json'),nativeCheck=ref(B/'native-verification.json'),
    ordinaryReceipt=ref(O/'client720.json'),ordinaryExecutableSHA256=receipt['sha256'],
    actualClientFlowPassed=True,directlyInspected=True,images=images,
    visualAccepted=False,installed=False,authorPackagesChanged=False,
    decision='Rejected at 720p; do not capture 1080 or install.',
    observations=['Regular brush bands reduced, but the surface still reads as a smooth mass.',
                  'Thin, similarly scaled diagonal incisions are spread across the visible face; the change does not establish convincing rock fracture hierarchy.',
                  'At berth the main difference is scattered line marks on the distant wall; insufficient benefit for replacement.'],
    unchanged=['Original outline and protected platform/contact geometry','Mean albedo, N, AO and metallic','Lighting/exposure and paired camera/session'],
    failure=ref(E/'terminal-r11/wrong-seed-720/status.json'),
    captureCorrection='Wrong inherited stern fixture replaced with the established outer_hub route fixture. Same executable and cook reused.',
    remaining='A new material-authoring approach needs a new bounded stage; do not cycle coefficients or reopen stopped author packages.')
write(B/'final-review.json',review)
write(E/'originals-rock-band-for-claude.json',dict(task='MAIN577',ordinaryClient=True,syntheticSave=True,
    sha256=receipt['sha256'],images=images,visualAccepted=False,review=str(B/'final-review.json')))
integration=read(B/'integration.json');restored=[]
archive=B/'rejected-runtime'
for item in integration['files']:
    target=L/item['path'];assert sha(target)==item['afterSHA256'],('Concurrent edit',target)
    if item['backup']:
        backup=Path(item['backup']);assert sha(backup)==item['beforeSHA256']
        target.write_bytes(backup.read_bytes())
    else:
        assert target.resolve().is_relative_to((L/'Plugins/WayfarerRuntime').resolve()) and not target.is_symlink()
        archive.mkdir(exist_ok=True);(archive/target.name).write_bytes(target.read_bytes());target.unlink()
    restored.append(item['path'])
validator=L/'Tools/Workflow/acceptance.py';v=validator.read_text('utf8')
changed="    allowed={'Tools/Session370/capture.py','Tools/Sun431/capture.py','Tools/Outer429/capture.py',\n             'Tools/Surface577/capture_r11.py'}"
original="    allowed={'Tools/Session370/capture.py','Tools/Sun431/capture.py','Tools/Outer429/capture.py'}"
assert v.count(changed)==1
validator.write_bytes(v.replace(changed,original).encode())
desktop=read(E/'desktop-installation-r10.json')
assert sha(Path(desktop['executable']))==desktop['executableSha256']
assert all(sha(Path(x['path']))==x['sha256'] for x in desktop['links'])
assembly=L/'Content/World428/Data/assembly.json'
assert sha(assembly)==read(E/'normal-r10/packaged-world/review.json')['expected']['sha256']
write(B/'rollback.json',dict(passed=True,restoredSourceFiles=restored,desktopRetained='MAIN577 r10',
    desktop=ref(E/'desktop-installation-r10.json'),productionAssembly=ref(assembly),
    productionAssetsChanged=False,personalSaveAccessed=False,authorPackagesChanged=False,
    isolatedCandidateRetained=True))
review['rollback']=ref(B/'rollback.json');write(B/'final-review.json',review)
current='**当前有效状态（N577-27，2026-11-16）**：桌面MAIN577 r10保持。12cm上部板面、尾部材料和既有支座已安装。母岩去条带工程副本原生/普通720完成，规律刷纹减轻但仍像光滑体加细刻线，收益不足，停止不装、不补1080；本轮临时源码已精确回退。后续需新的材质制作方式与阶段边界，正在征求用户选择；不重开旧作者包。整体质感目标未完成。下方旧记录按时序保留。'
block='''MAIN577 工程补充 N577-27：基于平法线单输入诊断，在工程独立目录只去掉P2生成器底色与粗糙度中的全域正弦条带；平均线性底色保持，N/AO/金属逐字节不变，粗糙度最多4/255变化。四私有资产隔离导入/重开通过，几何/槽位/碰撞复用P2已验原生数组，未重导FBX。普通r11真实北辰→砾环与近进近/靠泊720四张原图通过流程和同位检查，但目视仍为光滑体加均匀细刻线，不能称可信岩石，拒绝安装并停止本次修正，不追加1080或其它系数尝试。

首轮继承了船体样段的haven演练档，入口守卫正确拒绝；保留失败，换回原母岩outer_hub合成档，复用同一EXE/cook完成；临时捕获复用校验通过拒绝错误源码/未批准输入的反例，未重封包。本轮运行源码/封包临时挂接全部按前SHA恢复，正式资产、装配108项、桌面r10和快捷方式SHA保持，个人档/Unity/冻结包不动。原图索引Surface577/originals-rock-band-for-claude.json；工程结果rock-band-fix/final-review.json及rollback.json。客户端均退出，无窗口/OS输入。

母岩旧两试和本次工程最小修正均已停止。已向用户询问是否另开真实岩石参考驱动的材质阶段（保轮廓/台地/碰撞/灯光，最多两版）；在选择前不派第三次旧任务、不重包、不虚报整体完成。Claude无需返修或重复渲染旧包。
'''
for doc in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    raw=doc.read_bytes();lines=raw.decode('utf8').splitlines()
    old=next(x for x in lines[:8] if x.startswith('**当前有效状态'))
    assert raw.count(old.encode())==1
    md.atomic_write(doc,raw.replace(old.encode(),current.encode(),1),expected=raw)
    md.insert_before(doc,'## MAIN576 · 砾环大型母岩已验收并更新桌面（Codex，2026-11-15）',block,identity='MAIN577 工程补充 N577-27：')
doc=L/'Docs/美术资源与优化清单.md';raw=doc.read_bytes()
old='N577-25单输入平法线720诊断后刷纹仍在，底色周期带需重新设计，不能只调Normal强度'
new='N577-25平法线诊断后，N577-27仅去底色/粗糙度周期带的工程副本也已普通720拒装；仍像光滑体加细刻线，不补1080、不继续系数微调；新材质阶段待用户选择'
assert raw.count(old.encode())==1
md.atomic_write(doc,raw.replace(old.encode(),new.encode(),1),expected=raw)
print('720 visual rejection recorded; trial source hooks restored; production/desktop r10 unchanged.')
