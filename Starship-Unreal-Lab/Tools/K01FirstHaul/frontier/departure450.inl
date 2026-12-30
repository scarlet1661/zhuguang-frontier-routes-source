// Short port visits use few of the thousands of default compute pipelines.
// Keep the normal material/mesh precache. Avoid submitting global work that
// RHI shutdown would otherwise have to wait for after a successful save.
#if PLATFORM_WINDOWS && UE_BUILD_SHIPPING && !WITH_EDITOR
#include "Misc/DelayedAutoRegister.h"
#include "HAL/IConsoleManager.h"
#include "Misc/Paths.h"

static FDelayedAutoRegisterHelper WayfarerGlobalPipelines450(EDelayedRegisterRunPhase::PreRHIInit, []()
{
    if(IsRunningCommandlet() || !GConfig)return;
    const TCHAR* Key = TEXT("r.PSOPrecache.GlobalShaders");
    auto* Mode = IConsoleManager::Get().FindConsoleVariable(Key);
    if(!Mode || Mode->GetInt()!=1 || (Mode->GetFlags() & ECVF_SetByMask)!=ECVF_SetBySystemSettingsIni)return;
    // Do not replace an explicit per-profile choice, even if it equals the
    // stock BaseWindowsEngine.ini value. Never modify the config on disk.
    const auto File = FPaths::GeneratedConfigDir()/TEXT("Windows/Engine.ini");
    if(FPaths::FileExists(File)){
        FConfigFile Saved;
        Saved.Read(File);
        FString Value;
        if(Saved.GetString(TEXT("SystemSettings"),Key,Value) ||
           Saved.GetString(TEXT("ConsoleVariables"),Key,Value))return;
    }
    Mode->Set(0, ECVF_SetBySystemSettingsIni);
});
#endif
