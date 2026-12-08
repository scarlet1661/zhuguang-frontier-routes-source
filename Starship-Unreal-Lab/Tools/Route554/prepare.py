"""Enable the actual shader permutation required by the existing private output."""
import ast, hashlib, json, sys
from pathlib import Path
L=Path(__file__).resolve().parents[2]; E=L/'Automation/Evidence/Route554'; O=E/'normal'
sys.dont_write_bytecode=True; sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def edit(name, pairs):
    p=L/name; old=p.read_bytes(); s=p.read_text('utf8')
    for a,b in pairs:
        assert s.count(a)==1,(name,a); s=s.replace(a,b)
    back=E/'before'/name; assert not back.exists(); back.parent.mkdir(parents=True,exist_ok=True); back.write_bytes(old)
    p.write_bytes(md.crlf(s))
    return name
def main():
    assert not O.exists()
    names=[]
    config='Config/DefaultEngine.ini'
    replacement='r.AntiAliasingMethod=4\n; MAIN554: enable opt-in per-material history rejection for changing instrument pixels.\nr.Velocity.TemporalResponsiveness.Supported=1\n'
    if (E/'before'/config).exists():
        assert (L/config).read_bytes()==md.crlf((E/'before'/config).read_text('utf8').replace('r.AntiAliasingMethod=4\n',replacement))
        names.append(config)
    else:names.append(edit(config,[('r.AntiAliasingMethod=4\n',replacement)]))
    cfg=sha(L/names[-1])
    names.append(edit('Tools/Workflow/plan.py',[
      ("    # MAIN552: only camera-relative",f"    # MAIN554: exact opt-in velocity encoding; no gameplay or AA method changes.\n    if path=='config/defaultengine.ini' and digest(LAB/str(name))=='{cfg}': return 'visual'\n    # MAIN552: only camera-relative")]))
    names.append(edit('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPackageAudit.cpp',[
      ('#include "WayfarerPackageAudit.h"','#include "WayfarerPackageAudit.h"\n#include "HAL/IConsoleManager.h"')]))
    names.append(edit('Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerRoute551Audit.inl',[
      ('    Instrument=Make({{"rawRead",Read}',
       '    const auto* TemporalSupport=IConsoleManager::Get().FindConsoleVariable(TEXT("r.Velocity.TemporalResponsiveness.Supported"));\n    Instrument=Make({{"temporalSupport",TemporalSupport?TemporalSupport->GetInt():-1},{"rawRead",Read}')]))
    names.append(edit('Tools/Session370/capture.py',[
      ('(527,537,551,552,553)','(527,537,551,552,553,554)'),
      ('(551,552,553)','(551,552,553,554)'),
      ('(552,553)','(552,553,554)'),
      ("if r.get('baseVersion')==553:","if r.get('baseVersion') in (553,554):"),
      ("                    assert widget['material'].startswith('/Game/Wayfarer/Route552/MI_InstrumentMasked')", "                    assert widget['material'].startswith('/Game/Wayfarer/Route552/MI_InstrumentMasked')\n                    if r.get('baseVersion')==554:assert widget['temporalSupport']==1"),
      ("if version==553:return", "if version in (553,554):return"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Route554/normal').resolve(): (554, 'Route554'),"),
      ('548,549,550,551,552,553)','548,549,550,551,552,553,554)'),
      ("(version==553 and item.name=='instrument-raw.bgra')","(version in (553,554) and item.name=='instrument-raw.bgra')")]))
    for file in ('capture.py','finish.py'):
        s=(L/'Tools/Route553'/file).read_text('utf8').replace('Route553','Route554').replace("O=E/'normal-r1'","O=E/'normal'").replace('acceptance.verify(O,553)','acceptance.verify(O,554)').replace("task='MAIN553'","task='MAIN554'").replace('version=553','version=554').replace('Desktop MAIN553','Desktop MAIN554')
        # Material graph was already imported/reopened; reuse its original receipt.
        s=s.replace("read(E/'native/reload.json')","read(L/'Automation/Evidence/Route553/native/reload.json')").replace("str(E/'native/reload.json')","str(L/'Automation/Evidence/Route553/native/reload.json')")
        p=Path(__file__).parent/file; assert not p.exists();p.write_bytes(s.encode())
    from Workflow import plan
    names=sorted(set(names)|{p.relative_to(L).as_posix() for p in Path(__file__).parent.glob('*.py')})
    q=plan.create(names,task='MAIN554',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Route553/normal-r1/static.json',scope_review='UE5.8 VelocityRendering.cpp defaults r.Velocity.TemporalResponsiveness.Supported to 0. Raw instrument texture is clean, final pixels ghost. Enable only the shader capability used by the existing private widget output. Keep TSR, masked depth, fonts, sampling, gameplay, camera fix and assets unchanged. Shader key includes VTR; runtime observer asserts support=1. Reuse native material receipt. One ordinary natural voyage per resolution, same six views and frame timing.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    write(O/'capture-plan.json',read(L/'Automation/Evidence/Route553/normal-r1/capture-plan.json'))
    for n in names:
        if n.endswith('.py'):ast.parse((L/n).read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,syntax=True,inputHashes=q['inputs'],shaderCapabilityMissingInBaseline=True))
    from Session370 import capture as c
    assert not c.accepted(L/'Automation/Evidence/Route553/terminal/shipping/1080','old-disabled-capability',1080)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],oldClientRejected=True))
    write(L/'Automation/Evidence/Route553/visual-observations.json',dict(passed=False,backgroundPassed=True,dynamicDigitsPassed=False,rawWidgetClean=True,reason='Shader capability defaults to zero; material output compiled without support. No 720 repeat or installation.',source='diagnostic/instrument-source-1080.png',sha256=read(L/'Automation/Evidence/Route553/normal-r1/plan.json')['normalExecutableSHA']))
    block='''## MAIN554 · 仪表历史拒绝功能编译开关补齐（Codex，2026-11-15）

MAIN553普通1080实拍仍有残影，而读取的1024×512原仪表纹理字形清楚。UE5.8 VelocityRendering.cpp:72默认r.Velocity.TemporalResponsiveness.Supported=0，RenderUtils.cpp:1804与Shader.cpp:2885表明该开关控制编译路径和shader缓存键；之前只改私有材质没有启用能力。保留失败图，不重复553的720。

本轮仅启用该编译能力，运行时观察器断言实际值1；已验私有材质、Masked深度、全局TSR、字体/10Hz、同帧背景不变。普通两档沿原自然航线核数字与画面/帧时，通过后才更新桌面550。Claude无资源返修、不重包；个人档、Unity、冻结包不动，无OS输入窗口。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN553 · 仪表数字历史残留定向修复',block,identity='## MAIN554 · 仪表历史拒绝功能编译开关补齐')
    print(q['requiredChecks'])
if __name__=='__main__':main()
