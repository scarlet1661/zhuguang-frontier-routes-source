"""C03 cabinet controls and deck guide; compose over accepted MAIN463 only."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
L=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=L/'Automation/Evidence/Vessel464'
sys.path.insert(0,str(L/'Tools'))
from Session370.capture import read,write,sha
SRC=L/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'

def build():
    base=L/'Tools/Vessel463/candidate'
    data={p.relative_to(base).as_posix():p.read_text('utf8') for p in base.rglob('*') if p.is_file()}
    def edit(n,a,b):
        if n not in data:data[n]=(SRC/n).read_text('utf-8-sig')
        assert data[n].count(a)==1,(n,a)
        data[n]=data[n].replace(a,b,1)
    g='Private/WayfarerGameplay.cpp'
    edit(g,'if(Station==TEXT("equipment"))return Action==TEXT("spare");','if(Station==TEXT("equipment"))return In(Action,{"spare","kit_issue","kit_return"});')
    edit(g,'bool FWayfarerGameplay::Act(const FString& Action,const FString& Station)\n{', '''bool FWayfarerGameplay::Act(const FString& Action,const FString& Station)
{
    if(In(Action,{"kit_issue","kit_return"})){
        if(!VesselAboardArea.IsSet()||Panel!=TEXT("equipment")||Station!=Panel||!ActionAccessible(Action,Station)||Session.ReadOnly)return false;
        const auto Result=Session.MoveRepairKit(Action==TEXT("kit_issue"));Message=Result.Message;return Result.Ok;
    }''')
    v='Private/WayfarerView.cpp'
    edit(v,'FString Action(const FString& Id){','FString Action(const FString& Id){\n    if(Id==TEXT("kit_issue"))return TEXT("领用抢修包");\n    if(Id==TEXT("kit_return"))return TEXT("归还抢修包");')
    edit(v,'TArray<FString> Actions(const FWayfarerGameplay& G,const FString& At){TArray<FString> Result;', '''TArray<FString> Actions(const FWayfarerGameplay& G,const FString& At){TArray<FString> Result;
    if(At==TEXT("equipment")&&G.VesselAboardArea.IsSet()&&!G.Session.ReadOnly){
        const auto E=M(G.Session.Data(),"economy"),Job=M(M(G.Session.Data(),"ship_drive"),"field_job");
        if(B(E,"kit_issued")){if(S(Job,"source")!=TEXT("issued"))Result.Add(TEXT("kit_return"));}
        else if(I(E,"repair_kits")>(S(Job,"source")==TEXT("cabinet")?1:0))Result.Add(TEXT("kit_issue"));
    }''')
    edit(v,'TEXT("生活区备件柜领取泵芯")','TEXT("备件柜领取泵芯")')
    c='Private/WayfarerInterface226.cpp'
    edit(c,' if(Id==TEXT("engineering")&&Has(D,"ship_drive")){', ''' if(Id==TEXT("equipment")&&G.VesselAboardArea.IsSet()){
    const auto E=M(D,"economy");const bool Held=B(E,"kit_issued");
    R.Status=I(E,"repair_kits")||I(E,"pump_cores")?TEXT("备件库存"):TEXT("柜内空");R.Next.Empty();
    R.Rows={{TEXT("柜内泵芯"),FString::Printf(TEXT("%d 件"),I(E,"pump_cores"))},
            {TEXT("柜内抢修包"),FString::Printf(TEXT("%d 件"),I(E,"repair_kits"))}};
    if(Held)R.Rows.Add({TEXT("随身抢修包"),TEXT("1 件")});
    if(B(E,"pump_issued"))R.Rows.Add({TEXT("随身泵芯"),TEXT("1 件")});
 }
 if(Id==TEXT("engineering")&&Has(D,"ship_drive")){''')
    h='Private/WayfarerVesselBinding.h'
    edit(h,'    bool ServiceStation(', '    WFData::Map DeckPlan() const;\n    FVector LocalPoint(const FVector& World) const;\n    bool ServiceStation(')
    data['Private/WayfarerVesselBinding.cpp']+='''
WFData::Map FWayfarerVesselBinding::DeckPlan() const {return IsC03()?M(Bindings,"deck"):WFData::Map();}
FVector FWayfarerVesselBinding::LocalPoint(const FVector& World) const {return IsC03()?Scene->Actor()->GetActorTransform().InverseTransformPosition(World):World;}
'''
    b='Private/WayfarerVesselBinding.cpp'
    edit(b,'#include "Engine/World.h"','#include "Engine/World.h"\n#include "Misc/FileHelper.h"\n#include "Misc/Paths.h"\n#include "HAL/FileManager.h"')
    edit(b,'bool AWayfarerGameRuntime::InitializeVesselPresentation(){VesselBinding=MakeShared<FWayfarerVesselBinding>(*this);return VesselBinding->Initialize(StartupError);}', '''bool AWayfarerGameRuntime::InitializeVesselPresentation()
{
    // Ordinary packaged clients load the same immutable bindings as native acceptance.
    const FString Path=FPaths::ProjectContentDir()/TEXT("Vessels/C03/bindings.json");
    if(VesselBindingData.IsEmpty()&&IFileManager::Get().FileExists(*Path)&&!FFileHelper::LoadFileToString(VesselBindingData,*Path)){
        StartupError=TEXT("船型资源读取失败，请修复游戏文件后重试。");return false;
    }
    if(!VesselBindingData.IsEmpty()&&S(Parse(VesselBindingData),"schema")!=TEXT("vessel-runtime/1")){
        StartupError=TEXT("船型资源格式不正确，请修复游戏文件后重试。");return false;
    }
    VesselBinding=MakeShared<FWayfarerVesselBinding>(*this);return VesselBinding->Initialize(StartupError);
}''')
    u='Private/WayfarerClientHUD.cpp'
    if '#include "WayfarerVesselBinding.h"' not in data[u]:edit(u,'#include "WayfarerShipyardPanel.h"','#include "WayfarerShipyardPanel.h"\n#include "WayfarerVesselBinding.h"')
    edit(u,'class SWayfarerDeck : public SLeafWidget','#include "WayfarerDeck464.inl"\nclass SWayfarerDeck : public SLeafWidget')
    edit(u,'if(!Runtime.IsValid()||!Runtime->Game)return Layer;auto& Game=*Runtime->Game;auto Size=G.GetLocalSize();', '''if(!Runtime.IsValid()||!Runtime->Game)return Layer;
        if(Runtime->VesselBinding&&Runtime->VesselBinding->IsC03())return PaintDeck464(*Runtime,Font,G,Out,Layer);
        auto& Game=*Runtime->Game;auto Size=G.GetLocalSize();''')
    # This older fallback is unreachable today, but must not describe rooms of another ship.
    edit(u,'else if(Panel==TEXT("map")){Line(Body,TEXT("船头 → 驾驶舱 → 生活区 / 登船口 → 货舱 → 维修区 → 船尾"),22);for(FString Id:{TEXT("bridge"),TEXT("crew"),TEXT("life"),TEXT("contracts"),TEXT("equipment"),TEXT("cargo"),TEXT("engineering"),TEXT("pump")})Line(Body,StationName(Id)+(G.NearbyStation()==Id?TEXT("  ← 当前位置"):TEXT("")));}',
         'else if(Panel==TEXT("map")){Body->AddSlot().FillHeight(1)[SNew(SWayfarerDeck).Runtime(Runtime.Get()).Font(Font)];}')
    data['Private/WayfarerDeck464.inl']=(T/'implementation/WayfarerDeck464.inl').read_text('utf8')
    bindings=read(L/'Automation/Evidence/Vessel463/bindings.json')
    layout=read(L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/staging-p0/data/layout.json')
    pieces={p['name']:p for p in layout['pieces']}
    def region(name,label):
        v=pieces[name]['V'];return dict(label=label,min=[min(x[k] for x in v) for k in range(2)],max=[max(x[k] for x in v) for k in range(2)])
    deck=dict(bounds=[-1500,-445,1000,445],regions=[region(f'cold_{i}_floor_pan',f'货位 {i}') for i in range(1,5)],
        markers=[dict(id='bridge',label='驾驶舱',position=[830,0,100]),dict(id='boarding',label='登船口',position=[160,290,-30])],source=str(L.parent/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-C03-playable-v1/staging-p0/data/layout.json'))
    for id,label in [('equipment','备件柜'),('engineering','系统诊断'),('pump','冷却泵组')]:
        deck['markers'].append(dict(id=id,label=label,position=bindings['services'][id]['feet']))
    bindings['deck']=deck
    for name,source in data.items():
        p=T/'candidate'/name;p.parent.mkdir(parents=True,exist_ok=True);b=source.encode()
        if not p.exists() or p.read_bytes()!=b:p.write_bytes(b)
    write(E/'bindings.json',bindings);write(E/'scene.json',read(L/'Automation/Evidence/Vessel463/scene.json'))
    write(E/'candidate.json',dict(task='MAIN464',installed=False,changes={p.relative_to(T/'candidate').as_posix():sha(p) for p in (T/'candidate').rglob('*') if p.is_file()}))
if __name__=='__main__':build()
