"""K01 loading. Guard the stroke about to run. Leave the scripted C03 and shared watch clocks intact."""

MEMBER = """    enum class EYield342 : uint8 { Clear, Lift, Gate, Fork, Tray, Cart, Belt };
    EYield342 Halt342=EYield342::Clear;
    float SweepTime342=0.f;
"""


def install(change, read, unit):
    src=read("WayfarerCargo.cpp")
    assert src.count("bool FWayfarerCargo::Occupied(")==1
    mount='    bool StoppedByCrew=false;'
    change('Cargo.h',(mount, MEMBER+mount))
    status='return Waiting?TEXT("装卸暂停：请离开货梯和搬运通道"):Busy()?'
    blocker='    if(!CustomRig&&Crew&&Crew->X>5.4f&&Crew->X<7.5f&&FMath::Abs(Crew->Z)<1.35f&&Crew->Y> -1.9f&&Crew->Y<2){Waiting=true;return;}'
    drive='LiftHeight=FMath::Lerp(-1.635f,0.f,Clamp((T-4.9f)/1.2f));if(T>8)LiftHeight=FMath::Lerp(0.f,-1.635f,Clamp((T-8)/.5f));GateHeight=1.3f*FMath::Min(Clamp((T-6.1f)/.55f),Clamp((7.95f-T)/.55f));'
    belt='    if(Gripping){auto Home=Homes[Job.Slot]'
    mark='    if(CustomRig)Set(marker,"rig",Vessel.Id);'
    remember="""if(!CustomRig&&Returning&&Outbound&&HasReceivingDock()&&Received.Num()>FirstBatchReceipt){
        const auto& Last=Received.Last();
        if(Last.BeltTime>FMath::Min(ReturnClock,4.08f)+.0001f)
            Set(marker,"quay_belt",double(Last.BeltTime));
    }
    """
    # Optional presentation clock within the existing handling envelope. No
    # writes to the ledger. Retain the subsequent posted-amount floor check.
    seek='    if(!SeekMechanism(Trial,Mark,Off))return false;'
    restore="""
    if(Has(Mark,"quay_belt")){
        const float Clock=N(Mark,"quay_belt");
        if(!Off||!Trial.Returning||!Trial.HasReceivingDock()||Trial.Received.Num()<=Trial.FirstBatchReceipt||
           !FMath::IsFinite(Clock)||Clock<Trial.Received.Last().BeltTime-.0001f||Clock>4.08f||
           Trial.ReturnClock<.55f||!FMath::IsNearlyEqual(Trial.Received.Last().Position.X,FaceRow,.001f))return false;
        Trial.Received.Last().BeltTime=Clock;
    }"""
    # Two markers cover a market transaction and a signed contract.
    found=[a for a in src.splitlines() if mark.strip()==a.strip()]
    assert len(found)==2 and len(set(found))==2
    def remember_in(a):
        prefix=a[:len(a)-len(a.lstrip())]
        return prefix+remember.replace('\n','\n'+prefix).rstrip()+'\n'+a
    change('Cargo.cpp',
        (status,'\n'+"""    if(Waiting){
        switch(Halt342){
        case EYield342::Lift:return TEXT("请离开货梯");
        case EYield342::Gate:return TEXT("请退出货舱门槛");
        case EYield342::Fork:return TEXT("请让开货叉");
        case EYield342::Tray:return TEXT("请让开托盘");
        case EYield342::Cart:return Returning?TEXT("请让出回车道"):TEXT("请让开搬运车");
        case EYield342::Belt:return TEXT("请让开输送带");
        default:return TEXT("请让出搬运通道");
        }
    }
    """+'return Busy()?'),
        ('bool FWayfarerCargo::Occupied(',unit('guard342.inl')+'\nbool FWayfarerCargo::Occupied('),
        (drive,'const WFGuard342::Drive Pose(T);LiftHeight=Pose.Lift;GateHeight=Pose.Gate;'),
        ('Outbound=Job.Outbound;StoppedByCrew=false;', 'Outbound=Job.Outbound;StoppedByCrew=false;SweepTime342=0.f;Halt342=EYield342::Clear;'),
        ('if(!BoardingReady)return;auto Job=Jobs[0];','if(!BoardingReady)return;auto Job=Jobs[0];\n    const bool NewCycle342=OriginPending;Halt342=EYield342::Clear;'),
        (blocker,unit('stroke342.inl').rstrip()),
        ('if(StoppedByCrew){','if(CustomRig&&StoppedByCrew){'),
        ('const float Before=Box.BeltTime;', '''// The just-deposited load still straddles this fork for .55 s.
        // Older trays continue independently while the truck yields.
        if(Waiting&&Outbound&&Returning&&ReturnClock<.55f&&j==Received.Num()-1)continue;
        const float Before=Box.BeltTime;'''),
        ('if(A.X!=B.X&&Occupied(A,B,Crew)){','if(A.X!=B.X&&Crew&&WFGuard342::Person{*Crew}.Load(A,B)){\n            Halt342=EHold342::Belt;'),
        (belt,'    if(Waiting)return;\n'+belt),
        ('if(Occupied(GripBase,Home,Crew))','if(CustomRig&&Occupied(GripBase,Home,Crew))'),
        ('if(a.X!=b.X && Occupied(a,b,Crew)){Waiting=true;return;}','if(a.X!=b.X&&WFGuard342::Person{*Crew}.Load(a,b)){Halt342=EHold342::Belt;Waiting=true;return;}'),
        ('if(Occupied(RoverPosition,Next,Crew)){StoppedByCrew=', 'if(CustomRig&&Occupied(RoverPosition,Next,Crew)){StoppedByCrew='),
        ('if(Occupied(CarrierPosition,NextAt,Crew)||Occupied(RoverPosition,BaseAt,Crew)||Occupied(NextAt,BaseAt,Crew))',
         'if(CustomRig&&(Occupied(CarrierPosition,NextAt,Crew)||Occupied(RoverPosition,BaseAt,Crew)||Occupied(NextAt,BaseAt,Crew)))'),
        ('\n'+found[0]+'\n','\n'+remember_in(found[0])+'\n'), ('\n'+found[1]+'\n','\n'+remember_in(found[1])+'\n'),
        (seek,seek+restore))
    change('Interface225.cpp',
        ('R.NextId=ShowSaveFailure?TEXT("retry_save"):!G.Aboard()?', 'R.NextId=ShowSaveFailure?TEXT("retry_save"):G.Cargo.Busy()&&G.Cargo.Waiting?TEXT("wait_cargo"):!G.Aboard()?'),
        ('else if(G.Cargo.Waiting)R.Next=TEXT("让开搬运通道");','else if(G.Cargo.Waiting)R.Next=G.Cargo.Status();'))
    change('ClientHUD.cpp',('if(G.Cargo.Busy())return G.Cargo.Waiting?TEXT("请让出搬运通道"):',
                           'if(G.Cargo.Busy())return G.Cargo.Waiting?G.Cargo.Status():'))
