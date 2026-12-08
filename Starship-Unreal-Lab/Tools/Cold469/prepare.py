"""Keep unresolved cooling through order boundaries; production remains untouched."""
import hashlib,json
from pathlib import Path
L=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime';OLD=L/'Tools/Cold467'
rows={}
def digest(b):return hashlib.sha256(b).hexdigest()
for row in json.loads((OLD/'overlay.json').read_bytes())['files']:
    raw=(SRC/row['path']).read_bytes();candidate=(OLD/'candidate'/row['path']).read_bytes()
    assert digest(raw)==row['productionSHA256'] and digest(candidate)==row['candidateSHA256']
    rows[row['path']]=candidate
def edit(name,changes):
    raw=rows.get(name,(SRC/name).read_bytes());s=raw.decode('utf-8-sig').replace('\r\n','\n')
    for old,new,count in changes:
        assert s.count(old)==count,(name,old,s.count(old),count)
        s=s.replace(old,new)
    rows[name]=s.replace('\n','\r\n').encode('utf8')
edit('Public/WayfarerColdChain.h',[
    ('WAYFARERRUNTIME_API bool Broken(const Map& D);','WAYFARERRUNTIME_API bool Broken(const Map& D);\n// Preserve equipment state, never previous cargo quality or voyage navigation.\nWAYFARERRUNTIME_API void CarryFault(const Map& From,const Map& To);',1)])
carry='''void CarryFault(const Map& From,const Map& To)
{
    if(!Broken(From))return;
    const auto Old=M(From,"voyage"),Next=M(To,"voyage");
    // cooling_serial owns the carried fault/replacement checkpoint, not the new contract.
    Set(To,"state_schema",FMath::Max(21,I(To,"state_schema")));
    Set(Next,"cooling_serial",Has(Old,"cooling_serial")?I(Old,"cooling_serial"):I(From,"serial"));
    for(auto K:{"event","resolved","step","parts","temperature","backup_left","backup_on","response","pump_inventory","pump_install"})
        if(Has(Old,K))Set(Next,K,Get(Old,K));
    Set(Next,"plan",Get(Old,"event"));
    Set(To,"spare",Get(From,"spare"));Set(To,"spare_issued",Get(From,"spare_issued"));
}
'''
edit('Private/WayfarerColdChain.cpp',[
    ('bool Active(const Map& D){',carry+'bool Active(const Map& D){',1),
    ('auto Event=S(V,"event");int32 Step=I(V,"step"),Parts=I(V,"parts");','auto Event=S(V,"event");int32 Step=I(V,"step"),Parts=I(V,"parts");\n    const bool Carried=Has(V,"cooling_serial");\n    if(Carried&&(I(D,"state_schema")<21||!Integer(Get(V,"cooling_serial"))||I(V,"cooling_serial")<1||I(V,"cooling_serial")>I(D,"serial")||B(V,"legacy")||Event==TEXT("none")))return false;',1),
    ('N(V,"elapsed")<N(V,"trigger_at")','(!Carried&&N(V,"elapsed")<N(V,"trigger_at"))',1),
    ('(I(R,"chance")==0&&S(V,"plan")!=TEXT("none"))','(!Carried&&I(R,"chance")==0&&S(V,"plan")!=TEXT("none"))',1),
    ('bool Journey=In(S(D,"stage"),{"available","rendezvous"});','bool Journey=In(S(D,"stage"),{"available","rendezvous","settled"});',1),
    ('if(Action==TEXT("replace")){if(WFPumpStock::Active(D)', 'if(Action==TEXT("replace")){if(Has(V,"cooling_serial"))Set(V,"cooling_serial",I(D,"serial"));if(WFPumpStock::Active(D)',1)])
