"""Compose the accepted vessel into the normal runtime; never edit frozen art."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel462'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'

def build():
    data={p.relative_to(L/'Tools/Vessel461/candidate').as_posix():p.read_text('utf8') for p in (L/'Tools/Vessel461/candidate').rglob('*') if p.is_file()}
    def edit(n,a,b):
        if n not in data:data[n]=(SRC/n).read_text('utf-8-sig')
        assert data[n].count(a)==1,(n,a)
        data[n]=data[n].replace(a,b,1)
    h='Public/WayfarerGameRuntime.h';c='Private/WayfarerGameRuntime.cpp'
    edit(h,'class AWayfarerMechanisms;','class FWayfarerVesselBinding;\nclass AWayfarerMechanisms;')
    edit(h,'    AWayfarerGameRuntime();','''    AWayfarerGameRuntime();
    virtual ~AWayfarerGameRuntime() override;
    UPROPERTY(EditAnywhere,Category="Migration") FString VesselBindingData;
    TSharedPtr<FWayfarerVesselBinding> VesselBinding;
    bool InitializeVesselPresentation();
    bool SwitchVesselPresentation(const WFData::Map& Quote);
    bool VesselStowed() const;
    bool VesselBoardingReady() const;
    float VesselBoardingExtension() const;''')
    edit(c,'#include "WayfarerGameRuntime.h"','#include "WayfarerGameRuntime.h"\n#include "WayfarerVesselBinding.h"')
    edit(c,'void AWayfarerGameRuntime::BeginPlay()', 'AWayfarerGameRuntime::~AWayfarerGameRuntime()=default;\nvoid AWayfarerGameRuntime::BeginPlay()')
    edit(c,'    Deactivated=FCoreDelegates::ApplicationWillDeactivateDelegate.AddUObject(this,&AWayfarerGameRuntime::LoseFocus);return true;', '''    if(!InitializeVesselPresentation()){Game.Reset();return false;}
    Game->VesselSwitch=[this](const Map& Quote){return SwitchVesselPresentation(Quote);};
    Deactivated=FCoreDelegates::ApplicationWillDeactivateDelegate.AddUObject(this,&AWayfarerGameRuntime::LoseFocus);return true;''')
    edit(c,'    ApplyFlightProfile();\n}', '    ApplyFlightProfile();\n    if(VesselBinding&&VesselBinding->IsC03())VesselBinding->PlacePlayer();\n}')
    edit(c,'Ship->Stowed(),Manual,Vertical','VesselStowed(),Manual,Vertical')
    edit(c,'Ship->BoardingReady());Cargo->SetSessionState','VesselBoardingReady());Cargo->SetSessionState')
    edit(c,'Game->TickCargo(Delta,VesselBoardingReady());Cargo->SetSessionState', '''const auto WorldFeet=Game->Feet;
    if(VesselPlayerRoot.IsValid()){const auto Local=VesselPlayerRoot->GetComponentTransform().InverseTransformPosition(AWayfarerMechanisms::Unity(WorldFeet.X,WorldFeet.Y,WorldFeet.Z));Game->Feet=FVector3f(Local.Y,Local.Z,Local.X)*.01f;}
    Game->TickCargo(Delta,VesselBoardingReady());Game->Feet=WorldFeet;Cargo->SetSessionState''')
    edit(c,'    Game->TickDrivePatch(Delta);','    if(VesselBinding)VesselBinding->UpdateBerthReference();\n    Game->TickDrivePatch(Delta);')
    edit(c,'Ship->Advance(Delta,&Feet,Engineer?&CrewFeet:nullptr);','if(VesselBinding&&VesselBinding->IsC03())VesselBinding->Advance(Delta);else Ship->Advance(Delta,&Feet,Engineer?&CrewFeet:nullptr);')
    edit(c,'Cargo->Apply();Ship->SetDocked(!Game->Flight.State.Dock.IsEmpty());Ship->SetLanding(LandingRequired());', 'Cargo->Apply();if(!VesselBinding||!VesselBinding->IsC03()){Ship->SetDocked(!Game->Flight.State.Dock.IsEmpty());Ship->SetLanding(LandingRequired());}')
    edit(c,'if(Game&&Game->Started&&!IsRunningCommandlet()){','if(Game&&Game->Started&&!IsRunningCommandlet()&&(!VesselBinding||!VesselBinding->IsC03())){')
    edit(c,'    if(Worker&&Worker->Initialize(this)){','    if(Worker&&VesselBinding)VesselBinding->ConfigureEngineer(*Worker);\n    if(Worker&&Worker->Initialize(this)){')
    edit(c,'Ship?Ship->GetExtension():-1);RefreshInput();','VesselBoardingExtension());RefreshInput();')
    edit(c,'Game.Reset();Save.Reset();Super::EndPlay(Reason);','VesselBinding.Reset();Game.Reset();Save.Reset();Super::EndPlay(Reason);')
    edit('Public/WayfarerGameplay.h','    bool SwitchVessel(const WFData::Map& Quote);','    TFunction<bool(const WFData::Map&)> VesselSwitch;\n    bool SwitchVessel(const WFData::Map& Quote);')
    edit('Private/WayfarerGameplay.cpp','if(!RemoteServices()||Cargo.Busy())return false;auto R=Session.SwitchVessel(Quote);','if(!RemoteServices()||Cargo.Busy())return false;if(VesselSwitch)return VesselSwitch(Quote);auto R=Session.SwitchVessel(Quote);')
    edit('Public/WayfarerEngineerPawn.h','    bool AdvanceTransit(float Delta,const FVector& FeetTarget);','    void RebaseCabinHeight(double DeltaCm);\n    bool AdvanceTransit(float Delta,const FVector& FeetTarget);')
    edit('Public/WayfarerRobotGround.h','        bool Flat(const FVector& XY,double Radius=34) const;','        bool Flat(const FVector& XY,double Radius=34) const;\n        void ShiftHeight(double DeltaCm);')
    data['Private/WayfarerRobotGround.cpp']+='''
void WFRobotGround::FSurface::ShiftHeight(double DeltaCm)
{
    const FVector D(0,0,DeltaCm);SurfaceArea=SurfaceArea.ShiftBy(D);
    for(auto& T:Triangles){T.A+=D;T.B+=D;T.C+=D;T.Bounds=T.Bounds.ShiftBy(D);}
    // XY cell membership is unchanged by a pure height-reference shift.
}
'''
    data['Private/WayfarerEngineerPawn.cpp']+='''
void AWayfarerEngineerPawn::RebaseCabinHeight(double DeltaCm)
{
    const FVector D(0,0,DeltaCm);
    CabinHome+=D;RobotHome+=D;Goal+=D;WorkPoint+=D;
    WalkArea=WalkArea.ShiftBy(D);SurfaceArea=SurfaceArea.ShiftBy(D);
    for(auto& Point:Route)Point+=D;
    if(RobotGround)RobotGround->ShiftHeight(DeltaCm);
    AddActorWorldOffset(D,false,nullptr,ETeleportType::TeleportPhysics);
    // A reference-frame change is not travelled distance or wheel rotation.
    RobotState.Observe(Feet(),GetActorRotation().Yaw,0,true);ApplyRobotPose();
}
'''
    edit('Public/WayfarerCargoPresentation.h','    void Sync(const WFData::Map& State);','''    // The coordinator prevalidates the replacement model before committing a switch.
    void AdoptVessel(FWayfarerCargo&& Replacement,const WFData::Map& Value,AWayfarerMechanisms* Legacy,WFVesselInterior::FScene* Scene);
    FWayfarerCargo KestrelModel(const WFData::Map& Value) const;
    void Sync(const WFData::Map& State);''')
    data['Private/WayfarerCargoPresentation.cpp']+='''
FWayfarerCargo AWayfarerCargoPresentation::KestrelModel(const Map& Value) const
{
    FWayfarerCargo Result;const auto Slots=A(M(Data,"motion"),"cargoSlots");
    for(int J=0;J<5;++J){const auto P=Vector(A(M(Slots[J]->AsObject(),"home"),"position"));Result.Homes[J]=FVector3f(P.X,P.Y,-P.Z);}
    Result.Sync(Value);return Result;
}
void AWayfarerCargoPresentation::AdoptVessel(FWayfarerCargo&& Replacement,const Map& Value,AWayfarerMechanisms* Legacy,WFVesselInterior::FScene* Scene)
{
    for(auto C:Bays)Erase(C);Bays.Empty();BayKeys.Empty();for(auto C:Received)Erase(C);Received.Empty();
    Erase(Carrier);Carrier=nullptr;CarrierKey.Empty();Interior=Scene;Ship=Legacy;
    Model=MoveTemp(Replacement);State=Clone(Value);SurfaceReady=false;LastWheelSupport.Reset();SurfaceWheelTravel=0;RigError.Empty();Apply();
}
'''
    edit('Public/WayfarerWorld.h','    FBox NavigationHull() const {return SurfaceHull;}','''    FBox NavigationHull() const {return SurfaceHull;}
    void SetVesselNavigationHull(const FBox& Bounds,const AActor* Ignore);
    double VesselFloor(const FString& PortId) const;''')
    data['Private/WayfarerSurfacePort.cpp']=(SRC/'Private/WayfarerSurfacePort.cpp').read_text('utf-8-sig')+'''
void AWayfarerWorld::SetVesselNavigationHull(const FBox& Bounds,const AActor* Ignore)
{
    check(SurfaceHullReady&&Bounds.IsValid);SurfaceHull=Bounds;
    if(Ignore)SurfaceQuery.AddIgnoredActor(Ignore);
}
double AWayfarerWorld::VesselFloor(const FString& PortId) const
{
    for(auto C:SurfaceContacts)if(C&&C->ComponentHasTag(TEXT("SurfacePad"))&&C->ComponentHasTag(FName(*PortId)))return C->GetRelativeLocation().Z+25;
    if(PortId==TEXT("outer_hub")&&!OuterContacts.IsEmpty())return OuterContacts[0]->GetRelativeLocation().Z+25;
    return -163.5; // Existing native hangar datum, MAIN457.
}
'''
    for name,source in data.items():
        p=T/'candidate'/name;p.parent.mkdir(parents=True,exist_ok=True);b=source.encode()
        if not p.exists() or p.read_bytes()!=b:p.write_bytes(b)
    for p in (T/'implementation').rglob('*'):
        if p.is_file():
            q=T/'candidate'/p.relative_to(T/'implementation');q.parent.mkdir(parents=True,exist_ok=True)
            if not q.exists() or q.read_bytes()!=p.read_bytes():q.write_bytes(p.read_bytes())
    binding=dict(schema='vessel-runtime/1',scene=read(L/'Automation/Evidence/Vessel461/scene.json'),routes=read(L/'Automation/Evidence/Vessel455/routes.json'),instruments=read(L/'Automation/Evidence/Vessel460/bindings.json'))
    write(E/'bindings.json',binding)
    write(E/'candidate.json',dict(task='MAIN462',installed=False,changes={p.relative_to(T/'candidate').as_posix():sha(p) for p in (T/'candidate').rglob('*') if p.is_file()}))
if __name__=='__main__':build()
