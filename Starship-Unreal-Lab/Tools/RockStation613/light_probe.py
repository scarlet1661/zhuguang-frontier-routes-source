"""Freeze the two representative ordinary player cameras and change only the existing fill light."""
import sys
from pathlib import Path
from candidate_review import game, observe_stop_request
from launch_channel import folder
from approach_light import out

private=game.lab/'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private'

def edit(name,raw):
    if name=='WayfarerPackageAudit.cpp':
        anchor=b'#include "WayfarerPackageAudit.h"'
        assert raw.count(anchor)==1
        return raw.replace(anchor,anchor+b'\n#include "Components/DirectionalLightComponent.h"')
    assert name=='WayfarerCavern613Audit.inl'
    source=raw.decode('utf8').replace('\r\n','\n')
    def sub(old,new):
        nonlocal source
        assert source.count(old)==1,old
        source=source.replace(old,new)
    sub('static FString File;', '''static FString File;
    static UDirectionalLightComponent *Fill=nullptr,*Sun=nullptr;
    static float OriginalAngle=0;
    static FQuat OriginalRotation;
    static int Variant=0;
    const TCHAR* Variants[]={TEXT("baseline"),TEXT("broad"),TEXT("sun-aligned"),TEXT("no-fill-shadow")};
    auto Apply=[&](int V){
        Fill->SetCastShadows(V!=3);
        Fill->SetLightSourceAngle(V==1?18.f:OriginalAngle);
        Fill->SetWorldRotation(V==2?Sun->GetComponentQuat():OriginalRotation);
    };''')
    sub('ActionsDone=true;', '''for(TActorIterator<AActor> It(R.GetWorld());It;++It){
            auto* L=It->FindComponentByClass<UDirectionalLightComponent>();
            if(L&&It->GetName()==TEXT("DirectionalLight_1"))Fill=L;
            if(L&&It->GetName()==TEXT("DirectionalLight_0"))Sun=L;
        }
        if(!Fill||!Sun||!Fill->CastShadows||Fill->Mobility!=EComponentMobility::Movable)return End(false,TEXT("unexpected cave fill"));
        OriginalRotation=Fill->GetComponentQuat();OriginalAngle=Fill->LightSourceAngle;
        ActionsDone=true;''')
    sub('if(!WaitingImage){','if(Frame==0||Frame==2){++Frame;Settle=0;return {};}\n    if(!WaitingImage){')
    sub('File=FString(Names[Frame])+TEXT(".png");','File=FString(Names[Frame])+TEXT("-")+Variants[Variant]+TEXT(".png");')
    sub('{"fov",Pilot.Camera->FieldOfView}', '''{"fov",Pilot.Camera->FieldOfView},{"fillAngle",Fill->LightSourceAngle},{"sunRot",Sun->GetComponentRotation().ToString()},
            {"fillRot",Fill->GetComponentRotation().ToString()},{"fillIntensity",Fill->Intensity},{"fillCasts",bool(Fill->CastShadows)}''')
    sub('++Frame;Settle=0;WaitingImage=false;', '''WaitingImage=false;
    if(++Variant<4){Apply(Variant);Settle=1;return {};}
    Apply(0);Variant=0;
    if(Frame==3)return End(true,TEXT("cavern fill restored"));
    ++Frame;Settle=0;''')
    return source.encode('utf8')

def build():
    sys.path.insert(0,str(game.lab/'Tools/Patrol334'))
    import flight_audit as b
    b.OUT=out/'build'
    b.OUT.mkdir(exist_ok=True)
    assert not (b.OUT/'build.json').exists()
    b.build(prepare=lambda:None,audit=private/'WayfarerPatch323Audit.inl',edit_names={'WayfarerCavern613Audit.inl','WayfarerPackageAudit.cpp'},
            edit_source=edit,marker='cavern fill restored')

def capture():
    binary=out/'build'/game.exe.name
    receipt=game.read(out/'build/build.json')
    assert receipt['hostRestored'] and game.digest(binary)==receipt['sha']
    game.capture('Cavern613',binary=binary,folder=out/'720',bundle_dir=folder/'bundle',height=720)

def route_audit(name,raw):
    if name=='WayfarerPackageAudit.cpp':return edit(name,raw)
    s=raw.decode('utf8').replace('\r\n','\n')
    s=s.replace('static FString File;', '''static FString File;
    static UDirectionalLightComponent *Fill=nullptr,*Sun=nullptr;
    static FQuat HubFill;''')
    s=s.replace('ActionsDone=true;', '''for(TActorIterator<AActor> It(R.GetWorld());It;++It){
            auto* L=It->FindComponentByClass<UDirectionalLightComponent>();
            if(It->GetFName()==TEXT("DirectionalLight_1"))Fill=L;
            if(It->GetFName()==TEXT("DirectionalLight_0"))Sun=L;
        }
        if(!Fill||!Sun||!R.Stations->HasMineCavern())return End(false,TEXT("cavern light inputs missing"));
        HubFill=Fill->GetRelativeRotation().Quaternion();
        ActionsDone=true;''')
    s=s.replace('if(!View)return End', '''if(!Fill->GetForwardVector().Equals(Sun->GetForwardVector(),1.e-5))return End(false,TEXT("mine fill misaligned"));
        if(!View)return End''')
    s=s.replace('return End(true,TEXT("returned to hub"));','return End(Fill->GetRelativeRotation().Quaternion().Equals(HubFill,1.e-5),TEXT("returned to hub; original fill checked"));')
    s=s.replace('{"fov",Pilot.Camera->FieldOfView}', '{"fov",Pilot.Camera->FieldOfView},{"sunRot",Sun->GetComponentRotation().ToString()},{"fillRot",Fill->GetComponentRotation().ToString()}')
    return s.encode('utf8')

integrated=out/'site-aligned'

def build_route():
    sys.path.insert(0,str(game.lab/'Tools/Patrol334'))
    import flight_audit as b
    b.OUT=integrated/'build'
    b.OUT.mkdir(exist_ok=True,parents=True)
    assert not (b.OUT/'build.json').exists()
    b.build(prepare=lambda:None,audit=private/'WayfarerPatch323Audit.inl',edit_names={'WayfarerCavern613Audit.inl','WayfarerPackageAudit.cpp'},
            edit_source=route_audit,marker='original fill checked')

def fly_route(height):
    binary=integrated/'build'/game.exe.name
    assert game.digest(binary)==game.read(integrated/'build/build.json')['sha']
    game.capture('Cavern613',binary=binary,folder=integrated/str(height),bundle_dir=folder/'bundle',height=height)

if __name__=='__main__':
    observe_stop_request()
    {'build':build,'capture':capture,'route-build':build_route,'route-720':lambda:fly_route(720),
     'route-1080':lambda:fly_route(1080)}[sys.argv[1]]()
