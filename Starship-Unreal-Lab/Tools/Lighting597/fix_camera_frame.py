"""Keep the disabled camera-mounted torch invariant in its owning frame."""
from pathlib import Path
import probe as p
D=Path(__file__).parent
r=p.read(p.E/'r1/720/phase-108.json')['presentationMetrics']['firstDifference']
assert r['kind']=='light-properties' and r['component'].endswith('.HandheldLight')
assert r['before'].split('(R=',1)[1]==r['after'].split('(R=',1)[1]
s=(D/'observer_r1.inl').read_text('utf8')
old='auto LampState=[](ULightComponent* C){FString S=C->GetComponentTransform().ToHumanReadableString()'
new='auto LampState=[&](ULightComponent* C){const bool Handheld=C->GetOwner()==&Pilot&&C->GetFName()==FName(TEXT("HandheldLight"))&&C->GetAttachParent()==Pilot.Camera;FString S=(Handheld?C->GetRelativeTransform():C->GetComponentTransform()).ToHumanReadableString()+FString::Printf(TEXT("|visible=%d|cameraRelative=%d|"),int(C->IsVisible()),int(Handheld))'
assert s.count(old)==1;s=s.replace(old,new)
old='const TCHAR* Ids[]={TEXT("light_part_01384")'
new='''auto* Torch=Pilot.FindComponentByClass<USpotLightComponent>();
  if(!Need(Torch&&Torch->GetFName()==FName(TEXT("HandheldLight"))&&Torch->GetAttachParent()==Pilot.Camera&&!Torch->IsVisible(),TEXT("lighting597 disabled torch follows camera only")))return Finish(false);
  const TCHAR* Ids[]={TEXT("light_part_01384")'''
assert s.count(old)==1;s=s.replace(old,new)
target=D/'observer_r2.inl';assert not target.exists();target.write_bytes(s.encode())
p.write(p.E/'observer-correction.json',dict(cause='Disabled HandheldLight is attached to CrewCamera. Changing the permitted viewpoint changes its world transform; all recorded photometric properties remain identical.',source=p.ref(p.L/p.SOURCE/'Private/WayfarerCharacter.cpp'),failure=p.ref(p.E/'r1/720/phase-108.json'),fix='For this exact disabled, camera-attached torch only, compare local transform and unchanged visibility/properties/specular. All fixed lamps keep world-transform checks.',originalAssertionsRetained=True,gameSourceChanged=False,assetsChanged=False))
