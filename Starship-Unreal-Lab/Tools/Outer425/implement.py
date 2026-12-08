"""One-time bounded MAIN425 source edits; original bytes retained in task evidence."""
from pathlib import Path
import json
LAB=Path(__file__).resolve().parents[2];SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
OUT=LAB/'Automation/Evidence/Outer425'; changed=[]
def edit(name,fn):
 p=SRC/name;b=OUT/'source-before'/name;old=b.read_bytes() if b.exists() else p.read_bytes();s=old.decode('utf-8-sig');new=fn(s)
 assert new!=s,name
 b=OUT/'source-before'/name;b.parent.mkdir(parents=True,exist_ok=True)
 if not b.exists():b.write_bytes(old)
 p.write_text(new,encoding='utf-8',newline='');changed.append(p.relative_to(LAB).as_posix())
def rep(s,a,b):
 if a=='false,TEXT("agri_surface")}':
  at=s.rfind(a);assert at>=0;return s[:at]+s[at:].replace(a,b,1)
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
edit('Public/WayfarerCatalog.h',lambda s:rep(rep(s,'LatestSaveSchema=14','LatestSaveSchema=15'),'WAYFARERRUNTIME_API bool IsSurface','WAYFARERRUNTIME_API bool IsOuter(const FString& Id);\nWAYFARERRUNTIME_API bool IsUnmanned(const FString& Id);\nWAYFARERRUNTIME_API bool IsSurface'))
def catalog(s):
 s=rep(s,'FVector3f(4200,-650,-4200),false,true,5}','FVector3f(4200,-650,-4200),false,true,5},\n        {TEXT("outer_hub"),TEXT("北辰补给站"),FVector3f(-9000,2000,5000),false,false,15},\n        {TEXT("belt_mine"),TEXT("砾环采掘点"),FVector3f(9000,-1600,6000),false,false,15},\n        {TEXT("silent_relay"),TEXT("寂静中继站"),FVector3f(6000,3000,9000),false,false,15}')
 s=rep(s,'false,TEXT("agri_surface")}','false,TEXT("agri_surface")},\n        {TEXT("outer_supply"),TEXT("北辰远行补给"),{TEXT("生活补给"),TEXT("检修备件")},1750,false,TEXT("outer_hub"),1,70,50,false,TEXT("haven")},\n        {TEXT("belt_supply"),TEXT("矿带设备补给"),{TEXT("采掘组件"),TEXT("设备耗材")},1300,false,TEXT("belt_mine"),1,70,50,false,TEXT("outer_hub")},\n        {TEXT("belt_ore"),TEXT("矿带矿料外运"),{TEXT("封装矿料 A"),TEXT("封装矿料 B"),TEXT("封装矿料 C")},1550,false,TEXT("outer_hub"),1,70,50,false,TEXT("belt_mine")},\n        {TEXT("relay_recovery"),TEXT("中继设备回收"),{TEXT("中继存储组件")},1800,false,TEXT("outer_hub"),1,70,50,false,TEXT("silent_relay")}')
 s=rep(s,'bool IsSurface(const FString& Id)', 'bool IsOuter(const FString& Id){return Id==TEXT("outer_hub")||Id==TEXT("belt_mine")||Id==TEXT("silent_relay");}\nbool IsUnmanned(const FString& Id){return Id==TEXT("belt_mine")||Id==TEXT("silent_relay");}\nbool IsSurface(const FString& Id)')
 s=rep(s,'    const int32 Schema=V2?I(D,"state_schema"):1;','    const int32 Schema=V2?I(D,"state_schema"):1;\n    if(Has(M(D,"economy"),"outer_market")&&(Schema<15||!Equal(Get(M(M(D,"economy"),"outer_market"),"rules"),V(1).Data)))return false;')
 return s
edit('Private/WayfarerCatalog.cpp',catalog)
edit('Private/WayfarerStellar.cpp',lambda s:rep(s,'        return R;','''        Add(TEXT("outer_hub"),TEXT(""),FVector3d(80e9,4e9,32e9),FVector3d(0,1,0),FVector3d::ZeroVector);
        Add(TEXT("belt_mine"),TEXT(""),FVector3d(80.22e9,4.12e9,32.18e9),FVector3d(.25,.96,-.1),FVector3d::ZeroVector);
        Add(TEXT("silent_relay"),TEXT(""),FVector3d(79.84e9,3.85e9,32.31e9),FVector3d(-.2,.97,.1),FVector3d::ZeroVector);
        return R;'''))
