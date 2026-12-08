"""MAIN449: isolated vessel/cargo layout candidate; never writes production sources."""
import json,sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import sha,write
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
E=LAB/'Automation/Evidence/Vessel449'

cpp=(SRC/'Private/WayfarerCargo.cpp').read_text('utf-8-sig')
begin=cpp.index('TArray<FWayfarerBay> FWayfarerCargo::Plan(')
end=cpp.index('FString FWayfarerCargo::Status()',begin)
old=cpp[begin:end]
# Keep the actual accepted implementation as a test oracle, rather than rewriting it.
oracle=old.replace('FWayfarerCargo::Plan(', 'FWayfarerCargo::LegacyPlan449(')
(HERE/'legacy-plan.inl').write_bytes(oracle.encode())
new='''TArray<FWayfarerBay> FWayfarerCargo::Plan(const Map& D)
{
    TArray<FWayfarerBay> Result;
    if(!TryPlan(D,WFVessel::Kestrel(),WFEconomy::Capacity(M(D,"economy")),Result))
        for(int32 J=0;J<5;J++){TArray<Map> Empty;for(int32 U=0;U<BayCapacity[J];U++)Empty.Add(Make());Result.Add(Profile(Empty,J));}
    return Result;
}
bool FWayfarerCargo::TryPlan(const Map& D,const WFVessel::FDefinition& Ship,int32 Capacity,TArray<FWayfarerBay>& Result)
{
    Result.Empty();
    if(!Ship.Valid()||Capacity<0||Capacity>Ship.PhysicalUnits())return false;
    const auto E=M(D,"economy");
    const int64 Loaded=In(S(D,"stage"),{"available","delivered","settled"})?0:int64(I(D,"loaded"))*4;
    const int32 Reserved=WFEconomy::Reserved(D),Units=WFEconomy::Units(E);
    if(Loaded<0||Loaded>Capacity||Reserved<0||Reserved>Capacity||Units<0||Units>Capacity-FMath::Max(int32(Loaded),Reserved))return false;
    const int32 Contract=int32(Loaded);
    TArray<TArray<Map>> Bins;Bins.SetNum(Ship.Bays.Num());
    TArray<FIntPoint> Addresses;
    for(int32 B=0;B<Ship.Bays.Num();B++)for(int32 J=0;J<Ship.Bays[B].Units;J++)Bins[B].Add(Make());
    for(int32 B:Ship.LoadOrder)for(int32 J=0;J<Ship.Bays[B].Units;J++)Addresses.Add(FIntPoint(B,J));
    for(int32 J=0;J<Contract;J++){auto At=Addresses[J];auto Order=S(D,"order_key");auto Label=WFCargoLabels::ContractBatch(D,J/4);Bins[At.X][At.Y]=Make({{"kind",(Order==TEXT("bulk")||Order==TEXT("industrial_bulk"))||(Order==TEXT("greenhouse")&&J<4)?"equipment":(WFCatalog::StateContract(D)&&WFCatalog::StateContract(D)->Cold)?"medical":"supplies"},{"role","contract"},{"label_name",Label.Name},{"label_good",Label.Good}});}
    TArray<FIntPoint> Trade;for(int32 J=Capacity-1;J>=FMath::Max(Contract,Reserved);J--)Trade.Add(Addresses[J]);
    auto Cells=TradeCells(E,Trade.Num());
    for(int32 J=0;J<Cells.Num();J++)if(!Cells[J].IsEmpty()){auto At=Trade[J];Bins[At.X][At.Y]=Make({{"kind",Cells[J]==TEXT("medicine")?"medical":"trade"},{"role","trade"},{"good",Cells[J]}});}
    for(int32 J=0;J<Ship.Bays.Num();J++)Result.Add(ProfileFor(Bins[J],J,Ship.Bays[J].Upper));
    return true;
}
'''
cpp=cpp[:begin]+new+cpp[end:]
oldprof='    FWayfarerBay Bay;Bay.Index=Index;Bay.Upper=Index==2||Index==4;'
assert cpp.count(oldprof)==1
cpp=cpp.replace('FWayfarerBay FWayfarerCargo::Profile(const TArray<Map>& Cells,int32 Index)\n{',
'''FWayfarerBay FWayfarerCargo::Profile(const TArray<Map>& Cells,int32 Index)
{return ProfileFor(Cells,Index,Index==2||Index==4);}
FWayfarerBay FWayfarerCargo::ProfileFor(const TArray<Map>& Cells,int32 Index,bool Upper)
{''').replace(oldprof,'    FWayfarerBay Bay;Bay.Index=Index;Bay.Upper=Upper;')
h=(SRC/'Public/WayfarerCargo.h').read_text('utf-8-sig').replace('#include "WayfarerData.h"','#include "WayfarerData.h"\n#include "WayfarerVessel.h"')
h=h.replace('    static TArray<FWayfarerBay> Plan(const WFData::Map& D);',
'''    static TArray<FWayfarerBay> Plan(const WFData::Map& D);
    // Pure planning; this does not select a ship or rebind the K01-only rover/presentation.
    static bool TryPlan(const WFData::Map& D,const WFVessel::FDefinition& Ship,int32 Capacity,TArray<FWayfarerBay>& Result);
    static FWayfarerBay ProfileFor(const TArray<WFData::Map>& Cells,int32 Index,bool Upper);''')
for name,body in [('Private/WayfarerCargo.cpp',cpp),('Public/WayfarerCargo.h',h)]:
    (HERE/'candidate'/name).write_bytes(body.encode())
write(E/'candidate.json',dict(task='MAIN449',productionUnchanged=True,changes=[dict(path=p.relative_to(HERE/'candidate').as_posix(),sha256=sha(p),baseline=sha(SRC/p.relative_to(HERE/'candidate')) if (SRC/p.relative_to(HERE/'candidate')).exists() else None) for p in sorted((HERE/'candidate').rglob('*')) if p.is_file()]))
print('Prepared four-file candidate; no production source, save or author asset written.')
