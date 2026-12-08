"""MAIN496 window + industrial-only interior; no shared asset replacements."""
import sys,copy,shutil
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];sys.path.insert(0,str(L/'Tools'))
from Review496.receive import read,write,sha,E,W
from Review496.import_assets import H,g
S=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime';changes={}
def edit(name,a,b):
    p=S/name;t=changes.get(p,p.read_text('utf-8-sig'));assert t.count(a)==1,(name,a[:90]);changes[p]=t.replace(a,b,1)
def main():
    g.idle(L)
    receipts=[read(E/n/'assets.json') for n in ('native-r3','native-window')];assert all(r['passed'] for r in receipts)
    assets={k:v for r in receipts for k,v in r['assets'].items()}
    assets={k:v for k,v in assets.items() if Path(k).stem not in ('SM_W06_Prop_HeatExchanger','SM_W06_Industrial_Terminal')}
    for rel,digest in assets.items():assert sha(H/rel)==digest and not (L/rel).exists(),rel
    table=copy.deepcopy(read(L/'Content/Station434/Data/assembly.json'));proposal=read(W/'interior-proposal-p0/data/proposal.json')
    table.update(site='industrial_exchange',shellAsset='/Game/Industrial495/Placed/SM_W06_Industrial_TerminalWindow',pieces=proposal['pieces'])
    for c in table['contacts']:c['id']=c['id'].replace('outer_hub','industrial_exchange')
    table['contacts'] += [dict(id='industrial_blank',min=[1004,10300.4,-61.6],max=[1010,10699.6,82.6]),
        dict(id='industrial_rail',min=[809,10132,-165],max=[815,10988,-56])]
    dest=L/'Content/Industrial495/Data/assembly.json';assert not dest.exists()
    for rel in assets:
        q=L/rel;q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(H/rel,q)
    write(dest,table)
    write(E/'asset-integration.json',dict(assets=assets,data={str(dest.relative_to(L)):sha(dest)},published=False,
        props='PartsRack and PowerCabinet visible behind query-colliding rail, no additional prop collision; HeatExchanger not placed/cooked.',
        rollback='New private assets only; restore source files from production-before to remove references; shared sources unchanged.'))
    edit('Private/WayfarerOuterArt.cpp','PrivateName=TEXT("Terminal");','PrivateName=TEXT("TerminalWindow");')
    edit('Public/WayfarerWorld.h','WFData::Map AuditStationInterior() const;','WFData::Map AuditStationInterior(const FString& Site=TEXT("outer_hub")) const;')
    edit('Public/WayfarerWorld.h','    UPROPERTY() TArray<TObjectPtr<USceneComponent>> StationInteriorParts;',
         '    UPROPERTY() TArray<TObjectPtr<USceneComponent>> StationInteriorParts;\n    UPROPERTY() TObjectPtr<USceneComponent> IndustrialInteriorRoot;\n    UPROPERTY() TArray<TObjectPtr<USceneComponent>> IndustrialInteriorParts;')
    edit('Private/WayfarerStationInterior.cpp','    if(StationInteriorRoot)return true;','    if(StationInteriorRoot&&IndustrialInteriorRoot)return true;')
    edit('Private/WayfarerStationInterior.cpp','''    FString Raw;
    if(!FFileHelper::LoadFileToString(Raw,*(FPaths::ProjectContentDir()/TEXT("Station434/Data/assembly.json"))))return false;
    return EnableStationInteriorCandidate(Parse(Raw));''','''    FString Raw;
    if(!StationInteriorRoot){
        if(!FFileHelper::LoadFileToString(Raw,*(FPaths::ProjectContentDir()/TEXT("Station434/Data/assembly.json")))||!EnableStationInteriorCandidate(Parse(Raw)))return false;
    }
    if(!IndustrialInteriorRoot){
        if(!FFileHelper::LoadFileToString(Raw,*(FPaths::ProjectContentDir()/TEXT("Industrial495/Data/assembly.json")))||!EnableStationInteriorCandidate(Parse(Raw)))return false;
    }
    return true;''')
    edit('Private/WayfarerStationInterior.cpp','''    if(!Ready||!SurfaceHullReady||OuterArt.IsEmpty()||StationInteriorRoot||I(Data,"schema")!=1||S(Data,"site")!=TEXT("outer_hub"))return false;
    auto Parent=Resolve(TEXT("world/outer_hub"));if(!Parent)return false;''','''    const FString Site=S(Data,"site");const bool Industrial=Site==TEXT("industrial_exchange");
    if(!Ready||!SurfaceHullReady||OuterArt.IsEmpty()||I(Data,"schema")!=1||(!Industrial&&Site!=TEXT("outer_hub")))return false;
    auto& Root=Industrial?IndustrialInteriorRoot:StationInteriorRoot;
    auto& Parts=Industrial?IndustrialInteriorParts:StationInteriorParts;
    if(Root)return false;
    auto Parent=Resolve(TEXT("world/")+Site);if(!Parent)return false;''')
    edit('Private/WayfarerStationInterior.cpp','!Path.StartsWith(TEXT("/Game/Station434/"))',
         '!(Path.StartsWith(TEXT("/Game/Station434/"))||(Industrial&&Path.StartsWith(TEXT("/Game/Industrial495/"))))')
    edit('Private/WayfarerStationInterior.cpp','if(Pieces.Num()!=24||Boxes.Num()<30||Boxes.Num()>40)',
         'if(Pieces.Num()!=(Industrial?28:24)||Boxes.Num()<30||Boxes.Num()>42)')
    edit('Private/WayfarerStationInterior.cpp','!ShellPath.StartsWith(TEXT("/Game/Station434/"))',
         '!(ShellPath.StartsWith(TEXT("/Game/Station434/"))||(Industrial&&ShellPath==TEXT("/Game/Industrial495/Placed/SM_W06_Industrial_TerminalWindow")))')
    edit('Private/WayfarerStationInterior.cpp','C->ComponentTags.Contains(TEXT("outer_hub/006"))','C->ComponentTags.Contains(FName(*(Site+TEXT("/006"))))')
    p=S/'Private/WayfarerStationInterior.cpp';t=changes[p]
    a=t.index('    // Validate the entire table');b=t.index('\nbool AWayfarerWorld::StationServicePoint')
    block=t[a:b].replace('StationInteriorRoot','Root').replace('StationInteriorParts','Parts').replace('R.Port=TEXT("outer_hub")','R.Port=Site')
    changes[p]=t[:a]+block+t[b:]
    edit('Private/WayfarerStationInterior.cpp','''    if(!StationInteriorRoot||DockedPort!=TEXT("outer_hub")||(ContextsEnabled&&ActiveContext!=TEXT("outer_hub")))return false;''','''    const bool Industrial=DockedPort==TEXT("industrial_exchange");
    auto Root=Industrial?IndustrialInteriorRoot:StationInteriorRoot;
    if(!Root||(!Industrial&&DockedPort!=TEXT("outer_hub"))||(ContextsEnabled&&ActiveContext!=DockedPort))return false;''')
    edit('Private/WayfarerStationInterior.cpp','else if(Id==TEXT("station_supply"))','else if(!Industrial&&Id==TEXT("station_supply"))')
    edit('Private/WayfarerStationInterior.cpp','const auto& T=StationInteriorRoot->GetComponentTransform();','const auto& T=Root->GetComponentTransform();')
    edit('Private/WayfarerStationInterior.cpp','''Map AWayfarerWorld::AuditStationInterior() const
{
    int Visible=0,Contacts=0;
    for(auto C:StationInteriorParts)''','''Map AWayfarerWorld::AuditStationInterior(const FString& Site) const
{
    const bool Industrial=Site==TEXT("industrial_exchange");
    auto Root=Industrial?IndustrialInteriorRoot:StationInteriorRoot;
    const auto& Parts=Industrial?IndustrialInteriorParts:StationInteriorParts;
    int Visible=0,Contacts=0;
    for(auto C:Parts)''')
    edit('Private/WayfarerStationInterior.cpp','''{{"ready",StationInteriorRoot!=nullptr},{"components",StationInteriorParts.Num()},{"visible",Visible},{"contacts",Contacts},
        {"site","outer_hub"},{"floorShiftCm",StationInteriorRoot?StationInteriorRoot->GetRelativeLocation().Z:0.}}''',
         '''{{"ready",Root!=nullptr},{"components",Parts.Num()},{"visible",Visible},{"contacts",Contacts},
        {"site",Site},{"floorShiftCm",Root?Root->GetRelativeLocation().Z:0.}}''')
    edit('Private/WayfarerInteraction.cpp','Stations&&Game&&Game->Flight.State.Dock==TEXT("outer_hub")&&Stations->StationServicePoint','Stations&&Game&&Stations->StationServicePoint')
    p=S/'Private/WayfarerInteraction.cpp';t=changes[p];old='if(Game->Flight.State.Dock==TEXT("outer_hub")){Consider(TEXT("station_trade"));Consider(TEXT("station_supply"));}'
    assert t.count(old)==2;changes[p]=t.replace(old,'if(Stations){Consider(TEXT("station_trade"));Consider(TEXT("station_supply"));}')
    edit('Private/WayfarerClientHUD.cpp','Id==TEXT("station_trade")?TEXT("E 交易与委托"):',
         'Id==TEXT("station_trade")?(Runtime->Game->Flight.State.Dock==TEXT("industrial_exchange")?TEXT("E 交易"):TEXT("E 交易与委托")):')
    backup=E/'interior-before';assert not backup.exists();rows=[]
    for p,t in changes.items():
        rel=p.relative_to(L);q=backup/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
        p.write_bytes(t.replace('\r\n','\n').replace('\n','\r\n').encode('utf8'));rows.append(dict(path=rel.as_posix(),before=sha(q),after=sha(p)))
    write(E/'interior-integration.json',dict(files=rows,published=False,scope='Independent industrial root, same doors/floor shift/four lights; trade only; shared outer_hub unchanged.'))
    print('Industrial assembly/private assets and five source files prepared; runtime/GPU validation pending.')
if __name__=='__main__':main()
