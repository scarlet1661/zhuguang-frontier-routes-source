"""Keep dashboard state on live instruments and let the physical insert describe the lift."""
def install(read,write,patch):
    f='WayfarerKestrelHelm.cpp'
    s=patch(read(f),'#include "Engine/StaticMesh.h"','#include "Engine/StaticMesh.h"\n#include "Engine/Texture2D.h"')
    s=patch(s,'    const TMap<FString,FString> LCDKeys=', '''    // Original paper is shared by the flight slip and a pocket notebook.
    // Rebind the ink only. Preserve both meshes, pressure clips, UV, roughness
    // and weave. A fixed route on either object contradicts the selected port.
    auto* DeckPrint=LoadObject<UTexture2D>(nullptr,TEXT("/Game/FirstHaulSlip/T_DeckClear.T_DeckClear"));
    if(!DeckPrint){ UE_LOG(LogTemp,Error,TEXT("K01 printed slip missing"));return false; }
    int32 BoundSlips=0;
    const TMap<FString,FString> LCDKeys=''')
    s=patch(s,'        if(const auto* Key=LCDKeys.Find(','''        for(int32 Slot=0;Slot<C->GetNumMaterials();++Slot){
            auto* Paper=C->GetMaterial(Slot);
            if(!Paper||Paper->GetFName()!=FName(TEXT("MI_Field_matt_rag_paper_df9a96b")))continue;
            auto* Ink=C->CreateDynamicMaterialInstance(Slot);
            if(!Ink)return false;
            Ink->SetTextureParameterValue(TEXT("BaseColor"),DeckPrint);
            UTexture* Check=nullptr;
            if(!Ink->GetTextureParameterValue(FMaterialParameterInfo(TEXT("BaseColor")),Check)||Check!=DeckPrint)return false;
            ++BoundSlips;
        }
        if(const auto* Key=LCDKeys.Find(''')
    last='            HelmLCDs.FindOrAdd(*Key).Face=Material;\n        }\n    }'
    s=patch(s,last,last+'\n    if(BoundSlips!=2){ UE_LOG(LogTemp,Error,TEXT("K01 printed slip count %d"),BoundSlips);return false; }')
    write(f,s)

def release(read,write,patch):
    f='WayfarerCharacter.h'
    s=patch(read(f),'    float BoardChrome() const {','''    bool LeavingChair() const {return StepThrough&&!External&&!Seated&&StepProgress>.79;}
    bool ChangingChair() const {return StepThrough&&!External;}
    float BoardChrome() const {
        if(LeavingChair())return float(FMath::SmoothStep(.79,1.,StepProgress));''')
    write(f,s)
    f='WayfarerClientHUD.cpp'
    s=patch(read(f),'    void RefreshStructure(){','''    bool KeepFlightForFade() const{
        return Runtime.IsValid()&&Runtime->Game&&Runtime->Player&&Runtime->Player->LeavingChair()&&
            !Runtime->Game->Paused&&Runtime->Game->Panel.IsEmpty()&&!Runtime->Game->ReportOpen&&
            Runtime->Game->StationService.IsEmpty()&&Bench==EBench::Helm&&!ExtraServices&&!DetailsVisible;
    }
    void RefreshStructure(){
        if(KeepFlightForFade())return;''')
    s=patch(s,'''    void Rebuild()
    {
        if(!Runtime.IsValid()''','''    void Rebuild()
    {
        if(KeepFlightForFade())return;
        if(!Runtime.IsValid()''')
    s=patch(s,'''            const float StepAlpha=QuietStep?Runtime->Player->BoardChrome():1.f;
            if(StepAlpha<1.f||Root->GetRenderOpacity()<1.f){''','''            const bool Residual=KeepFlightForFade();
            const float StepAlpha=Residual?FMath::Min(Root->GetRenderOpacity(),Runtime->Player->BoardChrome()):
                QuietStep&&SessionView.StationService.IsEmpty()?(Runtime->Player->LeavingChair()?0.f:Runtime->Player->BoardChrome()):1.f;
            if(Residual||StepAlpha<1.f||Root->GetRenderOpacity()<1.f){''')
    s=patch(s,'Root->SetVisibility(StepAlpha<.5f?', 'Root->SetVisibility(Residual||StepAlpha<.5f?')
    write(f,s)
    f='WayfarerWorkbench298.inl'
    s=patch(read(f),'    bool WorkbenchInput(FKey Key,bool Repeat=false){','''    bool BlockSeatCommand()const{
        if(!Runtime.IsValid()||!Runtime->Player||!Runtime->Game||Runtime->Game->Paused)return false;
        auto* Crew=Runtime->Player.Get();
        return Crew->ChangingChair()&&(!Crew->Seated||Crew->BoardChrome()<.5f)&&Bench==EBench::Helm&&!ExtraServices;
    }
    bool WorkbenchInput(FKey Key,bool Repeat=false){
        if(Key==EKeys::C&&BlockSeatCommand())return true;''')
    s=patch(s,'.OnClicked_Lambda([Click](){Click();return FReply::Handled();})',
        '.OnClicked_Lambda([this,Click](){if(!BlockSeatCommand())Click();return FReply::Handled();})')
    write(f,s)
    f='WayfarerCharacter.cpp'
    s=patch(read(f),'void AWayfarerCharacter::Travel(){if(!RouteWorkbenchKey', '''void AWayfarerCharacter::Travel(){
        if(ChangingChair()&&(!Seated||BoardChrome()<.5f))return;
        if(!RouteWorkbenchKey''')
    write(f,s)
