"""First foreign port: buy food from player and sell engineering parts."""
import hashlib,json,shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];H=Path(__file__).parent;C=H/'candidate';SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
assert not C.exists();shutil.copytree(L/'Tools/Interstellar489/candidate',C)
B=json.loads((L/'Tools/Interstellar489/baseline.json').read_text('utf-8'))
n='Public/WayfarerEconomy.h';shutil.copy2(SRC/n,C/n);B[n]=hashlib.sha256((SRC/n).read_bytes()).hexdigest()
(H/'baseline.json').write_text(json.dumps(B,indent=2)+'\n',encoding='utf-8',newline='\n')
def edit(n,reps):
    p=C/n;s=p.read_text('utf-8')
    for a,b in reps:
        assert s.count(a)==1,(n,a,s.count(a));s=s.replace(a,b)
    p.write_text(s,encoding='utf-8',newline='\n')
edit('Public/WayfarerEconomy.h',[('void EnableOuterMarket(', 'bool EnableIndustrialMarket(const WFData::Map& Economy);\nvoid EnableOuterMarket(')])
edit('Public/WayfarerCatalog.h',[('LatestSaveSchema=24','LatestSaveSchema=25')])
edit('Public/WayfarerSaveStore.h',[('LatestEnvelopeVersion=33','LatestEnvelopeVersion=34')])
edit('Private/WayfarerSaveStore.cpp',[('if(I(State,"state_schema")>=24)return 33;', 'if(I(State,"state_schema")>=25)return 34;if(I(State,"state_schema")>=24)return 33;')])
edit('Private/WayfarerCatalog.cpp',[
 ('    if(Has(M(D,"economy"),"outer_market")', '    if(Has(M(D,"economy"),"industrial_market")&&(Schema<25||!Equal(Get(M(M(D,"economy"),"industrial_market"),"rules"),V(1).Data)))return false;\n    if(Has(M(D,"economy"),"outer_market")'),
 ('    if(Number(Get(M(M(D,"economy"),"outer_market"),"rules"))', '    if(Number(Get(M(M(D,"economy"),"industrial_market"),"rules"))&&N(M(M(D,"economy"),"industrial_market"),"rules")>1)return true;\n    if(Number(Get(M(M(D,"economy"),"outer_market"),"rules"))')])
edit('Private/WayfarerEconomy.cpp',[
 ('int32 P=PlaceIndex(Port),G=Index(Good,GoodIds,5);', '''int32 P=PlaceIndex(Port),G=Index(Good,GoodIds,5);
    if(Port==TEXT("industrial_exchange")&&Column>=0&&Column<3){
        static const int32 Food[3]={150,120,16},Parts[3]={65,50,48};
        return Good==TEXT("food")?Food[Column]:Good==TEXT("parts")?Parts[Column]:0;
    }'''),
 ('Map TradeInventory(const Map& E,const FString& Port){', 'Map TradeInventory(const Map& E,const FString& Port){if(Port==TEXT("industrial_exchange"))return M(E,"industrial_market");'),
 ('int32 TradeRules(const FString& Port){', 'int32 TradeRules(const FString& Port){if(Port==TEXT("industrial_exchange"))return 7;'),
 ('    if(!Goods(E).Contains(Good))return false;', '    if(!Goods(E).Contains(Good))return false;\n    if(Port==TEXT("industrial_exchange"))return I(M(E,"industrial_market"),"rules")==1&&((Buying&&Good==TEXT("parts"))||(!Buying&&Good==TEXT("food")));'),
 ('    if(Port==TEXT("silent_relay"))return Good==TEXT("parts")?', '    if(Port==TEXT("industrial_exchange"))return In(Good,{"food","parts"})?I(M(E,"industrial_market"),TCHAR_TO_UTF8(*Good)):0;\n    if(Port==TEXT("silent_relay"))return Good==TEXT("parts")?'),
 ('void EnableOuterMarket(', '''bool EnableIndustrialMarket(const Map& E)
{
    if(Has(E,"industrial_market")||S(M(E,"market"),"last_port")!=TEXT("industrial_exchange")||!WFManufacturing::OwnedJump(E))return false;
    Set(E,"industrial_market",Make({{"rules",1},{"food",8},{"parts",48}}));
    Add(E,"ledger",Make({{"kind","industrial_market_open"},{"rules",1},{"port","industrial_exchange"},{"cycle",I(M(E,"market"),"cycle")},{"delta",0}}));
    return true;
}
void EnableOuterMarket('''),
 ('FString Focus(const Map& E,const FString& Port){', 'FString Focus(const Map& E,const FString& Port){if(Port==TEXT("industrial_exchange"))return TEXT("food");'),
 ('    WFRelayProject::Advance(E);', '    if(Has(E,"industrial_market")){auto F=M(E,"industrial_market");Set(F,"food",FMath::Max(0,I(F,"food")-4));Set(F,"parts",Move(I(F,"parts"),48,8));}\n    WFRelayProject::Advance(E);'),
 ('        else if(Kind==TEXT("frontier_open"))', '''        else if(Kind==TEXT("industrial_market_open")){
            if(I(D,"state_schema")<25||!EnableIndustrialMarket(Replay)||!Equal(Item,A(Replay,"ledger").Last()))return false;
        }
        else if(Kind==TEXT("frontier_open"))'''),
 ('            if(Port==TEXT("silent_relay")&&(I(D,"state_schema")<16', '            if(Port==TEXT("industrial_exchange")&&(I(D,"state_schema")<25||S(M(Replay,"market"),"last_port")!=Port))return false;\n            if(Port==TEXT("silent_relay")&&(I(D,"state_schema")<16'),
 ('    if(Has(E,"outer_market")!=Has(Replay,"outer_market")', '    if(Has(E,"industrial_market")!=Has(Replay,"industrial_market")||(Has(E,"industrial_market")&&!Equal(Get(E,"industrial_market"),Get(Replay,"industrial_market"))))return false;\n    if(Has(E,"outer_market")!=Has(Replay,"outer_market")')])
edit('Private/WayfarerSession.cpp',[
 ('        if(Tick&&!WFEconomy::AdvanceMarket(E,NewDock))return false;', '''        if(Tick&&!WFEconomy::AdvanceMarket(E,NewDock))return false;
        if(InterstellarCandidate&&NewDock==TEXT("industrial_exchange")&&!Has(E,"industrial_market")){
            Set(D,"state_schema",FMath::Max(25,I(D,"state_schema")));if(!WFEconomy::EnableIndustrialMarket(E))return false;
        }''')])
print('MAIN490 isolated two-good industrial market prepared')
