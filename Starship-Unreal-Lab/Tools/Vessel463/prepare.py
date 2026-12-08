"""Compose normal shipyard UI on the accepted MAIN462 candidate."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel463'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'

def build():
    base=L/'Tools/Vessel462/candidate'
    data={p.relative_to(base).as_posix():p.read_text('utf8') for p in base.rglob('*') if p.is_file()}
    def edit(n,a,b):
        if n not in data:data[n]=(SRC/n).read_text('utf-8-sig')
        assert data[n].count(a)==1,(n,a)
        data[n]=data[n].replace(a,b,1)
    edit('Private/WayfarerClientHUD.cpp','#include "WayfarerManufacturingPanel.h"','#include "WayfarerManufacturingPanel.h"\n#include "WayfarerShipyardPanel.h"\n#include "WayfarerShipbuilding.h"\n#include "WayfarerFleet.h"')
    w='Private/WayfarerWorkbench298.inl'
    edit(w,'    void Yard341(', '    #include "WayfarerShipyard463.inl"\n    void Yard341(')
    edit(w,'else if(DockSection==TEXT("yard"))Yard341(Mid,Right);','else if(DockSection==TEXT("yard"))ShipyardPage463(Mid,Right);')
    edit(w,'else if(Bench==EBench::Dock&&DockSection==TEXT("yard")&&YardQuoteOpen)', 'else if(Bench==EBench::Dock&&DockSection==TEXT("yard")&&Shipyard463.Quoted()){Shipyard463.Cancel();Rebuild();}\n                else if(Bench==EBench::Dock&&DockSection==TEXT("yard")&&YardQuoteOpen)')
    edit(w,'        if(Id!=DockSection)AwayOrders=false;','        if(Id!=DockSection){AwayOrders=false;Shipyard463.Cancel();}')
    edit(w,'        Bench=Next;ExtraServices=false;','        Bench=Next;ExtraServices=false;Shipyard463.Cancel();')
    # Only the map with the complete vessel binding opens the new service.
    edit('Private/WayfarerVesselBinding.cpp','LegacyCabin=R.Cabin;LegacyHull=R.Stations->NavigationHull();Bindings=Parse(R.VesselBindingData);',
         '''LegacyCabin=R.Cabin;LegacyHull=R.Stations->NavigationHull();Bindings=Parse(R.VesselBindingData);
    const bool Ready=Bindings&&S(Bindings,"schema")==TEXT("vessel-runtime/1");
    R.Game->Session.VesselCandidate=Ready;R.Game->Session.ShipbuildingCandidate=Ready;''')
    for p in (T/'implementation').rglob('*'):
        if p.is_file():data[p.relative_to(T/'implementation').as_posix()]=p.read_text('utf8')
    bindings=read(L/'Automation/Evidence/Vessel462/bindings.json')
    from services import compose
    compose(data,bindings,L,read)
    for name,source in data.items():
        p=T/'candidate'/name;p.parent.mkdir(parents=True,exist_ok=True);b=source.encode()
        if not p.exists() or p.read_bytes()!=b:p.write_bytes(b)
    write(E/'bindings.json',bindings)
    write(E/'scene.json',read(L/'Automation/Evidence/Vessel461/scene.json'))
    write(E/'candidate.json',dict(task='MAIN463',installed=False,changes={p.relative_to(T/'candidate').as_posix():sha(p) for p in (T/'candidate').rglob('*') if p.is_file()}))
if __name__=='__main__':build()
