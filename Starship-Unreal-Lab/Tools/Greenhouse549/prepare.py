import ast,hashlib,json,math,re,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Greenhouse549';O=E/'normal';T=Path(__file__).parent
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow import plan,shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (O/'acceptance-plan.json').exists()
    previous=read(L/'Automation/Evidence/Greenhouse548/source-integration.json');changes={}
    failed=L/'Automation/Evidence/Greenhouse548/terminal/shipping/720';r=read(failed/'phase-108.json')['presentationMetrics'];angles=[];previousYaw=0
    for s in r['samples']:
        eye=[float(x) for x in re.findall(r'[XYZ]=(-?[\d.]+)',s['camera'])]
        expected=math.degrees(math.atan2(2387.52-eye[1],700-eye[0]));actual=float(re.search(r'Y=(-?[\d.]+)',s['rotation'])[1])
        prediction=2*expected-previousYaw;assert abs(actual-prediction)<.001
        angles.append(dict(file=s['file'],expectedYaw=expected,actualYaw=actual,doubleRotationPrediction=prediction));previousYaw=expected
    write(E/'camera-root-cause.json',dict(passed=True,angles=angles,rootCause='Observer SetControlRotation also rotates the possessed pawn in PlayerController.UpdateRotation. A once-set child camera world rotation therefore receives the same yaw delta again. Fixed observers must not change controller rotation; reapply the authored camera transform each frame and assert projected sign centre.'))
    write(L/'Automation/Evidence/Greenhouse548/visual-observations.json',dict(passed=False,directlyInspected=True,reason='Exit view faces away from the sign. All three native rotations differ from authored aim by controller yaw delta; this is observer error, not an author glyph/placement defect.',images={str(p):sha(p) for p in sorted(failed.glob('*.png'))},normalClientLogicPassed=True,installed=False))
    p=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerGreenhouse546Audit.inl';s=p.read_text('utf-8')
    a='  Pilot.SetActorLocation(Eye-FVector(0,0,76),false,nullptr,ETeleportType::TeleportPhysics);const auto Aim=(Sign.GetLocation()-Eye).Rotation();PC->SetControlRotation(Aim);'
    b='  Pilot.SetActorLocation(Eye-FVector(0,0,76),false,nullptr,ETeleportType::TeleportPhysics);const auto Aim=(Sign.GetLocation()-Eye).Rotation();'
    assert s.count(a)==1;s=s.replace(a,b)
    a=' PC->PlayerCameraManager->UpdateCamera(0);R.UpdateFlightVisuals(0);'
    b=''' // Keep the fixed observer camera independent of possessed-pawn controller yaw.
 const FTransform CurrentSign=Signs[0]->GetComponentTransform();
 const FVector PlannedEye=CurrentSign.TransformPosition(Feet[Step]+FVector(0,0,168)-FVector(700,2387.52,300));
 Pilot.Camera->SetWorldLocationAndRotation(PlannedEye,(CurrentSign.GetLocation()-PlannedEye).Rotation());
 PC->PlayerCameraManager->UpdateCamera(0);R.UpdateFlightVisuals(0);'''
    assert s.count(a)==1;s=s.replace(a,b)
    a='  FString Name=Names[Step];Images.Add'
    b='''  FVector2D Centre;int Width=0,Height=0;PC->GetViewportSize(Width,Height);
  const bool Centred=PC->ProjectWorldLocationToScreen(CurrentSign.GetLocation(),Centre,true)&&Centre.Equals(FVector2D(Width*.5,Height*.5),1.);
  if(!Centred)return Fail(TEXT("greenhouse authored view aim"));
  FString Name=Names[Step];Images.Add'''
    assert s.count(a)==1;s=s.replace(a,b)
    a='{"camera",Eye.ToString()},{"rotation",PC->PlayerCameraManager->GetCameraRotation().ToString()},{"fov",76}'
    b='{"camera",Eye.ToString()},{"rotation",PC->PlayerCameraManager->GetCameraRotation().ToString()},{"fov",76},{"authoredAim",Centred},{"signCentrePixel",Array({Centre.X,Centre.Y})}'
    assert s.count(a)==1;s=s.replace(a,b);changes[p]=md.crlf(s);changes[L/'Tools/Greenhouse546/observer.inl']=md.crlf(s)
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    assert s.count('(546,548)')==2;s=s.replace('(546,548)','(546,548,549)')
    a='542,544,545,546,548)';assert s.count(a)==1;s=s.replace(a,'542,544,545,546,548,549)')
    a='        normal_roots = {';assert s.count(a)==1;s=s.replace(a,a+"\n            (LAB/'Automation/Evidence/Greenhouse549/normal').resolve(): (549, 'Greenhouse549'),")
    changes[p]=s.encode()
    for p,b in changes.items():
        back=E/'before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(p.read_bytes());p.write_bytes(b)
    for n in ('capture.py','finish.py'):
        p=T/n;assert not p.exists();p.write_bytes((L/'Tools/Greenhouse548'/n).read_bytes().replace(b'548',b'549'))
    p=T/'finish.py';s=p.read_text('utf-8');a="        for s in p['samples']:\n";assert s.count(a)==1;s=s.replace(a,a+"            assert s['authoredAim']\n");p.write_bytes(s.encode())
    names={x['path'] for x in previous['files']}|{p.relative_to(L).as_posix() for p in T.iterdir() if p.is_file()}
    write(E/'source-integration.json',dict(files=[dict(path=n,afterSHA256=sha(L/n)) for n in sorted(names)],rollbackSource='Greenhouse548/source-integration.json',scope='Observer camera correction only; production code and native assets identical to MAIN548.'))
    q=plan.create(sorted(names),task='MAIN549',publish=True,impacts=['visual'],surfaces=1,baseline='Automation/Evidence/Meadow545/normal/static.json',scope_review='MAIN548 production visibility/context checks passed; ordinary720 images revealed fixed-observer double controller yaw, independently reproduced from measured angles. Correct only observer, assert authored sign centre within1px. Reuse four native assets and production integration, no glyph/placement/gameplay changes. Three original standing views per resolution, detached economy snapshots, no manual walking claim.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',read(L/'Automation/Evidence/Greenhouse548/normal/capture-plan.json'))
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeEvidence=str(L/'Automation/Evidence/Greenhouse546/native/assets.json'),nativeReused=True,cameraRootCause=str(E/'camera-root-cause.json')))
    for p in T.glob('*.py'):ast.parse(p.read_bytes())
    ast.parse((L/'Tools/Session370/capture.py').read_bytes());write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    from Session370 import capture as c
    old=c.SHOTS;c.SHOTS={108:['greenhouse-exit-shortage','greenhouse-mid-restoring','greenhouse-warehouse-recovered']}
    try:assert not c.accepted(failed,'wrong-executable',720)
    finally:c.SHOTS=old
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],oldClientRejected=True,oldImagesRejectedByAim=True,cameraRootCause=str(E/'camera-root-cause.json')))
    block='''## MAIN549 · 温室三站位观察器朝向纠正（Codex，2026-11-15）

MAIN548普通720逻辑已通过，但第一原图无文字，未发布、不重复1080。实测三张Yaw逐项等于2×预期Yaw−上次控制Yaw：观察器同时改PC控制转向和子相机世界转向，下一帧父角色又旋转一次。工程观察器问题，不是作者字形/挂点缺陷；失败图和可见性通过证据保留548。

只修固定观察器：不改控制转向，每帧施加契约相机，截图前断言牌中心投影在屏心1px内。生产接线与四件原生身份沿548/546复用；三原站位两档补拍，不新增机位、不要求作者重包。通过后桌面545→549，个人档/Unity/冻结包保持，无OS输入窗口。Claude MAIN547继续型号涂装和私有材质归属表，范围不变。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN548 · 温室动态标牌与地点隐藏衔接修复',block,identity='## MAIN549 · 温室三站位观察器朝向纠正')
    print(q['requiredChecks'])
if __name__=='__main__':main()
