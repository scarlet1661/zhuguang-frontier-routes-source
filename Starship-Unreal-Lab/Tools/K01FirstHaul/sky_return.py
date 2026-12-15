"""Model cool daylight scattered back from the optically thick cloud field.
Only the agricultural site's outdoor objects use this lighting channel.
Neither the real sun nor the ship's movable light and window layers change."""
def apply(read,write,unit,patch,version):
    name='WayfarerSurfaceArt.cpp'
    s=read(name)
    first,rest=s.split('\n',1)
    assert first.startswith('#include ')
    s=first+'\n#include "Components/DirectionalLightComponent.h"\n'+rest
    # Add after building the visible terrain. Its parent is part of the
    # stellar context visibility switch (including skip and reload).
    k='    if(!IsRunningCommandlet()&&FSlateApplication::IsInitialized())for(int P=0;P<2;P++)for(int N:{4,6,7,8}){'
    s=patch(s,k,'''    if(!IsRunningCommandlet()&&FSlateApplication::IsInitialized()){
        auto* Ground=SurfaceRoots.FindChecked(Ports[0]).Get();
        int32 Registered=0;
        for(USceneComponent* C:Ground->GetAttachChildren()){
            if(!C||!(C->ComponentHasTag(TEXT("GroundProduction"))||C->ComponentHasTag(TEXT("SurfaceRail"))||
                    C->ComponentHasTag(TEXT("LocalCatchment"))))continue;
            if(auto* M=Cast<UPrimitiveComponent>(C)){M->SetLightingChannels(true,false,true);++Registered;}
        }
        if(Registered!=3)return false;
        for(int N:{0,1,2,3,5})SurfaceVisuals[N]->SetLightingChannels(true,false,true);
        auto* Bounce=NewObject<UDirectionalLightComponent>(this,TEXT("QingheOvercast"));
        if(!Bounce)return false;
        AddInstanceComponent(Bounce);
        Bounce->SetMobility(EComponentMobility::Movable);
        Bounce->SetupAttachment(Ground);
        Bounce->ComponentTags.Add(TEXT("FieldDaylight"));
        Bounce->SetLightingChannels(false,false,true);
        Bounce->SetAtmosphereSunLight(false);
        Bounce->SetCastShadows(false);
        Bounce->SetVolumetricScatteringIntensity(0.f);
        Bounce->SetIndirectLightingIntensity(0.f);
        Bounce->SetSpecularScale(.074f);
        Bounce->SetRelativeRotation(FVector(.736,.428,-.546).Rotation());
        Bounce->SetLightColor(FLinearColor(.655f,.831f,1.f));
        Bounce->SetIntensity(.561f);
        Bounce->RegisterComponent();
        if(!Bounce->IsRegistered())return false;
    }
'''+k)
    write(name,s)
    name='WayfarerFlightVisuals.cpp'
    k='if(!L->IsVisible()||L->Intensity<=0)continue;'
    write(name,patch(read(name),k,'if(!L->IsVisible()||L->Intensity<=0||L->ComponentHasTag(TEXT("FieldDaylight")))continue;'))