edit('Private/WayfarerSession.cpp',[
    ('WFPumpStock::BeginVoyage(D);Set(D,"destination",WFEconomy::Other(Dock()));return D;','WFPumpStock::BeginVoyage(D);WFCold::CarryFault(State,D);Set(D,"destination",WFEconomy::Other(Dock()));return D;',1),
    ('auto V=WFCold::Initial();Set(D,"voyage",V);','const auto Prior=Clone(D);auto V=WFCold::Initial();Set(D,"voyage",V);',1),
    ('Set(D,"spare_issued",false);WFPumpStock::BeginVoyage(D);','Set(D,"spare_issued",false);WFPumpStock::BeginVoyage(D);WFCold::CarryFault(Prior,D);',1),
    ('!WFPumpStock::Active(State)&&Stage()==TEXT("available")&&I(State,"credits")<120','!WFPumpStock::Active(State)&&In(Stage(),{"available","settled"})&&I(State,"credits")<120',1),
    ('(St==TEXT("available")&&Dock().IsEmpty())','(St==TEXT("available")&&(Dock().IsEmpty()||WFCold::Broken(State)))||(St==TEXT("settled")&&WFCold::Broken(State))',1),
    ('!WFPumpStock::Active(D)&&Stage()==TEXT("available")','!WFPumpStock::Active(D)&&In(Stage(),{"available","settled"})',1)])
edit('Private/WayfarerPumpStock.cpp',[
    ('I(Entry,"serial")==I(D,"serial")','I(Entry,"serial")==(Has(V0,"cooling_serial")?I(V0,"cooling_serial"):I(D,"serial"))',1)])
edit('Private/WayfarerEconomy.cpp',[
    ('auto Bill=ContractInvoice(*C,Legacy||!C->Cold?100:FMath::FloorToInt(N(Voyage,"quality")),Legacy?120:I(Voyage,"parts"));','''int Parts=Legacy?120:Has(Voyage,"cooling_serial")&&I(Voyage,"cooling_serial")<I(D,"serial")?0:I(Voyage,"parts");
    // Repairs after payment must not rewrite a settled receipt. During Settle
    // the new ledger row does not exist yet, so the live invoice is used.
    if(S(D,"stage")==TEXT("settled"))for(auto V0:A(M(D,"economy"),"ledger")){
        const auto Row=V0->AsObject();
        if(S(Row,"kind")==TEXT("contract")&&S(Row,"id")==FString::Printf(TEXT("BR-%03d"),I(D,"serial")))Parts=Has(Row,"rules")?I(Row,"parts"):120;
    }
    auto Bill=ContractInvoice(*C,Legacy||!C->Cold?100:FMath::FloorToInt(N(Voyage,"quality")),Parts);''',1)])
edit('Private/WayfarerEngineer.cpp',[
    ('!In(S(D,"stage"),{"available","rendezvous"})','!In(S(D,"stage"),{"available","rendezvous","settled"})',1),
    ('S(D,"stage")==TEXT("available")','In(S(D,"stage"),{"available","settled"})',2)])
edit('Private/WayfarerRepairUI.cpp',[
    ('S(D,"stage")==TEXT("available")','In(S(D,"stage"),{"available","settled"})',2)])
edit('Public/WayfarerCatalog.h', [('LatestSaveSchema=20','LatestSaveSchema=21',1)])
edit('Public/WayfarerSaveStore.h', [('LatestEnvelopeVersion=29','LatestEnvelopeVersion=30',1)])
edit('Private/WayfarerSaveStore.cpp',[
    ('int32 EnvelopeVersion(const Map& State){','int32 EnvelopeVersion(const Map& State){if(I(State,"state_schema")>=21)return 30;',1)])
out=[]
for name,raw in rows.items():
    p=HERE/'candidate'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    out.append(dict(path=name,productionSHA256=digest((SRC/name).read_bytes()),candidateSHA256=digest(raw)))
(HERE/'overlay.json').write_text(json.dumps(dict(task='MAIN469',scope='Isolated existing-fault carry and post-settlement repair. New optional voyage.cooling_serial with schema21/envelope30; existing unresolved-fault switch guard remains. No new prices/speed.',files=out),ensure_ascii=False,indent=2),encoding='utf8')
print('Prepared',len(out),'isolated files; production unchanged.')
