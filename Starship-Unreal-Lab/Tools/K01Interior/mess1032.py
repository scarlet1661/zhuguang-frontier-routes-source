"""Patch only the private build. The rack transform is the origin of the mounted ship meshes."""
def stage(here,source,cpp):
    def patch(p,pairs):
        s=p.read_text(encoding='utf8')
        for key,value in pairs:
            assert s.count(key)==1,key
            s=s.replace(key,value)
        p.write_text(s,encoding='utf8')
    patch(source/'WayfarerCabinPresentation.h',[
        ('    int32 InstalledHelmModules()',"""    int32 AdjustMessWheel(FVector Eye,FVector Dir,int32 Step);
    TWeakObjectPtr<USceneComponent> MessDatum;
    TWeakObjectPtr<UStaticMeshComponent> WheelPage, WheelLight;
    uint64 LastWheelFrame=MAX_uint64;
    int32 InstalledHelmModules()""")])
    patch(source/'WayfarerKestrelHelm.cpp',[('                if(bHasCargoMount){\n                    C->SetVisibility',"""                if(S(D,"name")==TEXT("WheelPage")){MessDatum=Rack;WheelPage=C;}
                if(S(D,"name")==TEXT("WheelLight"))WheelLight=C;
                if(bHasCargoMount){
                    C->SetVisibility""")])
    patch(cpp,[
        ('#include "WayfarerCabinPresentation.h"','#include "WayfarerCabinPresentation.h"\n#include "Engine/World.h"\n#include "GameFramework/PlayerController.h"\n#include "InputCoreTypes.h"'),
        ('    SLATE_BEGIN_ARGS(SK01Mess1031)',"""    int32 Page=0, Level=4;
    SLATE_BEGIN_ARGS(SK01Mess1031)"""),
        ('auto Ink=[](const TCHAR* Hex){return FLinearColor(FColor::FromHex(Hex));};',"""auto Ink=[this](const TCHAR* Hex){auto C=FLinearColor(FColor::FromHex(Hex));const float B=.16f+.21f*Level;return FLinearColor(C.R*B,C.G*B,C.B*B,1.f);};"""),
        ('        Label(86,75,ModeText',"""        if(Page){
            Label(86,75,TEXT("货舱"),31,Sea,387);
            Label(968,75,PortName,31,Sea,400,true);
            Label(54,190,FString::Printf(TEXT("%d / %d U"),Occupied,Total),65,Paper,850);
            Label(54,348,TEXT("剩余舱容"),35,Paper,370);
            Label(968,348,FString::Printf(TEXT("%d U"),FMath::Max(0,Total-Occupied)),40,Paper,450,true);
        }else{
        Label(86,75,ModeText"""),
        ('        const int32 Segments=',"""        }
        for(int32 J=0;J<5;++J)Box(882+J*19,25,13,7,J<=Level?Sea:Rail);
        const int32 Segments="""),
        ('using namespace WFData;', (here/'wheel1032.inl').read_text()+'\nusing namespace WFData;'),
        ('    DeviceClock+=',"""    if(MessDatum.IsValid() && Game.Started && !Game.Paused && Game.Panel.IsEmpty() && LastWheelFrame!=GFrameCounter){
        if(auto* PC=GetWorld()->GetFirstPlayerController()){
            const int32 Step=int32(PC->WasInputKeyJustPressed(EKeys::MouseScrollUp))-int32(PC->WasInputKeyJustPressed(EKeys::MouseScrollDown));
            if(Step && !PC->bShowMouseCursor){
                LastWheelFrame=GFrameCounter;
                FVector Eye;FRotator Aim; PC->GetPlayerViewPoint(Eye,Aim);
                const auto& Xf=MessDatum->GetComponentTransform();
                AdjustMessWheel(Xf.InverseTransformPosition(Eye),Xf.InverseTransformVectorNoScale(Aim.Vector()),Step);
            }
        }
    }
    DeviceClock+=""")])
    patch(source/'HelmInstallAudit.inl',[('    Pilot.Camera->bUsePawnControlRotation=false;\n    Pilot.Camera->SetWorldLocationAndRotation(E,',"""    if(WarmFrames==0 && !R.FixtureDirectory.IsEmpty() && D->HasField(TEXT("wheelStep"))){
        const int32 Result=R.Cabin->AdjustMessWheel(E,(T-E).GetSafeNormal(),I(D,"wheelStep"));
        if(!Check(TEXT("mess control ray and state"),Result==I(D,"wheelResult")))return Finish(false);
    }
    Pilot.Camera->bUsePawnControlRotation=false;
    Pilot.Camera->SetWorldLocationAndRotation(E,""")])
