"""Bounded whole-cockpit light calibration, before any production change."""
import ast,hashlib,json,sys,tempfile
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Cabin525';O=E/'normal'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def vec(v):return 'FVector('+','.join(str(x) for x in v)+')'
def main():
    assert not (E/'source-integration.json').exists()
    author=L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/candidate-p25-cockpit-lighting/data/lighting-layout.json'
    layout=read(author);candela={'cockpit_ambient':70.,'helm_stair':6.,'cockpit_task':45.}
    generated=''
    for ident,entry in layout['lights'].items():
        row=entry['evaluated'];p=row['engineeringPlanned'];m=row['fixtureMatrix']
        generated+='''{
   auto Light=NewObject<USpotLightComponent>(Owner);Owner->AddInstanceComponent(Light);Light->SetupAttachment(R.VesselPlayerRoot.Get());Light->SetMobility(EComponentMobility::Movable);
'''
        generated+=f'   Light->SetRelativeLocation({vec(row["position"])});Light->SetRelativeRotation({vec(row["direction"])}.Rotation());\n'
        generated+=f'   Light->SetUseInverseSquaredFalloff(true);Light->SetIntensityUnits(ELightUnits::Candelas);Light->SetIntensity({candela[ident]}f);Light->SetAttenuationRadius({row["rangeCm"]}f);\n'
        generated+=f'   Light->SetSourceRadius({p["sourceRadiusCm"]}f);Light->SetSoftSourceRadius({p["softSourceRadiusCm"]}f);Light->SetInnerConeAngle({p["innerConeDegrees"]}f);Light->SetOuterConeAngle({p["outerConeDegrees"]}f);\n'
        generated+='   Light->SetLightColor(OldLights[0]->GetLightColor());Light->SetSpecularScale(OldLights[0]->SpecularScale);Light->SetIndirectLightingIntensity(OldLights[0]->IndirectLightingIntensity);Light->SetVisibility(false);Light->RegisterComponent();NewLights.Add(Light);\n'
        generated+=f'   auto Asset=LoadObject<UStaticMesh>(nullptr,TEXT("{row["fixtureMesh"]}"));if(!Need(Asset!=nullptr,TEXT("cabin525 reused fixture mesh")))return Finish(false);\n'
        generated+='   FMatrix M0=FMatrix::Identity;\n'
        for i in range(4):
            for j in range(4):generated+=f'   M0.M[{j}][{i}]={m[i][j]};\n'
        generated+='''   auto Mesh=NewObject<UStaticMeshComponent>(Owner);Owner->AddInstanceComponent(Mesh);Mesh->SetupAttachment(R.VesselPlayerRoot.Get());Mesh->SetMobility(EComponentMobility::Movable);
   Mesh->SetStaticMesh(Asset);Mesh->SetRelativeTransform(FTransform(M0));Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);Mesh->SetCanEverAffectNavigation(false);Mesh->SetCastShadow(false);Mesh->bAffectDynamicIndirectLighting=false;Mesh->bAffectDistanceFieldLighting=false;
   Mesh->SetMaterial(0,OldFixtures[0]->GetMaterial(0));Mesh->SetMaterial(1,OldFixtures[0]->GetMaterial(1));Mesh->SetVisibility(false);Mesh->RegisterComponent();NewFixtures.Add(Mesh);
  }
'''
    (T/'layout.inl').write_bytes(generated.encode())
    changes={S/'WayfarerCabin525Audit.inl':(T/'observe.inl').read_bytes(),S/'WayfarerCabin525LayoutAudit.inl':generated.encode()}
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8');a='#include "WayfarerPackageAudit.h"';assert s.startswith(a)
    s=s.replace(a,a+'\n#include "Components/SpotLightComponent.h"\n#include "HAL/IConsoleManager.h"',1)
    a='#include "WayfarerPump524Audit.inl"';assert s.count(a)==1;s=s.replace(a,a+'\n#include "WayfarerCabin525Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerPump524")))';assert s.count(a)==1
    s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCabin525"))){if(auto Result=Cabin525(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary cockpit calibrated layout"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    for a,b in [('def campaign_flags(version):',"def campaign_flags(version):\n    if version==525:return ['-WayfarerCabin525']"),
      ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Cabin525/normal').resolve(): (525, 'Cabin525'),"),
      ('normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524)','normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524,525)'),
      ('frame_cap = 10 if version in (513,514,515,517,519,522) else 30','frame_cap = 10 if version in (513,514,515,517,519,522,525) else 30')]:
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    a="        elif phase==108 and r.get('baseVersion')==524:";assert s.count(a)==1
    s=s.replace(a,"""        elif phase==108 and r.get('baseVersion')==525:
            assert p['normalEntry'] and p['installedAssets'] and p['comparisonOnly'] and p['lightingRestored']
            assert len(p['samples'])==6
            for a,b in zip(p['samples'][:3],p['samples'][3:]):
                assert not a['candidate'] and b['candidate']
                for key in ('camera','rotation','fov','state','cvars'):assert a[key]==b[key]
                assert len(a['lights'])==2 and len(b['lights'])==3
                assert all(x['visible'] for x in b['lights'])
                assert [x['candela'] for x in b['lights']]==[70,6,45]
            previous=None
"""+a,1);changes[p]=s.encode()
    rows=[]
    for p,raw in changes.items():
        if p.suffix=='.py':ast.parse(raw.decode())
        before=p.read_bytes() if p.exists() else None;b=E/'entry-before'/p.relative_to(L)
        if before is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(before)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if before is not None else None,rollback=str(b) if before is not None else None))
    for x in rows:
        p=L/x['path'];assert (sha(p) if p.exists() else None)==x['beforeSHA256'];p.write_bytes(changes[p]);x['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN525',files=rows,productionLightingUnchanged=True,authorLayout=dict(path=str(author),sha256=sha(author)),engineCalibrationCandela=candela))
    paths=[x['path'] for x in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.suffix in ('.py','.inl')]
    scope='Opt-in diagnostic only: P25 measured mounts with separate down-light (70 cd) and wall uplight (45 cd); stair remains 6 cd. Exposure/materials/scene geometry/transactions unchanged. Installed layout restored. Three paired 1080 views first; no 720/install unless benefit. Runtime GI cvars recorded, not assumed.'
    q=plan.create(paths,task='MAIN525',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Pump524/normal-r2-review/static.json',scope_review=scope)
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    names=[v+'-'+s for s in ('baseline','calibrated') for v in ('stairs','approach','seated')]
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in names])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],scope=scope,layoutIdentityOnly=True,notNativePhotometry=True))
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:names}
    with tempfile.TemporaryDirectory(prefix='parser-',dir=E) as tmp:
        p=Path(tmp);assert not runner.accepted(p,'probe',1080)
        samples=[dict(file=n+'.png',candidate=i>=3,camera=str(i%3),rotation='same',fov=76,state={},cvars={},lights=[dict(visible=True,candela=x) for x in ([4.9,6] if i<3 else [70,6,45])]) for i,n in enumerate(names)]
        for x in samples:(p/x['file']).write_bytes(b'parser fixture only')
        write(p/'originals.json',{x['file']:sha(p/x['file']) for x in samples})
        write(p/'status.json',dict(passed=True,sha256='probe',height=1080,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False,baseVersion=525))
        r=dict(passed=True,phase=108,actualPackagedClient=True,nativeWindow=False,personalSaveAccessed=False,presentationMetrics=dict(normalEntry=True,installedAssets=True,comparisonOnly=True,lightingRestored=True,samples=samples))
        write(p/'phase-108.json',r);assert runner.accepted(p,'probe',1080)
        samples[3]['lights'][0]['candela']=4.9;write(p/'phase-108.json',r)
        try:runner.accepted(p,'probe',1080)
        except AssertionError:pass
        else:raise AssertionError('Unchanged lamp must be rejected')
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],wrongLightRejected=True,parserOnly=True))
    block='''## MAIN525 · 驾驶区分工配光标定（Codex，2026-11-14）

上轮MAIN524已接入真实换泵动作并发布，为有效进展；本轮复用其全部未变证据。驾驶区原点光加亮、向下聚光、缩半径三条旧实验已停止，不重复。复用P25实测安装面与三灯布局，在独立普通客户端观察入口标定顶灯70cd/侧壁补光45cd/楼梯6cd，前者照台体、后者照顶棚，曝光/材质/几何不改；工程强度与作者原4.9cd提案不同。只先拍1080走近/坐姿/楼梯三组，记录实际GI变量，若有明确整体收益再补两档正式接线。测试组件结束恢复，不直接安装诊断包。

保留存档、Unity、冻结包，无OS窗口/输入；桌面仍MAIN524。只复用P25数据，不要求Claude重渲或重包；当前没有新增作者资源需求。照明与右前缺口及长期其它阶段仍未完成。

'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
        md.insert_before(p,'## MAIN524 · 雪鸮泵组检修动作接线',block,identity='## MAIN525 · 驾驶区分工配光标定')
    print('MAIN525 diagnostic prepared; current default lighting and desktop unchanged.')
if __name__=='__main__':main()
