"""Paid, emptied and free to leave are three moments. The key says what is still in the way, the ledger keeps when the money came."""

CAUSE='''    FString DepartureCause()const{
        const auto& G=*Runtime->Game;const auto& C=G.Cargo;'''
END='''    bool RetryWorkDeparture()const{'''

def install(change,read,unit):
    wb=read('WayfarerWorkbench298.inl')
    # The reason is replaced as a whole. If somebody has worked on it since, stop here instead of undoing it.
    for x in (CAUSE,END):
        if wb.count(x)!=1:raise ValueError('departure reason has moved')
    cause=wb[wb.index(CAUSE):wb.index(END)]
    for x in ('return TEXT("待搬运车归位");','return TEXT("等待货物上架");','TEXT("卸货未完成"):TEXT("装货未完成");'):
        if cause.count(x)!=1:raise ValueError('departure reason has changed')
    change('Workbench298.inl',
        ('bool DockRefusal=false;','bool DockRefusal=false,ReasonAtKey107=false,Answered107=false;'),
        ('&&G.Aboard()&&G.Flight.CanTravel&&!G.Session.ReadOnly&&!G.Cargo.Busy();\n    }\n    bool CanDeliverFromHelm()const{',
         '&&G.Aboard()&&G.Flight.CanTravel&&!G.Session.ReadOnly&&!G.Cargo.Busy()&&\n            DepartureCause().IsEmpty();\n    }\n    bool CanDeliverFromHelm()const{'),
        ('TEXT("回位  %d 秒")','TEXT("搬运车归位  %d 秒")'),
        (cause,unit('berth107.inl')),
        # A blocked press is answered and spent. A refusal by the game itself stands in the same place,
        # also the second time, when the flight does not repeat a notice it has already given.
        ('''        const FString Why=DepartureCause();
        if(WFLane::StationBrake()||WFLane::AwaitingCrew())return;
        if(UI.Docked&&(!Why.IsEmpty()||!G.Aboard()||!G.Flight.CanTravel||G.Session.ReadOnly)){
            Refusal=Why.IsEmpty()?TEXT("暂不能启航"):Why;RefusalUntil=FPlatformTime::Seconds()+2.6;return;
        }
''','''        Answered107=false;Refusal.Empty();
        if(UI.Docked&&!DockReady()){
            Refusal=DepartureCause();RefusalUntil=FPlatformTime::Seconds()+2.6;return;
        }
'''),
        ('''        Runtime->Execute(TEXT("travel"));
        if(LeavingCargo&&G.Flight.State.Dock.IsEmpty()&&G.Flight.Cruise){
''','''        const FString Said107=G.Message;G.Message.Empty();
        Runtime->Execute(TEXT("travel"));
        Answered107=!G.Flight.State.Dock.IsEmpty()&&!G.Flight.Cruise&&!G.Flight.SaveFailed&&!WFLane::ExitTicket287();
        if(G.Message.IsEmpty())G.Message=Answered107?G.Flight.Notice:Said107;
        if(Answered107){Refusal=G.Message;RefusalUntil=FPlatformTime::Seconds()+2.6;}
        if(LeavingCargo&&G.Flight.State.Dock.IsEmpty()&&G.Flight.Cruise){
'''),
        # the ledger
        ('''            Row298(Right,TEXT("实收"),CR298(I(Bill,"net")),WFBenchColor::Good,true);
''','''            Row298(Right,TEXT("实收"),CR298(I(Bill,"net")),WFBenchColor::Good,true);
            const int Watch107=PaidWatch107(M(D,"economy"),I(M(Summary,"completed"),"end"));
            if(Watch107>=0)Row298(Right,TEXT("到账"),FString::Printf(TEXT("第 %d 班"),Watch107));
'''),
        # the stopover page
        ('''                if(!DockReady())Line(Detail,DepartureCause(),17);
''',''),
        ('''                BenchAction(TEXT("order:resume"),Label,[this](){Depart298();},DockReady(),true);
''','''                BenchActions->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(0,10,0,7)[BerthNote107(20,true)];
                if(DockReady())BenchAction(TEXT("order:resume"),Label,[this](){Depart298();},true,true);
                else{
                    BenchEnter=[this](){Depart298();};
                    BenchActions->AddSlot().AutoHeight().Padding(0,4)[BenchButton(TEXT("order:resume"),Label,[this](){Depart298();},true,false,false,true)];
                }
'''),
        # the work page: what the cart is doing is a caption, what keeps the ship is the headline and stands at the key
        ('            if(LiveCart.TransferOutbound()&&LiveCart.FeedingRack()>0)return FString(TEXT("货物上架中"));\n'
         '            if(WFLane::AwaitingCrew()||WFLane::StationBrake())return TruckStatus(LiveCart);\n',
         '''            if(WFLane::AwaitingCrew()||WFLane::StationBrake()){
                const FString Held107=TruckStatus(LiveCart);
                return Held107==DepartureCause()?FString():Held107;
            }
'''),
        ('''            return TruckStatus(LiveCart);
        },23);''','''            return TruckStatus(LiveCart);
        },19);'''),
        ('Service.Waiting?WFBenchColor::Loss:Service.Busy()?WFBenchColor::Amber:WFBenchColor::Good);',
         '''Service.Waiting?WFBenchColor::Loss:
            Runtime->Game->IntakeRetry>0.f||WFLane::AwaitingCrew()||WFLane::StationBrake()?WFBenchColor::Amber:WFBenchColor::Secondary);'''),
        ('''            auto Interlock=Dynamic([this](){
                const auto Until=RampClearance();
                return Until.IsEmpty()?DepartureCause():Until;
            },20);
            Interlock->SetColorAndOpacity(TAttribute<FSlateColor>::CreateLambda([this](){
                return FSlateColor(!Refusal.IsEmpty() && FPlatformTime::Seconds()<RefusalUntil?FLinearColor(1,.55,.125):FLinearColor(.75,.839,.859));
            }));
            BenchActions->AddSlot().AutoHeight().Padding(4,12,0,9)[Interlock];
        }
''','''        }
        if(UI.Docked){
            const bool Slip107=G.Session.WaitingForWarehouse()||Has(Ticket,"lane_pending");
            bool Step107=!Cargo.Busy()&&Slip107&&G.Session.Allowed(TEXT("next"));
            if(!Cargo.Busy()&&!Slip107)for(const TCHAR* Do107:{TEXT("load"),TEXT("test"),TEXT("release"),TEXT("deliver")})Step107|=G.Session.Allowed(Do107);
            BenchActions->AddSlot().AutoHeight().HAlign(HAlign_Left).Padding(0,10,0,7)[BerthNote107(23,false,!Step107)];
        }
'''),
        # the helm: one sentence, right of the key, so the key stays put while the words change
        ('''                if(SlipHold||RackHold){
                    Plate->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(14,5)
                    [WatchLabel(RackHold?TEXT("待签收"):TEXT("待港务回单"),21,WFBenchColor::Amber)];
                }else if(OffersAvailable){''','''                bool Key107=SlipHold||RackHold;
                if(!Key107&&OffersAvailable){'''),
        ('''    }else if(UI.Docked && G.Session.Allowed(TEXT("next")) && G.RemoteServices() && !G.Cargo.Busy()){''',
         '''    }else if(!Key107 && UI.Docked && G.Session.Allowed(TEXT("next")) && G.RemoteServices() && !G.Cargo.Busy()){'''),
        ('''            if(UI.Docked&&!Ready&&G.Cargo.Busy()&&!G.Cargo.FinalReturn()){
                auto Job=Dynamic([this](){
                    const auto& cart=Runtime->Game->Cargo;
                    if(!cart.Busy())return FString();
                    if(cart.Waiting||cart.DeskHold!=FWayfarerCargo::EWatchHold::Free)return TruckStatus(cart);
                    return FString(cart.TransferOutbound()?TEXT("卸货中"):TEXT("装货中"));
                },19);
                Job->SetAutoWrapText(false);
                Job->SetColorAndOpacity(WFBenchColor::Amber);
                Plate->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(10,0,0,0)[Job];
            }else if(UI.Docked&&!Ready&&G.Cargo.FinalReturn()){
                auto Until=Dynamic([this](){return RampClearance();},19);
                Until->SetAutoWrapText(false);
                Until->SetColorAndOpacity(WFBenchColor::Amber);
                Plate->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(10,0,0,0)[Until];
            }
''','''            Key107=true;
'''),
        ('                const bool RaisedDock=UI.Docked&&G.Seated&&(!G.External||',
         '''                if(UI.Docked&&!Pursuit404)Plate->AddSlot().AutoWidth().VAlign(VAlign_Center).Padding(0,0,8,0)[BerthNote107(20,true,Key107)];
                const bool RaisedDock=UI.Docked&&G.Seated&&(!G.External||'''),
        # bottom centre stays for the pages without a departure key
        ('auto Why=Dynamic([this](){return Refusal;},20);','auto Why=Dynamic([this](){return DockRefusal?Refusal:BerthLine107();},20);'),
        ('''            if(Bench==EBench::Work&&!RepairSection&&UI.Docked&&Runtime.IsValid()&&Runtime->Game&&Runtime->Game->Cargo.Busy()&&!DockRefusal)return EVisibility::Collapsed;
            if(Bench==EBench::Helm&&!DockRefusal&&UI.Docked&&Refusal==TEXT("回位后可启航")&&
                !ExtraServices&&!RampClearance().IsEmpty()&&!CanDeliverFromHelm()&&
                !Has(Runtime->Game->Session.Data(),"lane_pending"))return EVisibility::Collapsed;
''','''            if(ReasonAtKey107&&!DockRefusal)return EVisibility::Collapsed;
'''))
    change('ClientHUD.cpp',
        ('LastStructure=MoveTemp(Key);Builds++;','LastStructure=MoveTemp(Key);Builds++;ReasonAtKey107=false;'),
        # the button changes with the last obstacle, whatever that was
        ('if(Runtime->Game->Session.WaitingForWarehouse())Key+=TEXT("|await-inventory");',
         'if(Runtime->Game->Session.WaitingForWarehouse())Key+=TEXT("|await-inventory");\n        if(DockReady())Key+=TEXT("|clear");'),
        ('''(DockRefusal?!G.Cargo.Busy():((!G.Cargo.Busy()&&G.Aboard()&&G.Flight.CanTravel&&!G.Session.ReadOnly)||(!DepartureCause().IsEmpty()&&Refusal!=DepartureCause())))))Refusal.Empty();''',
         '''(DockRefusal?!G.Cargo.Busy():DockReady()&&!Answered107)))Refusal.Empty();'''),
        ('DisplayToast=(OrdinaryResume||Reflected||UnloadVisible||InPlace||QueueOnHelm287||',
         'DisplayToast=(OrdinaryResume||Reflected||UnloadVisible||InPlace||QueueOnHelm287||(ReasonAtKey107&&Answered107&&Refused107()&&Refusal==G.Message)||'),
        ('            Row->AddSlot().FillWidth(1)[Label(Entry.Caption,15)];\n',
         '''            const int Watch107=PaidWatch107(M(G.Session.Data(),"economy"),Entry.EntryIndex);
            if(Watch107>=0)Row->AddSlot().AutoWidth().VAlign(VAlign_Center)
                [SNew(SBox).MinDesiredWidth(92)[WatchLabel(FString::Printf(TEXT("第 %d 班"),Watch107),15,WFBenchColor::Secondary)]];
            Row->AddSlot().FillWidth(1)[Label(Entry.Caption,15)];
'''))
    change('Navigation580.inl',
        ('''        if(FPlatformTime::Seconds()-NavigationCommittedAt580<.5||!B(Navigation580.Read(*Runtime->Game),"canDepart"))return;
''','''        if(FPlatformTime::Seconds()-NavigationCommittedAt580<.5)return;
        if(ReasonAtKey107&&!DockReady()){Depart298();return;}
        if(!B(Navigation580.Read(*Runtime->Game),"canDepart"))return;
'''),
        ('''        if(Reason.IsEmpty())Reason=InFlight||Pending?S(D,"confirmReason"):S(D,"departureReason");
''','''        const bool Key107=Reason.IsEmpty()&&!InFlight&&!Pending;
        if(Reason.IsEmpty())Reason=InFlight||Pending?S(D,"confirmReason"):S(D,"departureReason");
'''),
        # the row stays as high as it was, the key below does not move
        ('''        if(Target!=S(D,"dockedId"))Card->AddSlot().AutoHeight().Padding(0,4)[
            SNew(SBox).MinDesiredHeight(38)[Reason.IsEmpty()?SNullWidget::NullWidget:Label(Reason,21)]];
''','''        if(Target!=S(D,"dockedId"))Card->AddSlot().AutoHeight().Padding(0,Key107?2:4)[
            SNew(SBox).MinDesiredHeight(Key107?42:38).HAlign(Key107?HAlign_Left:HAlign_Fill)
                [Key107?BerthNote107(21,true):Reason.IsEmpty()?SNullWidget::NullWidget:Label(Reason,21)]];
'''),
        ('B(D,"canDepart"),false,!(HasPortBoard()&&UI.Units==0),false,EBenchControl::Action,21,false)];',
         'true,false,!(HasPortBoard()&&UI.Units==0),!DockReady(),EBenchControl::Action,21,false)];'))
