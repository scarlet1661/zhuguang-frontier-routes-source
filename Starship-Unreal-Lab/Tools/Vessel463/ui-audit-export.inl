// Test-host only: no native window, pointer input or alternate transaction path.
#include "Null/NullApplication.h"
#include "Modules/ModuleManager.h"
#include "Interfaces/ISlateNullRendererModule.h"
WAYFARERRUNTIME_API WFData::Map Vessel463Widget(AWayfarerGameRuntime* Runtime,const FString& Command){
    static TSharedPtr<SWayfarerClient> Widget;
    static bool OwnSlate=false;
    if(!Runtime){Widget.Reset();if(OwnSlate){FSlateApplication::Shutdown();OwnSlate=false;}return WFData::Make();}
    if(!Widget){
        OwnSlate=!FSlateApplication::IsInitialized();
        if(OwnSlate){FSlateApplication::Create(MakeShareable(FNullApplication::CreateNullApplication()));FSlateApplication::Get().InitializeRenderer(FModuleManager::LoadModuleChecked<ISlateNullRendererModule>("SlateNullRenderer").CreateSlateNullRenderer());}
        auto Font=LoadObject<UFont>(nullptr,TEXT("/Game/Wayfarer/Runtime/FreightArt132/HarmonyOSSans.HarmonyOSSans"));
        Widget=SNew(SWayfarerClient).Runtime(Runtime).Font(Font);
    }
    return Widget->ShipyardAudit463(Command);
}
