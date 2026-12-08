"""Stage reviewed mine visuals; retain every original query component."""
import ast, hashlib, importlib, json, sys
from pathlib import Path
sys.dont_write_bytecode = True
L = Path(__file__).resolve().parents[2]
T = Path(__file__).parent
N = L / 'Automation/Evidence/Mine563'
E = L / 'Automation/Evidence/Mine566'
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
    assert all(read(N / n)['passed'] for n in ('native-verification.json', 'cutface-native-verification.json'))
    native = read(N / 'native-cutface/assets.json')
    assert native['passed'] and native['importedAndReopened'] and len(native['assets']) == 15
    changes = {}
    for n, h in native['assets'].items():
        assert not (L / n).exists() and sha(H / n) == h
        changes[L / n] = (H / n).read_bytes()
    runtime = (L / 'Tools/Outer561/runtime.inl').read_text('utf8')
    for a, b in [('NorthExterior561','MineWorksite563'), ('Finish561','Finish563'), ('finish561','finish563'),
                 ('outer_hub','belt_mine'), ('{2,3,4,5,6,7,8,9,10,11}','{0,1,2,3,4,10,11,12}'),
                 ('!StationInteriorRoot||OuterArt.IsEmpty()', 'OuterArt.IsEmpty()'), ('__north_', '__mine_')]:
        runtime = runtime.replace(a,b)
    runtime = runtime.replace('// Keep each original query mesh in place, including the installed window\n    // opening. This private skin is applied only after the industrial clone.',
                              '// Keep the original equipment and rock query meshes in place.\n    // Only the private visible layer changes.')
    p = S / 'WayfarerOuterArt.cpp'
    text = p.read_text('utf8'); assert 'ConfigureMineWorksite563' not in text
    changes[p] = (text + '\n' + runtime).encode()
    changes[T / 'runtime.inl'] = runtime.encode()
    p = S.parent / 'Public/WayfarerWorld.h'
    text = replace(p.read_text('utf8'), '    bool ConfigureNorthExterior561();',
                   '    bool ConfigureNorthExterior561();\n    bool ConfigureMineWorksite563();')
    text = replace(text, '    bool NorthExterior561Ready=false;',
                   '    bool NorthExterior561Ready=false;\n    bool MineWorksite563Ready=false;')
    changes[p] = text.encode()
    p = S / 'WayfarerGameRuntime.cpp'
    lines = p.read_text('utf8').splitlines()
    at = next(i for i,x in enumerate(lines) if 'if(!Stations->ConfigureNorthExterior561())' in x)
    lines.insert(at+1, '    if(!Stations->ConfigureMineWorksite563()){StartupError=TEXT("砾环采掘区资源不完整，请修复游戏文件后重试。");Game.Reset();return false;}')
    changes[p] = ('\n'.join(lines)+'\n').encode()

    text = (S / 'WayfarerOuter564Audit.inl').read_text('utf8')
    for a,b in [('Outer564','Mine566'),('outer564','mine566'),('outer_hub','belt_mine'),('Finish561','Finish563'),('finish561','finish563'),
                ('{2,3,4,5,6,7,8,9,10,11}','{0,1,2,3,4,10,11,12}'),('Parts.Num()==10','Parts.Num()==8'),
                ('TEXT("berth"),{-3200,1800,450},{300,10600,1100}', 'TEXT("berth-north"),{-3800,1500,500},{0,10000,2200}'),
                ('ordinary synthetic north-hub entry','ordinary synthetic mine entry')]:
        text = text.replace(a,b)
    # North interior is out of context at the mine. Preserve its snapshot,
    # rather than applying the north-only count of active contacts here.
    text = replace(text, 'if(!B(StationBefore,"ready")||I(StationBefore,"contacts")!=34)', 'if(!B(StationBefore,"ready"))')
    changes[S / 'WayfarerMine566Audit.inl'] = text.encode()
    changes[T / 'observer.inl'] = text.encode()
    p = S / 'WayfarerPackageAudit.cpp'
    text = replace(p.read_text('utf8'), '#include "WayfarerOuter564Audit.inl"',
                   '#include "WayfarerOuter564Audit.inl"\n#include "WayfarerMine566Audit.inl"')
    a = '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerOuter564")))'
    text = replace(text, a,
        '    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerMine566"))){if(auto Result=Mine566(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary mine worksite comparison"),B(Result,"passed"));Finish(R);}return;}\n'+a)
    changes[p] = text.encode()

    p = L / 'Tools/UI298/release.py'
    a = '    originals={f:f.read_bytes() if f.exists() else None for f in changes}'
    text = replace(p.read_text('utf8'), a, '''    if version>=566:
        mine=read(E/'Mine563/native-cutface/assets.json')
        assert mine['passed'] and mine['importedAndReopened'] and len(mine['assets'])==15
        for name,digest in mine['assets'].items():
            rel=Path(name);assert rel.parts[:3]==('Content','World428','Finish563') and '..' not in rel.parts and sha(LAB/rel)==digest
            changes[HOST/rel]=(LAB/rel).read_bytes()

'''+a)
    changes[p] = text.encode()
    p = L / 'Tools/Session370/capture.py'
    text = p.read_text('utf8')
    for a,b in [
        ('def campaign_flags(version):', "def campaign_flags(version):\n    if version==566:return ['-WayfarerMine566']"),
        ('        normal_roots = {', "        normal_roots = {\n            (LAB/'Automation/Evidence/Mine566/normal').resolve(): (566, 'Mine566'),"),
        ('555,558,560,562,564) else', '555,558,560,562,564,566) else'),
        ('529,558,560,562,564) else', '529,558,560,562,564,566) else'),
        ("        elif phase==108 and r.get('baseVersion')==564:", '''        elif phase==108 and r.get('baseVersion')==566:
            assert p['normalEntry'] and p['comparisonOnly'] and p['meshesRestored'] and p['changedParts']==8
            assert len(p['parts'])==8 and all(x['noCollision'] for x in p['parts']) and len(p['samples'])==6
            for i in (0,2,4):
                before,after=p['samples'][i:i+2];assert not before['after'] and after['after']
                for k in ('camera','rotation','fov','exposure','state','station','outer','lighting'):assert before[k]==after[k],k
            previous=None
        elif phase==108 and r.get('baseVersion')==564:''')]:
        text = replace(text, a,b)
    changes[p] = text.encode()
    p = L / 'Tools/Workflow/plan.py'
    hashes = {n.lower():h for n,h in native['assets'].items()}
    for p2,b in changes.items():
        if p2.suffix in ('.cpp','.h','.inl'): hashes[p2.relative_to(L).as_posix().lower()] = hashlib.sha256(b).hexdigest()
    a = '    # MAIN564: reviewed'
    text = replace(p.read_text('utf8'), a, '    # MAIN566: private mine skins; original query colliders retained.\n    mine566='+repr(hashes)+
        "\n    if path in mine566 and (LAB/str(name)).is_file() and digest(LAB/str(name))==mine566[path]: return 'visual'\n"+a)
    changes[p] = text.encode()
    for name in ('capture.py','finish.py'):
        text = (L/'Tools/Outer561'/name).read_text('utf8')
        for a,b in [('Outer564','Mine566'),('MAIN564','MAIN566'),("'berth'","'berth-north'"),('== 10','== 8'),
                    ('acceptance.verify(O, 564)','acceptance.verify(O, 566)'),('version=564','version=566'),
                    ('Automation/Evidence/Station562/desktop-installation.json','Automation/Evidence/Outer564/desktop-installation.json'),
                    ('10 north-hub exterior visual instances','8 mine equipment and cut-face visual instances'),
                    ('Automation/Evidence/Station434/native/20261110-182604-788321/station-start.json',
                     'Automation/Evidence/Outer425/native/20261110-125600-036252/mine-seed.json')]:
            text = text.replace(a,b)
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
    q=plan.create(paths,task='MAIN566',publish=True,impacts=['visual'],surfaces=3,baseline='Automation/Evidence/Outer564/normal/static.json',
        scope_review='6 reviewed meshes, 6 textures, 3 private MI; eight mine-only visual skins. Original query components remain unchanged and hidden; new visual has NoCollision. Equipment +832 instance triangles inside original 50 solids; 264 curved triangles/normals preserved. Rock is geometry-identical UV/material only. Fixed-camera ordinary pairs at three views each resolution; no gameplay, economics, route, light, save or other-site changes.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    states=[v+'-'+p for v in ('arrival','berth-north','overview') for p in ('before','after')]
    write(O/'capture-plan.json',[dict(height=h,state=s) for h in (720,1080) for s in states])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,originalCollidersRetained=True,
        evidence={str(N/n):sha(N/n) for n in ('main-review.json','cutface-review.json','native-verification.json','cutface-native-verification.json','native-cutface/assets.json')}))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:states}
    assert not runner.accepted(L/'Automation/Evidence/Outer564/terminal/shipping/720','wrong-client',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],unrelatedReceiptRejected=True))
    block='''## MAIN566 · 砾环设备与采掘岩壁接入验收（Codex，2026-11-15）

MAIN563主项4fd1d788和岩壁769627e7已通过独立原始FBX核对、隔离导入与重开。五设备位于50原实体内，264曲面三角/法线保留，按实例净增832三角；岩壁只改UV/材质。六网格、六贴图、三私有MI；设备约10.67MiB、复用岩面约2.67MiB。

只给砾环000–004、010–012八实例追加NoCollision视觉层，原查询碰撞组件原位保留。其它地点、灯光曝光、航路/玩法/存档/Unity与冻结包不变。MAIN566普通客户端进近/北泊位/总览两档前后12图通过后才发布；桌面已验MAIN564保持。使用Outer425真实流程生成的独立mine-seed，不读取个人档。Claude继续既有MAIN565完整中继外观与破损平台备用，不重复北辰或已验玩法。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN565 ·',block,identity='## MAIN566 · 砾环设备与采掘岩壁接入验收')
    print(q['requiredChecks'])

if __name__ == '__main__': main()
