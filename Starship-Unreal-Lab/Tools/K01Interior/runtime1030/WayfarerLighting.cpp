#include "WayfarerLighting.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Camera/CameraComponent.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Paths.h"

namespace WFLighting
{
static const TCHAR* const CabinFixtureIds[]={TEXT("00931"),TEXT("00947"),TEXT("00963"),TEXT("00979"),TEXT("00995"),TEXT("01238"),TEXT("01239"),TEXT("01315"),TEXT("01342"),TEXT("01384"),TEXT("01424"),TEXT("01558"),TEXT("01602"),TEXT("01646"),TEXT("02231"),TEXT("02238")};
FProfile ParseProfile(const FConfigFile& Config)
{
    FProfile Profile;
    auto Read=[&](const TCHAR* Key,float& Value){float Requested=Value;
        if(Config.GetFloat(TEXT("WayfarerLighting"),Key,Requested)&&FMath::IsFinite(Requested)&&Requested>=.25f&&Requested<=64.f)Value=Requested;};
    Read(TEXT("CabinIntensityScale"),Profile.CabinScale);Read(TEXT("StationIntensityScale"),Profile.StationScale);
    Config.GetBool(TEXT("WayfarerLighting"),TEXT("WorklightEnabled"),Profile.Worklight);
    Read(TEXT("CeilingIntensityScale"),Profile.CeilingScale);Read(TEXT("TaskIntensityScale"),Profile.TaskScale);
    Read(TEXT("AccentIntensityScale"),Profile.AccentScale);Read(TEXT("CockpitIntensityScale"),Profile.CockpitScale);
    auto Bounded=[&](const TCHAR* Key,float& Value,float Low,float High){float Requested=Value;
        if(Config.GetFloat(TEXT("WayfarerLighting"),Key,Requested)&&FMath::IsFinite(Requested)&&Requested>=Low&&Requested<=High)Value=Requested;};
    Bounded(TEXT("HangarCeilingIntensityScale"),Profile.HangarCeilingScale,.25f,2048.f);
    Bounded(TEXT("CabinSourceRadiusCm"),Profile.SourceRadius,0,25);
    Bounded(TEXT("CabinIndirectScale"),Profile.IndirectScale,1,2);
    Bounded(TEXT("CabinSpecularScale"),Profile.SpecularScale,.25f,1);
    Bounded(TEXT("ShadowContrast"),Profile.ShadowContrast,.65f,1);
    Bounded(TEXT("HighlightContrast"),Profile.HighlightContrast,.8f,1);
    Bounded(TEXT("BloomIntensity"),Profile.Bloom,0,.4f);
    for(const auto Id:CabinFixtureIds){
        const FString Part=FString(TEXT("part_"))+Id;float Requested=0;
        if(Config.GetFloat(TEXT("WayfarerLighting"),*(TEXT("FixtureScale_")+Part),Requested)&&FMath::IsFinite(Requested)&&Requested>=.25f&&Requested<=64.f)
            Profile.FixtureScales.Add(FName(*(TEXT("light_")+Part)),Requested);
    }
    return Profile;
}
ERole CabinRole(const AActor* Actor)
{
    if(!Actor||!Actor->ActorHasTag(TEXT("WayfarerLab"))||!Actor->ActorHasTag(TEXT("light")))return ERole::Unmanaged;
    auto Has=[&](const TCHAR* Id){return Actor->ActorHasTag(FName(Id));};
    if(Has(TEXT("light_part_00931"))||Has(TEXT("light_part_00947"))||Has(TEXT("light_part_00963"))||Has(TEXT("light_part_00979"))||Has(TEXT("light_part_00995")))return ERole::Ceiling;
    if(Has(TEXT("light_part_01384"))||Has(TEXT("light_part_01558"))||Has(TEXT("light_part_01602"))||Has(TEXT("light_part_01646")))return ERole::Task;
    if(Has(TEXT("light_part_01315"))||Has(TEXT("light_part_01342"))||Has(TEXT("light_part_01424")))return ERole::Accent;
    if(Has(TEXT("light_part_01238"))||Has(TEXT("light_part_01239"))||Has(TEXT("light_part_02231")))return ERole::Cockpit;
    if(Has(TEXT("light_part_02238")))return ERole::Entry;
    return ERole::Unmanaged;
}
float LampScale(const AActor* Actor,const FProfile& Profile)
{
    if(Actor&&Actor->ActorHasTag(TEXT("WorldRuntime"))){
        // 20.9 m high-bay fixtures need their own gain; low warehouse lamps and
        // cabin lights must not inherit it. SourceData/RuntimeWorld identifies
        // exactly four unchanged main fixtures at each of the three stations.
        static const TCHAR* const HighBay[]={TEXT("00454"),TEXT("00461"),TEXT("00488"),TEXT("00495"),TEXT("01180"),TEXT("01187"),TEXT("01214"),TEXT("01221"),TEXT("01906"),TEXT("01913"),TEXT("01940"),TEXT("01947")};
        if(Profile.HangarCeilingScale>0)for(const auto Id:HighBay)
            if(Actor->ActorHasTag(FName(*(FString(TEXT("light_wpart_"))+Id))))return Profile.HangarCeilingScale;
        return Profile.StationScale;
    }
    if(Profile.Worklight&&CabinRole(Actor)!=ERole::Unmanaged)
        for(const auto& Fixture:Profile.FixtureScales)if(Actor->ActorHasTag(Fixture.Key))return Fixture.Value;
    if(Profile.Worklight)switch(CabinRole(Actor)){
        case ERole::Ceiling:return Profile.CeilingScale;
        case ERole::Entry:case ERole::Task:return Profile.TaskScale;
        case ERole::Accent:return Profile.AccentScale;
        case ERole::Cockpit:return Profile.CockpitScale;
        default:break;
    }
    return Profile.CabinScale;
}
FProfile ReadProfileFile(const FString& FileName)
{
    FConfigFile Config;Config.Read(FileName);return ParseProfile(Config);
}
FProfile ReadProfile()
{
#if WITH_EDITOR
    // Read a fresh authoring config each Play/commandlet; GConfig caches defaults
    // for the editor lifetime. No campaign file, user config or live map is written.
    return ReadProfileFile(FPaths::ProjectConfigDir()/TEXT("DefaultGame.ini"));
#else
    if(GConfig)if(const auto Config=GConfig->FindConfigFile(GGameIni))return ParseProfile(*Config);
    return FProfile();
#endif
}
bool NormalizeImportedLights(UWorld* World,FString& Error)
{
    if(!World||!World->IsGameWorld()){Error=TEXT("灯光换算仅允许在运行世界执行。");return false;}
    static const FName Converted(TEXT("Wayfarer_RuntimePhotometry_v3"));
    const auto Profile=ReadProfile();
    TArray<UPointLightComponent*> Pending;
    for(TActorIterator<AActor> It(World);It;++It)
    {
        if(!It->ActorHasTag(TEXT("light"))||(!It->ActorHasTag(TEXT("WayfarerLab"))&&!It->ActorHasTag(TEXT("WorldRuntime"))))continue;
        auto Light=It->FindComponentByClass<UPointLightComponent>();if(!Light)continue; // exclude directional/sky lights
        if(Light->ComponentTags.Contains(Converted))continue;
        // Preflight the whole set: never rescale a new artist-authored physical light.
        if(Light->IntensityUnits!=ELightUnits::Unitless||Light->bUseInverseSquaredFalloff||!FMath::IsFinite(Light->Intensity)||Light->Intensity<0)
        {Error=TEXT("局部灯光单位已变更，请先检查迁移换算：")+It->GetName();return false;}
        Pending.Add(Light);
    }
    for(auto Light:Pending)
    {
        // Legacy import used source intensity * 1000 with NON-physical falloff.
        // URP uses 1 / distance_metres^2; Unreal Candelas supplies the matching
        // 100^2 centimetre correction in ComputeLightBrightness. Keeping unitless
        // 1000 here made whole rooms hundreds of times too bright at fixed exposure.
        const float SourceIntensity=Light->Intensity*.001f;
        Light->SetUseInverseSquaredFalloff(true);
        Light->SetIntensityUnits(ELightUnits::Candelas);
        // Numerical unit conversion alone was too dim in actual Play. Apply a
        // bounded, explicit readability profile while retaining physical falloff.
        // This is a visual candidate, not an assertion of Unity render parity.
        const float Scale=LampScale(Light->GetOwner(),Profile);
        Light->SetIntensity(SourceIntensity*Scale);
        const auto Role=CabinRole(Light->GetOwner());
        if(Profile.Worklight&&Role!=ERole::Unmanaged)
        {
            // Broad ceiling coverage and finite emitters: keep every fixture,
            // alert binding and shadow caster, instead of washing out the cabin.
            const bool Accent=Role==ERole::Accent;
            // The two maintenance-bay lamps hang 20 to 40 cm in front of the pump and power cabinets; their shadows
            // ringed every fitting in black on the bare wall. The bay's ceiling spot keeps casting.
            if(const auto Owner=Light->GetOwner())if(Owner->ActorHasTag(TEXT("light_part_01602"))||Owner->ActorHasTag(TEXT("light_part_01646"))){Light->SetCastShadows(false);Light->SetAttenuationRadius(FMath::Min(Light->AttenuationRadius,160.f));Light->SetIntensity(Light->Intensity*1.35f);} // 170 cm to the hold bulkhead: unshadowed, a longer reach lit the hold ceiling
            if(const auto* Fixture=Light->GetOwner()){
                if(Fixture->ActorHasTag(TEXT("light_part_01384"))){Light->SetIntensity(SourceIntensity*2.95f);Light->SetCastShadows(false);}
                if(Fixture->ActorHasTag(TEXT("light_part_00995"))){Light->SetCastShadows(false);Light->SetAttenuationRadius(FMath::Min(178.f,Light->AttenuationRadius));}
            }
            Light->SetSourceRadius(Accent?3.f:Profile.SourceRadius);
            Light->SetSoftSourceRadius(Accent?6.f:Profile.SourceRadius*2);
            Light->SetSpecularScale(Accent?1.f:Profile.SpecularScale);
            Light->SetIndirectLightingIntensity(Accent?1.f:Profile.IndirectScale);
            if(auto Spot=Cast<USpotLightComponent>(Light)){
                Spot->SetInnerConeAngle(FMath::Max(Spot->InnerConeAngle,50.f));
                Spot->SetOuterConeAngle(FMath::Max(Spot->OuterConeAngle,78.f));
            }
        }
        Light->ComponentTags.Add(Converted);
    }
    return true;
}
void ConfigureCrewView(UCameraComponent* Camera,bool FirstPerson)
{
    if(!Camera||!Camera->GetWorld()||!Camera->GetWorld()->IsGameWorld())return;
    const auto Profile=ReadProfile();const bool Enabled=Profile.Worklight&&FirstPerson;
    auto& P=Camera->PostProcessSettings;
    // Preserve global fixed exposure, material colors and screen text. Compress
    // only local scene contrast; the external inspection camera stays unchanged.
    P.bOverride_LocalExposureMethod=Enabled;P.LocalExposureMethod=ELocalExposureMethod::Bilateral;
    P.bOverride_LocalExposureShadowContrastScale=Enabled;P.LocalExposureShadowContrastScale=Profile.ShadowContrast;
    P.bOverride_LocalExposureHighlightContrastScale=Enabled;P.LocalExposureHighlightContrastScale=Profile.HighlightContrast;
    P.bOverride_LocalExposureDetailStrength=Enabled;P.LocalExposureDetailStrength=1;
    P.bOverride_BloomIntensity=Enabled;P.BloomIntensity=Profile.Bloom;
}
}
