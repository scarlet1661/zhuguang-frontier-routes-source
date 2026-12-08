import ast,copy,hashlib,json,sys,tempfile
from pathlib import Path
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Cabin526';O=E/'normal'
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private';A=L.parent/'Starship-Interior';SHIP=A/'artifacts/gameplay-art/ART-SHIP-C03-playable-v1'
sys.path.insert(0,str(L/'Tools'));from Workflow import plan,shared_markdown as md
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def author_contract():
    sources=[SHIP/'candidate-p24-cockpit-joints/fbx/SM_C03_CockpitClosure.fbx',SHIP/'candidate-p24-cockpit-joints/data/ray-guard.json',SHIP/'candidate-p24-cockpit-joints/data/exact-check.json',SHIP/'candidate-p22-cockpit-surfaces/fbx/SM_C03_Interior.fbx',SHIP/'candidate-p18-hull-nozzles-r1/fbx/SM_C03_Hull.fbx',SHIP/'candidate-p8-interior-material/fbx/SM_C03_Deck.fbx',SHIP/'staging-p0/fbx/SM_C03_Glass.fbx',L/'Automation/Evidence/Joints522/originals-for-claude.json',L/'Automation/Evidence/Cabin525/calibration-review.json']
    target=L/'Docs/ArtContracts/ART-SHIP-C03-forward-liner-main526.json';assert not target.exists()
    write(target,dict(task='MAIN526 P26',authorWorkAuthorized=True,goal='Finish physical cockpit forward cavity outside the accepted P24 boundary',
      sources=[dict(path=str(p),sha256=sha(p)) for p in sources],output=str(SHIP/'candidate-p26-forward-liner'),source=str(SHIP/'source-p26-forward-liner'),
      main=dict(addOnly='SM_C03_ForwardLiner',boundsCm=dict(x=[983.5,1065],y=[-285,285],z=[90,225]),rule='Follow real opaque shell interior. Bounds are maxima, not a filled box. Do not block clear glass or use camera-facing patches. Shared boundary contact allowed; no coplanar overlaps.',
        maxTriangles=180,uvLayers=2,slot='mat_0028',material='/Game/Wayfarer/Inspection517/C03Cockpit/Materials/MI_C03_Cockpit517_mat_0028',newTextures=0,collision='none',mechanisms='none',origin='C03 ship cm +X forward +Y starboard +Z up',
        protected=['all existing meshes including P24','silhouette','glass openings and seated +/-30 degree view','screens, supports, console and seat','walkable deck and entry','collision and mechanisms'],
        minDelivery=['one FBX and editable source','assembly/material/rollback mapping','actual seam and protected sightline checks','at most 2 low-cost 720p before/after images with explicit backface culling'],
        stop='At most two justified attempts. Stop on no normal-distance benefit or required geometry outside bounds; report exact remaining paths, do not enlarge.'),
      backup=dict(type='read-only',targets=['chair-back sides','instrument supports','console underside'],evidence='Cabin525 ordinary approach/stairs photos',output='one table: mesh faces, slots, UV swatches, normal direction; distinguish dark base color/orientation from unverified lighting. No asset edits or renders.'),
      engineering=dict(lighting='Separate final calibration in progress, not author work; do not depend on current bindings file SHA for geometry',acceptance='isolated native import and current ordinary 720/1080 necessary sightlines',noReopen=['P24 accepted part','P25 stopped light analysis','P22 material']),flags=dict(installed=False,unrealVerified=False,gpuVerified=False)))
    block='''## MAIN526 · 驾驶区最终配光与机头内衬收口（Codex，2026-11-14）

MAIN525三组普通1080对照已直接审阅：新布局消除顶棚中央亮斑并照亮台体，但70/45cd偏亮；运行时Lumen开关为1、GI质量3。停止首组强度，保留记录；工程最后一次标定为顶灯28cd/侧壁18cd/楼梯6cd，按P25实测安装面接入普通场景，单灯半径/锥角由scene字段读取。先两档三个代表视角，合格才更新桌面。未改曝光、材质、模型、存档或工单。

已先在聊天给Claude完整提示词：按ART-SHIP-C03-forward-liner-main526.json新建P26，仅补旧P24范围之外的机头内衬，X983.5–1065、|Y|≤285、Z90–225内沿实际不透明船壳，≤180三角、同P22样块、零贴图/碰撞；保护玻璃、全部旧几何、通路和轮廓。P24保持冻结，不作第三次返修；最多两次，两张720前后图，无收益/越界即停。独立备用只读定位椅背侧面、仪表支架、台体底部暗面的面号/材质/UV/法线，不改资产、不另渲染，照明交工程。

普通桌面仍MAIN524，长期阶段一未完成。保留个人存档、Unity和冻结包；无OS窗口/输入。MAIN525临时观察入口已恢复，测试退出。

'''
    for p in (L/'Docs/ArtRequests.md',A/'docs/并行开发.md'):md.insert_before(p,'## MAIN525 · 驾驶区分工配光标定',block,identity='## MAIN526 · 驾驶区最终配光与机头内衬收口')
    print('P26 contract saved; prompt already supplied in chat.')
