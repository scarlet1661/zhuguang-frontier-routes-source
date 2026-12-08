"""Compose accepted isolated work; never modify production or author sources."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
LAB=Path(__file__).resolve().parents[2];HERE=Path(__file__).parent;E=LAB/'Automation/Evidence/Cargo451'
sys.path.insert(0,str(LAB/'Tools'))
from Session370.capture import read,write,sha
from Workflow.plan import create
from Workflow.shared_markdown import insert_before
SRC=LAB/'Plugins/WayfarerRuntime/Source/WayfarerRuntime'
def sub(body,a,b):
    assert body.count(a)==1,(a,body.count(a))
    return body.replace(a,b)
def build():
    data={};orig={}
    for task in ('Shipbuilding450','Vessel449'):
        old=read(LAB/'Automation/Evidence'/task/'candidate.json')
        for row in old['changes']:
            name=row['path'];p=LAB/'Tools'/task/'candidate'/name
            assert sha(p)==row['sha256']
            if row['baseline']:assert sha(SRC/name)==row['baseline']
            data[name]=p.read_text('utf-8-sig');orig[name]=row['baseline']
    h=data['Public/WayfarerCargo.h']
    h=sub(h,'struct FWayfarerReceived', (HERE/'rig.h').read_text('utf8')+'\nstruct FWayfarerReceived')
    h=sub(h,'public:\n','''public:
    FWayfarerCargo();
    bool ConfigureVessel(const WFVessel::FDefinition& Definition,int Capacity,const TArray<FWayfarerCargoTrack>& Routes,const WFData::Map& State);
    bool UsesCustomRig() const{return CustomRig;}
    int SlotCapacity(int Slot) const;
''')
    h=h.replace('FVector3f Homes[5];','TArray<FVector3f> Homes;').replace('bool BayVisible[5]={false,false,false,false,false};','TArray<bool> BayVisible;')
    h=h.replace('void Sync(','bool Sync(').replace('void Enqueue(','bool Enqueue(')
    h=sub(h,'private:\n','''private:
    bool CustomRig=false;
    WFVessel::FDefinition Vessel;
    int VesselCapacity=0;
    TArray<FWayfarerCargoTrack> Tracks;
    bool PlanCurrent(const WFData::Map& D,TArray<FWayfarerBay>& Out) const;
    FWayfarerCargoKey Sample(float Time) const;
    float TripEnd() const;
    float ReceiptTime() const;
    FVector3f ParkPosition() const;
''')
    data['Public/WayfarerCargo.h']=h
    c=data['Private/WayfarerCargo.cpp']
    c=sub(c,'void FWayfarerCargo::Sync(const Map& D){State=Clone(D);Visible=Plan(D);for(int32 J=0;J<5;J++)SetBay(J,Visible[J]);}',
        'bool FWayfarerCargo::Sync(const Map& D){TArray<FWayfarerBay> P;if(!PlanCurrent(D,P))return false;State=Clone(D);Visible=MoveTemp(P);for(int32 J=0;J<Visible.Num();J++)SetBay(J,Visible[J]);return true;}')
    c=sub(c,'void FWayfarerCargo::Enqueue','bool FWayfarerCargo::Enqueue')
    c=sub(c,'State=Clone(After);auto Old=Plan(Before),New=Plan(After);bool WasBusy=Busy();','TArray<FWayfarerBay> Old,New;if(!PlanCurrent(Before,Old)||!PlanCurrent(After,New))return false;State=Clone(After);bool WasBusy=Busy();')
    c=sub(c,'for(int32 J=0;J<5;J++){int32 Difference','for(int32 J=0;J<New.Num();J++){int32 Difference')
    c=sub(c,'while(Changed.Num()<BayCapacity[J])Changed.Add(Make());Jobs.Add({J,Leaving,Profile(Changed,J),New[J]});','while(Changed.Num()<SlotCapacity(J))Changed.Add(Make());Jobs.Add({J,Leaving,ProfileFor(Changed,J,New[J].Upper),New[J]});')
    c=sub(c,'else if(!Busy())Sync(After);','else if(!Busy())Sync(After);return true;')
    c=sub(c,'At(Outbound?10.9f:0);RoverPosition=FVector3f(28,-1.635f,0);','At(Outbound?TripEnd():0);RoverPosition=ParkPosition();')
    c=sub(c,'void FWayfarerCargo::BeginReturn(bool Approach){','''void FWayfarerCargo::BeginReturn(bool Approach){
    if(CustomRig){ReturnClock=0;ReturnStart=Approach?0:Outbound?ReceiptTime():TripEnd();ReturnEnd=Approach?TripEnd():0;ReturnHead=RoverPosition;ReturnTail=Approach?Base(TripEnd()):ParkPosition();return;}
''')
    c=sub(c,'int32 Slot=Jobs[0].Slot;auto Home=Homes[Slot];','if(CustomRig)return CargoMetres(Sample(T).CaseCm);\n    int32 Slot=Jobs[0].Slot;auto Home=Homes[Slot];')
    c=sub(c,'Base(float T) const {auto P=At(T);','Base(float T) const {if(CustomRig)return CargoMetres(Sample(T).RoverCm);auto P=At(T);')
    c=sub(c,'Machinery(float T){','Machinery(float T){if(CustomRig){auto K=Sample(T);LiftHeight=K.LiftCm/100;GateHeight=K.GateCm/100;EntryOpening=K.Door;return;}')
    c=sub(c,'Waiting=false;if(!Busy()||!BoardingReady)return;','if(!FMath::IsFinite(Dt)||Dt<0)return;Waiting=false;if(!Busy()||!BoardingReady)return;')
    c=sub(c,'if(Crew&&Crew->X>5.4f','if(!CustomRig&&Crew&&Crew->X>5.4f')
    c=c.replace('GripBase=Base(10.9f)','GripBase=Base(TripEnd())').replace('Outbound?10.9f-Elapsed:Elapsed','Outbound?TripEnd()-Elapsed:Elapsed').replace('Elapsed>=(Outbound?12.9f:10.9f)','Elapsed>=(Outbound?TripEnd()-ReceiptTime():TripEnd())')
    c=c.replace('LiftHeight=-1.635f;GateHeight=EntryOpening=0;Sync(', 'LiftHeight=CustomRig?Tracks[0].Keys[0].LiftCm/100:-1.635f;GateHeight=EntryOpening=0;Sync(')
    # Helpers precede use, while legacy interpolation remains byte-for-byte intact.
    c=sub(c,'const int32 FWayfarerCargo::BayCapacity[5]={8,8,4,8,4};','const int32 FWayfarerCargo::BayCapacity[5]={8,8,4,8,4};\n'+(HERE/'rig.cpp').read_text('utf8'))
    data['Private/WayfarerCargo.cpp']=c
    for name in ('Public/WayfarerCargoPresentation.h','Private/WayfarerCargoPresentation.cpp'):
        data[name]=(SRC/name).read_text('utf-8-sig');orig[name]=sha(SRC/name)
    h=data['Public/WayfarerCargoPresentation.h']
    h=sub(h,'    void Sync(','''    // Reuse the cargo library, but never drive K01 mechanisms for another vessel.
    bool ConfigureVessel(const WFVessel::FDefinition& Definition,int Capacity,const TArray<FWayfarerCargoTrack>& Routes,const WFData::Map& Value);
    void Sync(''')
    data['Public/WayfarerCargoPresentation.h']=h
    c=data['Private/WayfarerCargoPresentation.cpp']
    c=sub(c,'void AWayfarerCargoPresentation::Sync(','''bool AWayfarerCargoPresentation::ConfigureVessel(const WFVessel::FDefinition& Definition,int Capacity,const TArray<FWayfarerCargoTrack>& Routes,const Map& Value)
{
    if(!Ready||Ship||!Model.ConfigureVessel(Definition,Capacity,Routes,Value))return false;
    for(auto C:Bays)Erase(C);Bays.Empty();BayKeys.Empty();Erase(Carrier);Carrier=nullptr;CarrierKey.Empty();
    State=Clone(Value);Apply();return true;
}
void AWayfarerCargoPresentation::Sync(''')
    c=sub(c,'FWayfarerCargo::BayCapacity[Bay.Index]','Model.SlotCapacity(Bay.Index)')
    c=sub(c,'if(!Ready)return;State=Clone(D);Model.Sync(D);Apply();','if(!Ready||!Model.Sync(D))return;State=Clone(D);Apply();')
    c=sub(c,'if(!Ready)return;State=Clone(After);Model.Enqueue(Before,After);Apply();','if(!Ready||!Model.Enqueue(Before,After))return;State=Clone(After);Apply();')
    c=sub(c,'FString R=FString::FromInt(Bay.Index)+(Secured?TEXT("S"):TEXT("L"));','FString R=FString::FromInt(Bay.Index)+(Secured?TEXT("S"):TEXT("L"))+(Bay.Upper?TEXT("U"):TEXT("D"))+FString::FromInt(Model.SlotCapacity(Bay.Index));')
    c=sub(c,'if(!Ready||Model.Visible.Num()!=5)return;bool Secured=B(State,"secured");','''if(!Ready||Model.Visible.Num()!=Model.Homes.Num())return;bool Secured=B(State,"secured");
    if(Bays.Num()!=Model.Visible.Num()){for(auto C:Bays)Erase(C);Bays.Empty();Bays.SetNum(Model.Visible.Num());BayKeys.Empty();BayKeys.SetNum(Model.Visible.Num());}''')
    c=sub(c,'for(int J=0;J<5;J++){auto K=Key','for(int J=0;J<Model.Visible.Num();J++){auto K=Key')
    c=sub(c,'if(Ship){Ship->SetDoor','if(Ship&&!Model.UsesCustomRig()){Ship->SetDoor')
    data['Private/WayfarerCargoPresentation.cpp']=c
    rows=[]
    for name,body in data.items():
        p=HERE/'candidate'/name;p.parent.mkdir(parents=True,exist_ok=True);b=body.encode()
        if not p.exists() or p.read_bytes()!=b:p.write_bytes(b)
        rows.append(dict(path=name,baseline=orig[name],sha256=sha(p)))
    write(E/'candidate.json',dict(task='MAIN451',installed=False,changes=rows))
    write(E/'test-plan.json',create([p.relative_to(LAB).as_posix() for p in HERE.rglob('*') if p.is_file()],task='MAIN451',test_only=True,impacts=('core','transaction'),scope_review='Combine accepted449/450 with dynamic cargo queues/tracks/presentation. Default K01 exact transfer oracle, four8U full loading/unloading with occupancy and final return, invalid rebind nonmutation, native reused cargo assets, one shipyard supply/withdraw and durable reopen. Full native domain baseline comparison; unchanged save codec/migration uses450 receipts. No playable C03 or GPU geometry/visual claim.'))
    return {n:(HERE/'candidate'/n).read_bytes() for n in data}
if __name__=='__main__':
    build()
    block='''## MAIN451 · 按船型装卸与搬运路径（Codex，2026-11-11，进行中）

上轮只核对MAIN449契约，无新增玩法。本轮复用449货位规划与450工单，在Tools/Cargo451合并隔离候选：货位数量/容量、货位与搬运车轨迹、货梯输出按船型绑定；默认红隼原时序和路径保留。动态货箱表现复用现装资源，不新造美术。新路径为UE厘米、显式时间关键点，只在装卸空闲且仓库清空时绑定，非法输入不改变旧布局。

先用合成四货位路径验证连续装卸、人员阻挡/恢复、最后归位与错误绑定，原生货箱/碰撞组件验证复用现装资源；合成路径不是雪鸮最终净空、门梯或整船扫掠通过。完整原生核心对448已记录基线，只复测受本次共享代码影响的部分，已验造船37项与迁移不重跑。原生后补证据，正式源码/桌面/编辑器448保持。

Claude仍按MAIN449做灰模与同包检修空间，不另派任务、不要求为工程合成路径重出包。个人档完全不访问，Unity与作者冻结包保持；普通令牌无窗口NullRHI、无GPU/OS输入，结束恢复宿主并清重复临时物。

'''
    for p in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        insert_before(p,'## MAIN450 · 委托造船材料、工单与归属',block,identity='## MAIN451 · 按船型装卸与搬运路径')
    print('MAIN451 isolated cargo prepared.')