def economy(s):
 s=rep(s,'int32 P=PlaceIndex(Port),G=Index(Good,GoodIds,5);','int32 P=PlaceIndex(Port),G=Index(Good,GoodIds,5);static const int32 Outer[5][3]={{125,100,20},{180,145,20},{360,290,8},{58,45,48},{135,105,24}};if(Port==TEXT("outer_hub")&&G>=0&&Column>=0&&Column<3)return Outer[G][Column];')
 s=rep(s,'!P.Surface&&(P.LegacyMarket||Has(E,"frontier"))','P.LegacyMarket||(P.Id==TEXT("meadow")&&Has(E,"frontier"))||(P.Id==TEXT("outer_hub")&&Has(E,"outer_market"))')
 s=rep(s,'void EnableSurfaceNavigation(const Map& E,const FString& Origin){EnableMarket(E,Origin);}', '''void EnableSurfaceNavigation(const Map& E,const FString& Origin){EnableMarket(E,Origin);}
void EnableOuterMarket(const Map& E,const FString& Origin)
{
    if(Has(E,"outer_market"))return;EnableMarket(E,Origin);EnableFrontier(E);
    Set(E,"outer_market",Make({{"rules",1}}));auto Stock=Make();
    for(auto Good:GoodIds)Set(Stock,Good,Base(TEXT("outer_hub"),Key(Good),2));Set(M(E,"stocks"),"outer_hub",Stock);
    Add(E,"ledger",Make({{"kind","outer_market_open"},{"delta",0},{"cycle",Get(M(E,"market"),"cycle")}}));
}''')
 s=rep(s,'if(WFCatalog::IsSurface(Port)&&!CanTrade(E,Port,Good,Buying))return 0;','if(!CanTrade(E,Port,Good,Buying))return 0;')
 s=rep(s,'if(Buying&&WFCatalog::IsSurface(Destination(D)))','if(Buying&&!CanTrade(E,Destination(D),Good,false))')
 s=rep(s,'        else if(Kind==TEXT("frontier_open"))','        else if(Kind==TEXT("outer_market_open")){if(I(D,"state_schema")<15||Has(Replay,"outer_market")||!Has(Replay,"market")||!Has(Replay,"frontier")||I(Entry,"delta")!=0||!Eq(Entry,M(Replay,"market"),"cycle"))return false;EnableOuterMarket(Replay,S(M(Replay,"market"),"last_port"));}\n        else if(Kind==TEXT("frontier_open"))')
 s=rep(s,'(I(D,"state_schema")>=4&&WFCatalog::IsSurface(S(Entry,"port")))','(I(D,"state_schema")>=4&&WFCatalog::IsSurface(S(Entry,"port")))||(Has(Replay,"outer_market")&&WFCatalog::IsUnmanned(S(Entry,"port")))')
 s=rep(s,'    if(Has(Replay,"frontier")&&!Equal','    if(Has(E,"outer_market")!=Has(Replay,"outer_market")||(Has(Replay,"outer_market")&&!Equal(Get(E,"outer_market"),Get(Replay,"outer_market"))))return false;\n    if(Has(Replay,"frontier")&&!Equal')
 return s
edit('Private/WayfarerEconomy.cpp',economy)
edit('Public/WayfarerEconomy.h',lambda s:rep(s,'WAYFARERRUNTIME_API void EnableSurfaceNavigation','WAYFARERRUNTIME_API void EnableOuterMarket(const Map& E,const FString& Origin);\nWAYFARERRUNTIME_API void EnableSurfaceNavigation'))
def session(s):
 s=rep(s,'if(WFCatalog::IsSurface(Id)){Set(D,"state_schema"','if(WFCatalog::PlaceSchema(Id)>=4){Set(D,"state_schema"')
 s=rep(s,'}return Commit(D,TEXT("航线：")','}if(WFCatalog::IsOuter(Id)){WFEconomy::EnableOuterMarket(M(D,"economy"),Dock());Set(M(D,"flight"),"scene_context",Dock());}return Commit(D,TEXT("航线：")')
 s=rep(s,'Set(D,"destination",C->FixedDestination);return Commit','Set(D,"destination",C->FixedDestination);if(WFCatalog::ContractSchema(Id)>=15){WFEconomy::EnableOuterMarket(M(D,"economy"),Dock());Set(M(D,"flight"),"scene_context",Dock());}return Commit')
 s=rep(s,'    else if(!C->FixedOrigin.IsEmpty()&&Dock()!=C->FixedOrigin)','    else if(WFCatalog::IsUnmanned(Dock())&&C->FixedOrigin!=Dock())Reason=TEXT("本站仅提供现场运输与回收委托。");\n    else if(!C->FixedOrigin.IsEmpty()&&Dock()!=C->FixedOrigin)')
 s=rep(s,'Set(D,"state_schema",14);','Set(D,"state_schema",FMath::Max(14,I(D,"state_schema")));')
 return s
edit('Private/WayfarerSession.cpp',session)
edit('Public/WayfarerSaveStore.h',lambda s:rep(s,'LatestEnvelopeVersion=23','LatestEnvelopeVersion=24'))
edit('Private/WayfarerSaveStore.cpp',lambda s:rep(s,'int32 EnvelopeVersion(const Map& State){','int32 EnvelopeVersion(const Map& State){if(I(State,"state_schema")>=15)return 24;'))
def security(s):
 s=rep(s,'const FLane Lanes[]={','const TArray<FLane>& SurveyedLanes(){static const TArray<FLane> Data=[](){TArray<FLane> R={')
 s=rep(s,'TEXT("mine_surface"),2}};','TEXT("mine_surface"),2}};\n    for(const auto& A:WFCatalog::Places())for(const auto& B:WFCatalog::Places())if(A.Id<B.Id&&(WFCatalog::IsOuter(A.Id)||WFCatalog::IsOuter(B.Id)))R.Add({*A.Id,*B.Id,WFCatalog::IsUnmanned(A.Id)||WFCatalog::IsUnmanned(B.Id)?2:1});return R;}();return Data;}')
 s=rep(s,'for(const auto& L:Lanes)','for(const auto& L:SurveyedLanes())')
 return s
edit('Private/WayfarerFreightSecurity.cpp',security)
(OUT/'changed.json').write_text(json.dumps(changed,indent=2),'utf-8')
print('\n'.join(changed))
