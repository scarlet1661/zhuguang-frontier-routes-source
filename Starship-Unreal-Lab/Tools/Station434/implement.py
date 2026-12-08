"""Apply the bounded station-service adapter; preserve existing source before editing."""
import sys
from pathlib import Path
LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import write,sha
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
OUT=LAB/'Automation/Evidence/Station434'

def edit(name,changes):
    p=SRC/name;raw=p.read_bytes();text=raw.decode('utf-8-sig').replace('\r\n','\n')
    old=text
    for a,b in changes:
        assert text.count(a)==1,(name,a[:100],text.count(a))
        text=text.replace(a,b)
    backup=OUT/'before'/name
    assert not backup.exists(),name
    backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(raw)
    p.write_bytes(text.replace('\n','\r\n').encode('utf-8'))
    return {'path':name,'before':sha(backup),'after':sha(p)}

def main():
    result=[]
    result.append(edit('Public/WayfarerWorld.h',[
        ('    bool ConfigureOuterRegionArt();','    bool ConfigureOuterRegionArt();\n    bool ConfigureStationInterior();\n    bool EnableStationInteriorCandidate(const WFData::Map& Data);\n    bool StationServicePoint(const FString& Id,FVector& Point,FVector& Normal) const;\n    bool StationServiceReach(const FString& Id,const FVector& Eye) const;\n    WFData::Map AuditStationInterior() const;'),
        ('    bool OuterArtFromRelease=false;','    bool OuterArtFromRelease=false;\n    UPROPERTY() TObjectPtr<USceneComponent> StationInteriorRoot;\n    UPROPERTY() TArray<TObjectPtr<USceneComponent>> StationInteriorParts;')]))
    result.append(edit('Public/WayfarerGameplay.h',[
        ('    FString Panel,Message;','    FString Panel,Message;\n    // Transient physical-counter access. Never saved as a player position.\n    FString StationService;'),
        ('    void ClosePanel(){Panel.Empty();ClearPresentationCue();}','    void ClosePanel(){Panel.Empty();StationService.Empty();ClearPresentationCue();}')]))
    result.append(edit('Private/WayfarerGameplay.cpp',[
        ('&&(External||Seated);}', '&&(External||Seated||!StationService.IsEmpty());}'),
        ('Started=true;Paused=false;Panel.Empty();','Started=true;Paused=false;Panel.Empty();StationService.Empty();')]))
    result.append(edit('Public/WayfarerClientHUD.h',[
        ('    bool WorkbenchKey(FKey Key);','    bool WorkbenchKey(FKey Key);\n    void OpenStationServices(const FString& Section);')]))
    result.append(edit('Private/WayfarerClientHUD.cpp',[
        ('        Key+=WFSecurity::Phase(D);','        Key+=TEXT("|counter:")+G.StationService;\n        Key+=WFSecurity::Phase(D);'),
        ('Id==TEXT("kit_issue")?TEXT("E 领用抢修包")','Id==TEXT("station_trade")?TEXT("E 交易与委托"):Id==TEXT("station_supply")?TEXT("E 补给"):Id==TEXT("kit_issue")?TEXT("E 领用抢修包")'),
        ('bool AWayfarerClientHUD::WorkbenchKey(FKey Key){', 'void AWayfarerClientHUD::OpenStationServices(const FString& Section){if(Interface.IsValid())StaticCastSharedPtr<SWayfarerClient>(Interface)->OpenStationServices434(Section);}\nbool AWayfarerClientHUD::WorkbenchKey(FKey Key){')]))
    result.append(edit('Private/WayfarerWorkbench298.inl',[
        ('&&(G.Seated||G.External);','&&(G.Seated||G.External||!G.StationService.IsEmpty());'),
        ('        if(!BenchAvailable())return;\n        const bool Docked=', '        if(!BenchAvailable())return;\n        if(!Runtime->Game->StationService.IsEmpty()&&Next!=EBench::Dock){Runtime->Execute(TEXT("close"));Rebuild();return;}\n        const bool Docked='),
        ('public:\n    TWeakPtr<SWidget> EncounterFocus;', 'public:\n    void OpenStationServices434(const FString& Section){\n        if(Runtime->Game->StationService.IsEmpty())return;\n        TradePanel.Clear();UpgradeQuote.Reset();YardQuoteOpen=false;ExpandedSections.Empty();\n        Switch298(EBench::Dock);DockPage(Section);\n    }\n    TWeakPtr<SWidget> EncounterFocus;')]))
    result.append(edit('Private/WayfarerInteraction.cpp',[
        ('    if(Cabin&&Cabin->ScreenSurface(Id,Point,Normal))return true;', '    if(Id==TEXT("station_trade")||Id==TEXT("station_supply"))return Stations&&Game&&Game->Flight.State.Dock==TEXT("outer_hub")&&Stations->StationServicePoint(Id,Point,Normal);\n    if(Cabin&&Cabin->ScreenSurface(Id,Point,Normal))return true;'),
        ('Game->Blocked()||!Game->Panel.IsEmpty())return FString();','Game->Blocked()||!Game->Panel.IsEmpty()||!Game->StationService.IsEmpty())return FString();'),
        ('    if(WFCatalog::IsSurface(Game->Flight.State.Dock))Consider(TEXT("surface_service"));', '    if(WFCatalog::IsSurface(Game->Flight.State.Dock))Consider(TEXT("surface_service"));\n    if(Game->Flight.State.Dock==TEXT("outer_hub")){Consider(TEXT("station_trade"));Consider(TEXT("station_supply"));}')]))
    result.append(edit('Private/WayfarerGameRuntime.cpp',[
        ('#include "WayfarerGameRuntime.h"', '#include "WayfarerGameRuntime.h"\n#include "WayfarerClientHUD.h"'),
        ('    Game->StellarEnabled=!IsRunningCommandlet();','    if(!Stations->ConfigureStationInterior()){StartupError=TEXT("北辰服务区资源不完整，请修复游戏文件后重试。");Game.Reset();return false;}\n    Game->StellarEnabled=!IsRunningCommandlet();'),
        ('Player->SetInterfaceBlocked(Game->Blocked()||!Game->Panel.IsEmpty());','Player->SetInterfaceBlocked(Game->Blocked()||!Game->Panel.IsEmpty()||!Game->StationService.IsEmpty());'),
        ('if(!Game->Panel.IsEmpty())Game->ClosePanel();else if(Game->Paused)', 'if(!Game->Panel.IsEmpty()||!Game->StationService.IsEmpty())Game->ClosePanel();else if(Game->Paused)'),
        ('if(!Game->Panel.IsEmpty()){Game->ClosePanel();RefreshInput();return;}auto Feet=', 'if(!Game->Panel.IsEmpty()||!Game->StationService.IsEmpty()){Game->ClosePanel();RefreshInput();return;}auto Feet='),
        ('else if(Id==TEXT("power"))Game->ToggleEmergency();', 'else if(Id==TEXT("power"))Game->ToggleEmergency();else if(Id==TEXT("station_trade")||Id==TEXT("station_supply")){Game->StationService=Id;if(auto PC=Cast<APlayerController>(Player->GetController()))if(auto HUD=Cast<AWayfarerClientHUD>(PC->GetHUD()))HUD->OpenStationServices(Id==TEXT("station_supply")?TEXT("supply"):TEXT("market"));}'),
        ('    if(PursuitPractice.IsSet()){if(!PursuitPractice->Paused)UpdatePursuitPractice(Delta,Manual,Vertical);return;}', '    if(PursuitPractice.IsSet()){if(!PursuitPractice->Paused)UpdatePursuitPractice(Delta,Manual,Vertical);return;}\n    if(Game&&!Game->StationService.IsEmpty()&&(!Player||Player->External||Player->Seated||!Stations||Game->Flight.State.Dock!=TEXT("outer_hub")||\n       !Stations->StationServiceReach(Game->StationService,Player->Camera->GetComponentLocation())))Game->StationService.Empty();')]))
    write(OUT/'source-edits.json',dict(task='MAIN434',changes=result,installed=False))

if __name__=='__main__':main()
