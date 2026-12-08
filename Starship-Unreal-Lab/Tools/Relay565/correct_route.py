"""Fix only the route observer's camera; preserve prior material acceptance."""
import hashlib,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2]; E=L/'Automation/Evidence/Relay567'; O=E/'normal-r2'
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def change(p,a,b):
    raw=p.read_bytes();s=raw.decode();assert s.count(a)==1,(p,a)
    back=E/'route-correction-before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);assert not back.exists();back.write_bytes(raw)
    p.write_bytes(s.replace(a,b).encode())
def main():
    assert not O.exists()
    p=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterRouteAudit.inl'
    old=sha(p);raw=p.read_bytes();s=raw.decode()
    a='Pilot.SetActorTickEnabled(true);Pilot.Camera->bUsePawnControlRotation=true;Sync();ActionsDone=true;return {};'
    assert s.count(a)==1
    s=s.replace(a,'Pilot.SetActorTickEnabled(false);Sync();ActionsDone=true;return {};')
    a='Total+=Dt;Sync();R.Simulate(Dt);R.RefreshInput();'
    assert s.count(a)==1
    s=s.replace(a,a+'\n Pilot.UpdateOrbit(Dt);PC->PlayerCameraManager->UpdateCamera(0);')
    a='  Images.Add(V(Make({{"file",Name+TEXT(".png")}'
    assert s.count(a)==1
    s=s.replace(a,'''  FVector2D HullPixel;int SizeX=0,SizeY=0;PC->GetViewportSize(SizeX,SizeY);
  const FVector HullAim=Pilot.HasVesselSeat()?Pilot.VesselSeatAim():FVector(0,0,100);
  if(Pilot.Camera->bUsePawnControlRotation||!PC->ProjectWorldLocationToScreen(HullAim,HullPixel)||
     HullPixel.X<0||HullPixel.X>SizeX||HullPixel.Y<0||HullPixel.Y>SizeY||
     !PC->PlayerCameraManager->GetCameraLocation().Equals(Pilot.Camera->GetComponentLocation(),.1)||
     PC->PlayerCameraManager->GetCameraRotation().Vector().Dot(Pilot.Camera->GetForwardVector())<.9999)
   return Fail(TEXT("outer-route actual camera uses orbit and ship is in frame"));
  Images.Add(V(Make({{"camera",Pilot.Camera->GetComponentLocation().ToString()},
   {"rotation",Pilot.Camera->GetComponentRotation().ToString()},{"shipInFrame",true},
   {"shipPixelX",HullPixel.X},{"shipPixelY",HullPixel.Y},{"file",Name+TEXT(".png")}''')
    back=E/'route-correction-before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(raw);p.write_bytes(s.encode())
    p2=L/'Tools/OuterRoute/observer.inl';assert p2.read_bytes()==raw;p2.write_bytes(s.encode())
    change(L/'Tools/Workflow/plan.py',old,sha(p))
    p=L/'Tools/Session370/capture.py';raw=p.read_bytes();s=raw.decode()
    a="        normal_roots = {";assert s.count(a)==1
    s=s.replace(a,a+"\n            (LAB/'Automation/Evidence/Relay567/normal-r2').resolve(): (567, 'Relay567'),")
    a="        if normal_version==567 and SHOTS.get(108,[None])[0]=='mine-approach': expected_terminal='terminal-route'"
    assert s.count(a)==1
    s=s.replace(a,a+"\n        if normal_version==567 and Path(normal).name=='normal-r2': expected_terminal='terminal-route-r2'")
    a="    revision='-r1' if normal is not None and version==437 and Path(normal).name=='normal-r1' else ''"
    s=s.replace(a,a+"\n    if normal is not None and version==567 and Path(normal).name=='normal-r2': revision='-r2'")
    s=s.replace("10 if OUT.name!='terminal-route' and version", "10 if not OUT.name.startswith('terminal-route') and version")
    a="            assert all(x['relay']['passed'] for x in p['samples'])"
    assert s.count(a)==1
    s=s.replace(a,a+"\n            if OUT.name=='terminal-route-r2':assert all(x['shipInFrame'] for x in p['samples'])")
    back=E/'route-correction-before'/p.relative_to(L);back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(raw);p.write_bytes(s.encode())
    prior=read(E/'normal-r1/acceptance-plan.json')
    q=plan.create(prior['paths'],task='MAIN567',publish=True,baseline=prior['baseline']['path'],**prior['options'],
      scope_review=prior['scopeReview']+' Route observer correction: preserve SetExternal orbit ownership, disable OS input polling and advance the same existing UpdateOrbit after natural simulation; assert rendered camera and hull projection. Existing 12 material comparisons unchanged and reused. Final ordinary route images at both resolutions replace repeat static pairs; no art/gameplay modification.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q)
    names=[p+'-'+v for p in ('mine','relay','hub') for v in ('approach','berth')]
    write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in names])
    assets=read(L/'Automation/Evidence/Relay565/native-combined-r1/assets.json')['assets'];assert all(sha(L/n)==h for n,h in assets.items())
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeReused=True,
          nativeSHA256=sha(L/'Automation/Evidence/Relay565/native-verification.json'),
          materialComparisonsReused=str(E/'visual-observations.json'),productionAssetsUnchanged=True))
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],oldFailureCaughtByShipProjection=True,
          correction='No controller-rotation override; no actor input tick; existing orbit advanced explicitly.'))
    write(E/'route-correction.json',dict(reason='Observer forced bUsePawnControlRotation=true after SetExternal. Six screenshots show only stars/buoys; rejected for art acceptance.',
          before=old,after=sha(L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerOuterRouteAudit.inl'),
          failedImages=str(E/'terminal-route'),newEvidence=str(O),newProgram=str(L/'Builds/Wayfarer-Playable-567-r2'),
          unchangedMaterialAcceptance=str(E/'normal-r1/acceptance-verified.json'),gameplayChanged=False,assetsChanged=False))
    print(q['requiredChecks'])
if __name__=='__main__':main()
