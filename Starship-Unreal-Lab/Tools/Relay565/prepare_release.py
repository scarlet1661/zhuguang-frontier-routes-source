"""Stage reviewed mine visuals; retain every original query component."""
import ast, hashlib, importlib, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
T = Path(__file__).parent
N = L / 'Automation/Evidence/Relay565'
E = L / 'Automation/Evidence/Relay567'
O = E / 'normal'
H = L / 'Automation/Work/Release382Assets'
S = L / 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0, str(L / 'Tools'))
from Workflow import plan, shared_markdown as md

def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p, v):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes((json.dumps(v, ensure_ascii=False, indent=2) + '\n').encode())
def replace(s, a, b):
    assert s.count(a) == 1, a
    return s.replace(a, b, 1)

def main():
    assert not (E / 'source-integration.json').exists()
    assert all(read(N / n)['passed'] for n in ('native-verification.json',))
    native = read(N / 'native-combined-r1/assets.json')
    assert native['passed'] and native['importedAndReopened'] and len(native['assets']) == 12
    changes = {}
    for n, h in native['assets'].items():
        assert not (L / n).exists() and sha(H / n) == h
        changes[L / n] = (H / n).read_bytes()
    runtime = (T/'runtime.inl').read_text('utf8')
    p = S / 'WayfarerOuterArt.cpp'
    text = p.read_text('utf8'); assert 'ConfigureRelaySurfaces565' not in text
    text=replace(text, 'if(Record.Component.Get()==RelayDamagedArray){Record.Visible=!Online;Record.Hidden=Online;}',
        'if(Record.Component.Get()==RelayDamagedArray){Record.Visible=!RelayDamagedSkin&&!Online;Record.Hidden=RelayDamagedSkin||Online;}\n        if(Record.Component.Get()==RelayDamagedSkin){Record.Visible=!Online;Record.Hidden=Online;}')
    text=replace(text, 'const bool Valid=Configured&&Visible(RelayDamagedArray)==(Here&&!RelayOnline)',
        'auto* DamagedVisual=RelayDamagedSkin?RelayDamagedSkin.Get():RelayDamagedArray.Get();\n    const bool Valid=Configured&&(!RelayDamagedSkin||!Visible(RelayDamagedArray))&&Visible(DamagedVisual)==(Here&&!RelayOnline)')
    text=replace(text, '{"originalVisible",Visible(RelayDamagedArray)}','{"originalVisible",Visible(DamagedVisual)}')
    changes[p] = (text + '\n' + runtime).encode()
    changes[T / 'runtime.inl'] = runtime.encode()
    p = S.parent / 'Public/WayfarerWorld.h'
    text = replace(p.read_text('utf8'), '    bool ConfigureMineWorksite563();',
                   '    bool ConfigureMineWorksite563();\n    bool ConfigureRelaySurfaces565();')
    text = replace(text, '    bool MineWorksite563Ready=false;',
                   '    bool MineWorksite563Ready=false;\n    bool RelaySurfaces565Ready=false;\n    UPROPERTY() TObjectPtr<UStaticMeshComponent> RelayDamagedSkin;')
    changes[p] = text.encode()
    p = S / 'WayfarerGameRuntime.cpp'
    lines = p.read_text('utf8').splitlines()
    at = next(i for i,x in enumerate(lines) if 'if(!Stations->ConfigureMineWorksite563())' in x)
    lines.insert(at+1, '    if(!Stations->ConfigureRelaySurfaces565()){StartupError=TEXT("寂静中继资源不完整，请修复游戏文件后重试。");Game.Reset();return false;}')
    changes[p] = ('\n'.join(lines)+'\n').encode()

    changes[S/'WayfarerRelay567Audit.inl']=(T/'observer.inl').read_bytes()
    changes[S/'WayfarerOuterRouteAudit.inl']=(L/'Tools/OuterRoute/observer.inl').read_bytes()
    p = S / 'WayfarerPackageAudit.cpp'
    text = replace(p.read_text('utf8'), '#include "WayfarerOuter564Audit.inl"',
                   '#include "WayfarerOuter564Audit.inl"\n#include "WayfarerRelay567Audit.inl"\n#include "WayfarerOuterRouteAudit.inl"')
    a = '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerOuter564")))'
    text = replace(text, a,
        '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerOuterRoute"))){if(auto Result=OuterRoute(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary outer-region natural route"),B(Result,"passed"));Finish(R);}return;}\n    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerRelay567"))){if(auto Result=Relay567(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary relay damaged and restored comparison"),B(Result,"passed"));Finish(R);}return;}\n'+a)
    changes[p] = text.encode()

    p = L / 'Tools/UI298/release.py'
    a = '    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
    text = replace(p.read_text('utf8'), a, '''    if version>=567:
        mine=read(E/'Relay565/native-combined-r1/assets.json')
        assert mine['passed'] and mine['importedAndReopened'] and len(mine['assets'])==12
        for name,digest in mine['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','Finish565') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()

'''+a)
    changes[p] = text.encode()
    p = L / 'Tools/Session370/capture.py'
    text = p.read_text('utf8')
    for a,b in [
        ('def campaign_flags(version):', "def campaign_flags(version):\n    if version==567:return ['-WayfarerRelay567']"),
        ('        normal_roots = {', "        normal_roots = {\n            (LAB/'Automation/Evidence/Relay567/normal').resolve(): (567, 'Relay567'),"),
        ('555,558,560,562,564,566) else', '555,558,560,562,564,566,567) else'),
        ('529,558,560,562,564,566) else', '529,558,560,562,564,566,567) else'),
        ("        elif phase==108 and r.get('baseVersion')==564:", '''        elif phase==108 and r.get('baseVersion')==567 and p.get('naturalTime'):
            assert p['normalEntry'] and p['arrived'] and p['route']==['outer_hub','belt_mine','silent_relay','outer_hub']
            assert len(p['samples'])==6 and p['elapsedSimulationSeconds']<=310
            assert all(x['relay']['passed'] for x in p['samples'])
            previous=None
        elif phase==108 and r.get('baseVersion')==567:
            assert p['onlineReached']
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored'] and p['changedParts']==8
            assert len(p['parts'])==8 and all(x['noCollision'] for x in p['parts']) and len(p['samples'])==6
            for i in (0,2,4):
                before,after=p['samples'][i:i+2];assert not before['after'] and after['after']
                for k in ('camera','rotation','fov','exposure','state','station','outer','lighting','relay'):assert before[k]==after[k],k
            previous=None
        elif phase==108 and r.get('baseVersion')==564:''')]:
        text = replace(text, a,b)
    text=replace(text, "        if normal_version in (494,497,498,499,501,502,504): expected_terminal=", "        if normal_version==567 and SHOTS.get(108,[None])[0]=='mine-approach': expected_terminal='terminal-route'\n        if normal_version in (494,497,498,499,501,502,504): expected_terminal=")
    text=replace(text, "        frame_cap = 10 if version in", "        frame_cap = 10 if OUT.name!='terminal-route' and version in")
    changes[p] = text.encode()
    p = L / 'Tools/Workflow/plan.py'
    hashes = {n.lower():h for n,h in native['assets'].items()}
    for p2,b in changes.items():
        if p2.suffix in ('.cpp','.h','.inl'): hashes[p2.relative_to(L).as_posix().lower()] = hashlib.sha256(b).hexdigest()
    a = '    # MAIN564: reviewed'
    text = replace(p.read_text('utf8'), a, '    # MAIN567: private mine skins; original query colliders retained.\n    relay567='+repr(hashes)+
        "\n    if path in relay567 and (LAB/str(name)).is_file() and digest(LAB/str(name))==relay567[path]: return 'visual'\n"+a)
    changes[p] = text.encode()
    for name in ('capture.py','finish.py'):
        text = (L/'Tools/Outer561'/name).read_text('utf8')
        for a,b in [('Outer564','Relay567'),('MAIN564','MAIN567'),('== 10','== 8'),
                    ('acceptance.verify(O, 564)','acceptance.verify(O, 567)'),('version=564','version=567'),
                    ('Automation/Evidence/Station562/desktop-installation.json','Automation/Evidence/Mine566/desktop-installation.json'),
                    ('10 north-hub exterior visual instances','8 mine equipment and cut-face visual instances'),
                    ('Automation/Evidence/Station434/native/20261110-182604-788321/station-start.json',
                     'Automation/Evidence/Relay435/native/20261110-190919-990478/before-install.json')]:
            text = text.replace(a,b)
        text=text.replace("('arrival','berth','overview')", "('deck-damaged','berth-damaged','berth-restored')")
        text=text.replace("('arrival', 'berth', 'overview')", "('deck-damaged', 'berth-damaged', 'berth-restored')")
        text=text.replace('8 mine equipment and cut-face visual instances','8 relay visual states, seven original colliders; existing Online transition')
        changes[T/name] = text.encode()
    rows = []
    for p,b in changes.items():
        if p.suffix == '.py': ast.parse(b)
        raw = p.read_bytes() if p.exists() else None
        if raw is not None:
            back=E/'before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(raw)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if raw is not None else None))
    for row in rows:
        p=L/row['path']; assert (sha(p) if p.exists() else None)==row['beforeSHA256']
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(files=rows,installed=False,originalCollidersRetained=True,otherSitesUnchanged=True))
    importlib.reload(plan)
    paths=[x['path'] for x in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()]
    q=plan.create(paths,task='MAIN567',publish=True,impacts=['visual'],surfaces=3,baseline='Automation/Evidence/Mine566/normal/static.json',
        scope_review='Five independently reviewed meshes, three reused textures and four private MI, eight relay visual states. Preserve seven original query components; destroyed/restored visibility uses existing Online. Native triangle positions/UV/normals/material ownership verified. Three fixed pairs per resolution; existing restore/arrival only in synthetic fixture. One separate natural-time North-Mine-Relay-North route observes existing presentation; no gameplay or save format change.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    states=[v+'-'+p for v in ('deck-damaged','berth-damaged','berth-restored') for p in ('before','after')]
    write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,originalCollidersRetained=True,
        evidence={str(N/n):sha(N/n) for n in ('main-review.json','deckwreck-review.json','native-verification.json','native-combined-r1/assets.json')}))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:states}
    assert not runner.accepted(L/'Automation/Evidence/Outer564/terminal/shipping/720','wrong-client',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],unrelatedReceiptRejected=True))
    block='''## MAIN567 · 寂静中继受损与恢复外观接入验收（Codex，2026-11-15）

MAIN565主项4b93c0c4与平台b1e25d08已通过CPU/隔离原生导入重开。五网格三贴图四私有MI；主梁/支架新增实例1600三角位于58原实体内，三种阵列/平台只UV材质。原生省略零面材质槽，工程改按槽名绑定并逐面验证；作者源/冻结包未改。

七个原查询组件原位隐藏，八个私有视觉状态NoCollision，004按既有Online切换；其余废站结构继续破损。MAIN567普通客户端损坏平台/泊位与恢复泊位两档12图通过后发布；同时用同版一趟北辰→砾环→中继→北辰收口，720局部证据复用。灯光曝光/路由/玩法/个人档/Unity不变，独立合成档，零OS窗口输入。桌面已验MAIN566保持至通过。Claude主备均齐，无需重渲重包或凑量新任务。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN566 ·',block,identity='## MAIN567 · 寂静中继受损与恢复外观接入验收')
    print(q['requiredChecks'])

if __name__ == '__main__': main()
