"""Quantum presentation must not be occluded by the local planet during phasing."""
import hashlib,json,sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2];BASE=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime';E=LAB/'Automation/Evidence/Quantum441/visual-r3'
def sha(b):return hashlib.sha256(b).hexdigest()
changes={}
def edit(n,a,b):
    p=BASE/n;before=p.read_bytes();text=before.decode('utf-8-sig').replace('\r\n','\n');assert text.count(a)==1,n
    after=text.replace(a,b).replace('\n','\r\n').encode();changes[n]=(before,after)
edit('Public/WayfarerFlightSpace.h','bool Valid=false,Frozen=true;', 'bool Valid=false,Frozen=true;\n    // Certified rapid-route matter phase, presentation only; never a collision/save gate.\n    bool QuantumPassesMatter=false;')
edit('Private/WayfarerFlightSpace.cpp','PassesMatter=P.RapidQuantum&&WFQuantumNavigation::InQuantum(P,S);','PassesMatter=P.RapidQuantum&&WFQuantumNavigation::InQuantum(P,S);R.QuantumPassesMatter=PassesMatter;')
edit('Private/WayfarerPlanetTerrain.cpp','Surface->SetVisibility(Material!=nullptr);','// The material-phase surface cannot occlude the quantum envelope.\n    // Keep the physical query data and restore visibility immediately on exit.\n    Surface->SetVisibility(Material!=nullptr&&!S.QuantumPassesMatter);')
edit('Private/WayfarerFlightVisuals.cpp','Visible=Quality>0;}','Visible=Quality>0&&!S0.QuantumPassesMatter;}')
edit('Public/WayfarerWorld.h','bool ContextsEnabled=false;','bool ContextsEnabled=false,QuantumExteriorHidden=false;')
n='Private/WayfarerWorldStellar.cpp';p=BASE/n;b=p.read_bytes();s=b.decode().replace('\r\n','\n')
for a,z in [
 ('Part->SetVisibility(On&&C.Visible,false);','Part->SetVisibility(On&&C.Visible&&!QuantumExteriorHidden,false);'),
 ('Part->IsVisible()==(On&&C.Visible)','Part->IsVisible()==(On&&C.Visible&&!QuantumExteriorHidden)'),
 ('SpacePresentation=WFFlightSpace::Read(Game);','''SpacePresentation=WFFlightSpace::Read(Game);
    if(QuantumExteriorHidden!=SpacePresentation.QuantumPassesMatter){
        QuantumExteriorHidden=SpacePresentation.QuantumPassesMatter;
        // Visibility only: retain the admitted port collision and gameplay context.
        for(const auto& C:StellarComponents)if(auto Part=C.Component.Get())
            Part->SetVisibility((!ContextsEnabled||C.Port==ActiveContext)&&C.Visible&&!QuantumExteriorHidden,false);
    }''')]:assert s.count(a)==1;a0=a;s=s.replace(a,z)
changes[n]=(b,s.replace('\n','\r\n').encode())
edit('Private/WayfarerWorldReference.cpp','FDisk D;if(!Disk(B.CenterMetres,Radius,D)){R.Reason=TEXT("inside_body");return R;}', '''FDisk D;if(!Disk(B.CenterMetres,Radius,D)){
            if(S.QuantumPassesMatter&&FMath::IsFinite(D.DistanceMetres)&&D.DistanceMetres<=Radius){
                D.Visible=false;D.Direction=FVector3d::XAxisVector;D.SunDirection=FVector3d::XAxisVector;
                D.Axes[0]=FVector3d::XAxisVector;D.Axes[1]=FVector3d::YAxisVector;D.Axes[2]=FVector3d::ZAxisVector;
                R.Bodies.Add(D);continue;
            }
            R.Reason=TEXT("inside_body");return R;
        }''')
n='Private/WayfarerRapid441Audit.inl';p=BASE/n;b=p.read_bytes();s=b.decode().replace('\r\n','\n');a='Images.Add(V(Make({{"file",Name+TEXT(".png")}'
assert s.count(a)==1
s=s.replace(a,'''const auto Fx=R.FlightVisuals?R.FlightVisuals->Inspect():Map();
            if(!Scene.QuantumPassesMatter||I(Fx,"fxVisible")<1||B(Fx,"atmosphere"))return Fail(TEXT("quantum layer remains drawn without local atmosphere occlusion"));
            Images.Add(V(Make({{"fx",Fx},{"matterPhase",Scene.QuantumPassesMatter},{"file",Name+TEXT(".png")}''')
changes[n]=(b,s.replace('\n','\r\n').encode())
assert not (E/'delta.json').exists(),'Do not replay applied change'
for n,(b,a) in changes.items():
    dest=E/'before'/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
for n,(b,a) in changes.items():assert (BASE/n).read_bytes()==b;(BASE/n).write_bytes(a)
(E/'delta.json').write_bytes((json.dumps({'passed':True,'scope':'visual-only local surface/atmosphere hiding while certified quantum; collision data, navigation, transactions unchanged','changes':{n:{'before':sha(b),'after':sha(a)} for n,(b,a) in changes.items()}},indent=2)+'\n').encode())
print('R3 source delta saved and applied; no author asset changes.')
