"""Build an isolated source overlay; never write the frozen production source tree."""
import hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'

def build():
    data={}; originals={}
    def edit(name,old,new):
        p=SRC/name
        if name not in data:
            originals[name]=hashlib.sha256(p.read_bytes()).hexdigest()
            data[name]=p.read_text('utf-8-sig')
        assert data[name].count(old)==1,(name,old)
        data[name]=data[name].replace(old,new,1)
    def include(name):
        p=SRC/name;first=p.read_text('utf-8-sig').splitlines()[0]
        edit(name,first,first+'\n#include "WayfarerManufacturing.h"')
    edit('Public/WayfarerCatalog.h','LatestSaveSchema=17','LatestSaveSchema=18')
    edit('Public/WayfarerSaveStore.h','LatestEnvelopeVersion=26','LatestEnvelopeVersion=27')
    edit('Private/WayfarerSaveStore.cpp','int32 EnvelopeVersion(const Map& State){','int32 EnvelopeVersion(const Map& State){if(I(State,"state_schema")>=18)return 27;')
    edit('Public/WayfarerSession.h','    FWayfarerActionResult CollectProcessing(int32 JobId);',
         '    FWayfarerActionResult CollectProcessing(int32 JobId);\n    WFData::Map ManufacturingQuote() const;\n    FWayfarerActionResult StartManufacturing(const WFData::Map& Quote);\n    FWayfarerActionResult InstallManufacturedModule(int32 JobId);')
    edit('Public/WayfarerGameplay.h','    bool CollectProcessing(int32 JobId);',
         '    bool CollectProcessing(int32 JobId);\n    bool StartManufacturing(const WFData::Map& Quote);\n    bool InstallManufacturedModule(int32 JobId);')
    anchor='bool FWayfarerGameplay::CollectProcessing(int32 JobId)'
    edit('Private/WayfarerGameplay.cpp',anchor,
         'bool FWayfarerGameplay::StartManufacturing(const Map& Quote){if(!RemoteServices()||Cargo.Busy())return false;auto Before=Clone(Session.Data());auto Result=Session.StartManufacturing(Quote);Message=Result.Message;if(Result.Ok)Cargo.Enqueue(Before,Session.Data());return Result.Ok;}\n'
         'bool FWayfarerGameplay::InstallManufacturedModule(int32 JobId){if(!RemoteServices()||Cargo.Busy())return false;auto Result=Session.InstallManufacturedModule(JobId);Message=Result.Message;if(Result.Ok)Cargo.Sync(Session.Data());return Result.Ok;}\n'+anchor)
    include('Private/WayfarerShipProfile.cpp')
    edit('Private/WayfarerShipProfile.cpp','if(S(Row,"kind")==TEXT("ship_fit"))Profile=S(Row,"to");',
         'if(In(S(Row,"kind"),{"ship_fit","module_fit"}))Profile=S(Row,"to");')
    edit('Private/WayfarerShipProfile.cpp','if(S(Row,"kind")==TEXT("ship_fit")&&B(Row,"purchase"))return true;',
         'if((S(Row,"kind")==TEXT("ship_fit")&&B(Row,"purchase"))||S(Row,"kind")==TEXT("module_fit"))return true;')
    edit('Private/WayfarerShipProfile.cpp','    const int Qty=Purchase?4:0,Fee=Purchase?300:0;',
         '    if(Purchase&&WFManufacturing::Occupied(E))return nullptr;\n    const int Qty=Purchase?4:0,Fee=Purchase?300:0;')
    edit('Private/WayfarerShipProfile.cpp','    if(Profile==TEXT("cold_chain")&&!OwnedCold(E)&&I(',
         '    if(Profile==TEXT("cold_chain")&&!OwnedCold(E)&&WFManufacturing::Occupied(E))return Reject("已有冷链组件制造工单。");\n    if(Profile==TEXT("cold_chain")&&!OwnedCold(E)&&I(')
    include('Private/WayfarerProcessing.cpp')
    edit('Private/WayfarerProcessing.cpp','||Occupied(E)||!Has(E,"market")','||Occupied(E)||WFManufacturing::Occupied(E)||!Has(E,"market")')
    edit('Private/WayfarerProcessing.cpp','    if(Occupied(E))return Reject("已有加工单，领取成品后可再下单。");',
         '    if(Occupied(E))return Reject("已有加工单，领取成品后可再下单。");\n    if(WFManufacturing::Occupied(E))return Reject("请先完成组件制造工单。");')
    include('Private/WayfarerEconomy.cpp')
    edit('Private/WayfarerEconomy.cpp','        else if(Kind.StartsWith(TEXT("processing_")))',
         '        else if(Kind.StartsWith(TEXT("module_"))){if(I(D,"state_schema")<WFManufacturing::Schema||!WFManufacturing::Replay(Replay,Entry))return false;}\n        else if(Kind.StartsWith(TEXT("processing_")))')
    edit('Private/WayfarerEconomy.cpp','return WFRelayProject::Valid(D,Replay)&&WFProcessing::Valid(D,Replay)',
         'return WFManufacturing::Valid(D,Replay)&&WFRelayProject::Valid(D,Replay)&&WFProcessing::Valid(D,Replay)')
    include('Private/WayfarerCatalog.cpp')
    edit('Private/WayfarerCatalog.cpp','    if(WFShipProfile::Unsupported(D))return true;',
         '    if(WFManufacturing::Unsupported(D)||WFShipProfile::Unsupported(D))return true;')
    edit('Private/WayfarerBusiness.cpp','        else if(Kind==TEXT("ship_fit"))Investment+=N(R,"cost")-Delta;',
         '        else if(Kind==TEXT("ship_fit"))Investment+=N(R,"cost")-Delta;\n        else if(Kind==TEXT("module_fit"))Investment+=N(R,"cost");')
    edit('Private/WayfarerBusiness.cpp','    double HeldCost=0;',
         '    const auto Module=M(M(E,"manufacturing"),"job");const double ManufacturingCost=Module->Values.IsEmpty()?0:N(Module,"input_cost")+N(Module,"fee");\n    double HeldCost=0;')
    edit('Private/WayfarerBusiness.cpp','{"processingCost",ProcessingCost}',
         '{"processingCost",ProcessingCost},{"manufacturingCost",ManufacturingCost}')
    edit('Private/WayfarerBusiness.cpp','        if(Kind==TEXT("relay_install"))',
         '        if(Kind==TEXT("module_start")){if(Remaining>0)return {};HeldParts-=I(Row,"input_units");}\n        if(Kind==TEXT("relay_install"))')
    for filename in ('WayfarerManufacturing.h','WayfarerManufacturing.cpp','WayfarerSessionManufacturing.cpp'):
        name=('Public/' if filename.endswith('.h') else 'Private/')+filename
        assert not (SRC/name).exists()
        originals[name]=None;data[name]=(HERE/filename).read_text('utf8')
    overlay=HERE/'candidate';manifest=[]
    for name,text in data.items():
        p=overlay/name;p.parent.mkdir(parents=True,exist_ok=True)
        encoded=text.encode('utf8')
        if not p.exists() or p.read_bytes()!=encoded:p.write_bytes(encoded)
        manifest.append(dict(path=name,originalSHA256=originals[name],candidateSHA256=hashlib.sha256(p.read_bytes()).hexdigest()))
    (overlay/'manifest.json').write_bytes((json.dumps(dict(task='MAIN445',isolated=True,installed=False,changes=manifest),indent=2)+'\n').encode())
    return {name:(overlay/name).read_bytes() for name in data}

if __name__=='__main__':print('Isolated candidate files:',len(build()))