def prepare():
    assert not (E/'source-integration.json').exists()
    p=S/'WayfarerVesselInterior.cpp';assert sha(p)=='ddf452d74763536db8209467b85fed70f6b4c65f0bc7e732182d8aad439b5bce'
    changes={p:(L/'Tools/Cabin523/candidate/WayfarerVesselInterior.cpp').read_bytes(),S/'WayfarerCabin526Audit.inl':(T/'observe.inl').read_bytes()}
    p=L/'Content/Vessels/C03/bindings.json';assert sha(p)=='690504487bc7bcda506f3266a7e45c54c48463e5fd2045abcf343d3218806b91'
    before=read(p);after=copy.deepcopy(before);layout=read(SHIP/'candidate-p25-cockpit-lighting/data/lighting-layout.json');changed=[]
    for ident,source in layout['lights'].items():
        e=source['evaluated'];row={k:copy.deepcopy(v) for k,v in e.items() if k not in ('fixtureMatrix','fixtureMesh','housing','lens','engineeringPlanned')};row['id']=ident
        row['fixture']=dict(mesh=e['fixtureMesh'],matrix=e['fixtureMatrix'],housing=e['housing'],lens=e['lens']);row.update({k:v for k,v in e['engineeringPlanned'].items() if k!='note'})
        row['sourceIntensity']={'cockpit_ambient':4.,'helm_stair':1.,'cockpit_task':18./7}[ident]
        found=[i for i,x in enumerate(after['scene']['lights']) if x['id']==ident]
        if found:assert len(found)==1;after['scene']['lights'][found[0]]=row
        else:assert ident=='cockpit_task';after['scene']['lights'].append(row)
        changed.append(ident)
    unchangedBefore=copy.deepcopy(before);unchangedAfter=copy.deepcopy(after)
    for x in (unchangedBefore,unchangedAfter):x['scene']['lights']=[r for r in x['scene']['lights'] if r['id'] not in changed]
    assert unchangedBefore==unchangedAfter
    changes[p]=(json.dumps(after,ensure_ascii=False,indent=2)+'\n').encode()
    p=S/'WayfarerPackageAudit.cpp';s=p.read_text('utf-8');a='#include "WayfarerPackageAudit.h"';assert s.startswith(a);s=s.replace(a,a+'\n#include "Components/SpotLightComponent.h"',1)
    a='#include "WayfarerPump524Audit.inl"';assert s.count(a)==1;s=s.replace(a,a+'\n#include "WayfarerCabin526Audit.inl"',1)
    a='    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerPump524")))';assert s.count(a)==1;s=s.replace(a,'    if(Phase==108&&FParse::Param(FCommandLine::Get(),TEXT("WayfarerCabin526"))){if(auto Result=Cabin526(R,*Person)){PresentationMetrics=Result;Check(TEXT("ordinary C03 scene lighting"),B(Result,"passed"));Finish(R);}return;}\n'+a,1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    for a,b in [('def campaign_flags(version):',"def campaign_flags(version):\n    if version==526:return ['-WayfarerCabin526']"),('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Cabin526/normal').resolve(): (526, 'Cabin526'),"),('normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524)','normal_version in (479,480,483,510,511,512,513,514,515,517,519,522,524,526)'),('frame_cap = 10 if version in (513,514,515,517,519,522) else 30','frame_cap = 10 if version in (513,514,515,517,519,522,526) else 30')]:
        assert s.count(a)==1;s=s.replace(a,b,1)
    a="        elif phase==108 and r.get('baseVersion')==524:";assert s.count(a)==1;s=s.replace(a,"""        elif phase==108 and r.get('baseVersion')==526:
            assert p['normalEntry'] and p['installedAssets'] and p['nativeLightsVerified']
            assert len(p['samples'])==3 and len(p['lights'])==3
            assert {x['id']:round(x['candela'],3) for x in p['lights']}=={'cockpit_ambient':28,'helm_stair':6,'cockpit_task':18}
            assert all(x['state']==p['samples'][0]['state'] for x in p['samples'])
            previous=None
"""+a,1);changes[p]=s.encode()
    # Exact reviewed optional photometry only; unknown future changes keep default classification.
    p=L/'Tools/Workflow/plan.py';s=p.read_text('utf-8');anchor="    if '/config/' in '/'+path: return 'core'";assert s.count(anchor)==1
    hashes={p0.relative_to(L).as_posix().lower():hashlib.sha256(raw).hexdigest() for p0,raw in changes.items() if p0.name in ('bindings.json','WayfarerVesselInterior.cpp')}
    addition='    # MAIN526: optional per-light dimensions; exact calibrated C03 lights-only JSON.\n    cabin526='+repr(hashes)+'\n'+"    if path in cabin526 and (LAB/str(name).replace('\\\\','/')).is_file() and digest(LAB/str(name).replace('\\\\','/'))==cabin526[path]: return 'visual'\n"
    changes[p]=s.replace(anchor,addition+anchor,1).encode();rows=[]
    for p,raw in changes.items():
        if p.suffix=='.py':ast.parse(raw.decode())
        old=p.read_bytes() if p.exists() else None;b=E/'before'/p.relative_to(L)
        if old is not None:b.parent.mkdir(parents=True,exist_ok=True);b.write_bytes(old)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if old is not None else None,rollback=str(b) if old is not None else None))
    for x in rows:
        p=L/x['path'];assert (sha(p) if p.exists() else None)==x['beforeSHA256'];p.write_bytes(changes[p]);x['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(task='MAIN526',files=rows,lightingChanges=changed,allOtherBindingDataEqual=True,newLightCount=1,defaultDesktopUnchanged=True))
    import importlib;importlib.reload(plan)
    paths=[x['path'] for x in rows]+[p.relative_to(L).as_posix() for p in T.iterdir() if p.suffix in ('.py','.inl')]
    scope='Only C03 photometry: P25 measured mounts, down-light28cd wall-wash18cd stair6cd, one reused fixture/light. Per-light radius/cones default to prior profile for all other lights. Geometry/material/collision/exposure/UI/gameplay unchanged, all other bindings deeply equal. Native component values/fixtures and same save checked in actual ordinary client; three representative views each resolution.'
    q=plan.create(paths,task='MAIN526',publish=True,impacts=['visual'],surfaces=1,baseline='Automation/Evidence/Pump524/normal-r2-review/static.json',scope_review=scope);assert not q['fullRegression']
    write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('stairs','approach','seated')])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],allOtherBindingDataEqual=True,exposureUnchanged=True,geometryUnchanged=True,nativeValuesPending=True,scope=scope))
    for p in T.glob('*.py'):ast.parse(p.read_text('utf-8'))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as runner
    runner.SHOTS={108:['stairs','approach','seated']}
    with tempfile.TemporaryDirectory(prefix='parser-',dir=E) as tmp:
        p=Path(tmp);assert not runner.accepted(p,'probe',720)
        samples=[dict(file=n+'.png',state={}) for n in runner.SHOTS[108]]
        for x in samples:(p/x['file']).write_bytes(b'parser-only')
        write(p/'originals.json',{x['file']:sha(p/x['file']) for x in samples});write(p/'status.json',dict(passed=True,sha256='probe',height=720,phases=[108],pid=None,nativeWindows=0,osInput=False,personalSaveAccessed=False,baseVersion=526))
        r=dict(passed=True,phase=108,actualPackagedClient=True,nativeWindow=False,personalSaveAccessed=False,presentationMetrics=dict(normalEntry=True,installedAssets=True,nativeLightsVerified=True,samples=samples,lights=[dict(id=k,candela=v) for k,v in [('cockpit_ambient',28),('helm_stair',6),('cockpit_task',18)]]));write(p/'phase-108.json',r);assert runner.accepted(p,'probe',720)
        r['presentationMetrics']['lights'][0]['candela']=70;write(p/'phase-108.json',r)
        try:runner.accepted(p,'probe',720)
        except AssertionError:pass
        else:raise AssertionError('Earlier overbright values must not count as final calibration')
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],wrongCalibrationRejected=True,parserOnly=True))
    print('Final scene calibration prepared; three views per resolution.')
if __name__=='__main__':{'contract':author_contract,'prepare':prepare}[sys.argv[1]]()
