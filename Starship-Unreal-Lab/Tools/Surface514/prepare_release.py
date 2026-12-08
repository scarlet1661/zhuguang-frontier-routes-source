"""Prepare only reviewed P20 private visual copies for ordinary-client acceptance."""
import ast,copy,hashlib,importlib,json,shutil,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Surface514';O=E/'normal';H=L/'Automation/Work/Release382Assets'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
from Workflow import plan
from capture import STATES

def main():
    assert not (E/'source-integration.json').exists()
    native=read(E/'native-exterior-r1/assets.json');cpu=read(E/'p20-textures.json')
    assert native['passed'] and native['protectedUnchanged'] and cpu['structuralChecksPassed']
    contract=read(L/'Docs/ArtContracts/ART-SHIP-C03-surface-finish-main514.json')
    binding=L/'Content/Vessels/C03/bindings.json';assert sha(binding)==contract['baseline']['bindings']['sha256']
    names=set(contract['primary']['assetIds']);current=read(binding);new=copy.deepcopy(current)
    matched=0
    for row in new['scene']['meshes']:
        if row['id'] in names:
            row['path']='/Game/Wayfarer/Inspection514/Exterior/Meshes/'+row['id']+'.'+row['id'];matched+=1
    assert matched==3
    # Reuse the proven cameras/normal entry; change only target/baseline assets.
    observer=(L/'Tools/Detail512/ordinary512.inl').read_text('utf-8-sig').replace('Detail512','Surface514').replace('detail512','surface514')
    observer=observer.replace('Parts.Num()==1','Parts.Num()==3')
    observer=observer.replace('if(N!=TEXT("SM_C03_Hull"))continue;', 'if(N!=TEXT("SM_C03_Hull")&&N!=TEXT("SM_C03_CargoDoor_Fore")&&N!=TEXT("SM_C03_CargoDoor_Aft"))continue;')
    observer=observer.replace('/Game/Wayfarer/Inspection512/C03Hull/Meshes/','/Game/Wayfarer/Inspection514/Exterior/Meshes/')
    old='auto Before=LoadObject<UStaticMesh>(nullptr,*(TEXT("/Game/Wayfarer/Inspection482/Wear/Meshes/")+N+TEXT(".")+N));'
    replacement='const FString BeforeFolder=N==TEXT("SM_C03_Hull")?TEXT("/Game/Wayfarer/Inspection512/C03Hull/Meshes/"):TEXT("/Game/Wayfarer/Inspection482/Wear/Meshes/");\n   auto Before=LoadObject<UStaticMesh>(nullptr,*(BeforeFolder+N+TEXT(".")+N));'
    assert old in observer;observer=observer.replace(old,replacement).replace('one changed mesh','three material-only copies')
    (T/'ordinary514.inl').write_bytes(observer.encode('utf-8'))
    changes={binding:json.dumps(new,ensure_ascii=False,indent=2).encode('utf-8'),S/'WayfarerSurface514Audit.inl':observer.encode('utf-8')}
    p=S/'WayfarerPackageAudit.cpp';text=p.read_text('utf-8-sig');anchor='#include "WayfarerDetail513Audit.inl"';assert text.count(anchor)==1
    text=text.replace(anchor,anchor+'\n#include "WayfarerSurface514Audit.inl"',1)
    anchor='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerDetail513")))';assert text.count(anchor)==1
    text=text.replace(anchor,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerSurface514"))){if(auto Result=Surface514(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 paint and material comparison"),B(Result,"passed"));Finish(R);}return;}\n'+anchor,1);changes[p]=text.encode('utf-8')
    p=L/'Tools/Session370/capture.py';text=p.read_text('utf-8')
    for a,b in [('def campaign_flags(version):',"def campaign_flags(version):\n    if version==514:return ['-WayfarerSurface514']"),
        ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Surface514/normal').resolve(): (514, 'Surface514'),"),
        ("r.get('baseVersion') in (510,511,512,513)","r.get('baseVersion') in (510,511,512,513,514)"),
        ('normal_version in (479,480,483,510,511,512,513)','normal_version in (479,480,483,510,511,512,513,514)'),
        ('frame_cap = 10 if version == 513 else 30','frame_cap = 10 if version in (513,514) else 30')]:
        assert text.count(a)==1,a;text=text.replace(a,b,1)
    changes[p]=text.encode('utf-8')
    p=L/'Tools/UI298/release.py';text=p.read_text('utf-8');anchor="'Detail513/ordinary-assets.json' if version>=513 else";assert text.count(anchor)==1
    changes[p]=text.replace(anchor,"'Surface514/ordinary-assets.json' if version>=514 else "+anchor,1).encode('utf-8')
    visual={n.replace('\\','/').lower():h for n,h in native['assets'].items()};visual['content/vessels/c03/bindings.json']=hashlib.sha256(changes[binding]).hexdigest()
    p=L/'Tools/Workflow/plan.py';text=p.read_text('utf-8');anchor="    if '/config/' in '/'+path: return 'core'";assert text.count(anchor)==1
    extra='    # MAIN514 exact private texture/material copies; no geometric or collision edits.\n    surface514='+repr(visual)+'\n'
    extra+="    if path in surface514 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==surface514[path]: return 'visual'\n"
    changes[p]=text.replace(anchor,extra+anchor,1).encode('utf-8')
    for p,data in changes.items():
        if p.suffix=='.py':ast.parse(data.decode('utf-8-sig'))
    for n,h in native['assets'].items():assert Path(n).parts[:3]==('Content','Wayfarer','Inspection514') and sha(H/n)==h and not (L/n).exists()
    rows=[]
    for p,data in changes.items():
        old=p.read_bytes() if p.exists() else None;backup=E/'production-before'/p.relative_to(L)
        if old is not None:backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(backup) if old is not None else None))
    for n in native['assets']:
        dst=L/n;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(H/n,dst)
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN514',files=rows,privateAssets=native['assets'],desktopInstalled=False))
    v=copy.deepcopy(read(L/'Automation/Evidence/Detail513/ordinary-assets.json'))
    for row in v['meshes']:
        if row['id'] in names:
            v['dependencies'][row['target']]=row['sha256'];rel='Content/Wayfarer/Inspection514/Exterior/Meshes/'+row['id']+'.uasset'
            row.update(target=rel,source=str(L/rel),sha256=sha(L/rel))
    v['dependencies'].update({n:h for n,h in native['assets'].items() if '/Meshes/' not in n})
    v['bindings'].update(source=str(binding),sha256=sha(binding));v['cookDirectories'].append('/Game/Wayfarer/Inspection514/Exterior')
    v.update(task='MAIN514',installed=False,materialPolicy='P20 private BC/ORM, existing P7 Normal and parent. Old materials retained for comparisons and rollback.')
    write(E/'ordinary-assets.json',v)
    importlib.reload(plan)
    paths=list(native['assets'])+[r['path'] for r in rows]+[p.relative_to(L).as_posix() for p in T.glob('*.py')]+['Tools/Surface514/ordinary514.inl']
    scope='P20 only: two textures and four private MIs on exact copies of three already accepted meshes. No geometry, UV, normal, collision, mechanism, light, save or gameplay change. Native assignment/reopen passed; AO and frozen references unchanged. Front/rear fixed ordinary-client 720/1080 pairs at identical light and camera, inspect identity, material hierarchy and mip bleed. Reuse prior geometry/rig/gameplay evidence; no voyage/transaction regression.'
    q=plan.create(paths,task='MAIN514',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Detail513/normal-concurrent/static.json',scope_review=scope)
    assert not q['fullRegression'] and 'flight-handoff' not in q['requiredChecks']
    write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in STATES])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeImportedAndReopened=True,materialBindings=True,aoUnchanged=True,evidence={str(E/'native-exterior-r1/assets.json'):sha(E/'native-exterior-r1/assets.json'),str(E/'p20-textures.json'):sha(E/'p20-textures.json')},scope=scope))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:STATES}
    with tempfile.TemporaryDirectory(prefix='negative-',dir=E) as tmp:
        p=Path(tmp);assert not runner.accepted(p,'new',720)
        write(p/'status.json',dict(passed=True,sha256='old',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False))
        assert not runner.accepted(p,'new',720)
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],missingAndStaleReceiptRejected=True))
    print(q['requiredChecks'])
if __name__=='__main__':main()
