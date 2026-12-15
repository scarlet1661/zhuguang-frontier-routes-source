"""One source per decision. Keep the signed invoice separate from yard inventory."""
def apply(read,write,unit,patch,version):
    f='WayfarerWorkbench298.inl'
    s=read(f)
    # Two pure-number faces lack ideographs. The source of truth is the
    # string's writing system, not a caller's (possibly outdated) hint.
    s=patch(s,'const FSlateFontInfo FaceInfo=Numeric&&FPaths::FileExists(Face)?',
        'const FSlateFontInfo FaceInfo=Numeric&&FCString::IsPureAnsi(*Value)&&FPaths::FileExists(Face)?')
    s=patch(s,'Row298(Right,Role,Name);','''const auto OrderKey=S(Ticket,"order_key");
        const auto FreightName=(Promised||InPort)&&!OrderKey.IsEmpty()?S(G.Session.OrderOffer(OrderKey),"name"):FString();
        Row298(Right,FreightName.IsEmpty()?FString(Role):FreightName,Name);''')
    s=patch(s,'const auto Role=Promised?TEXT("送往"):InPort?TEXT("交付港"):TEXT("停靠港");',
        'const auto Role=Promised||InPort?TEXT("目的地"):TEXT("停靠港");')
    s=patch(s,'if(!Cargo.Busy())Line(Right,S(Bound,"name"),22);',
            'if(!Cargo.Busy()&&!Promised)Line(Right,S(Bound,"name"),22);')
    # Cargo already shows on board / on truck / in store. Don't repeat
    # a received number in prose. Only attach consequences to this receipt.
    i=s.index('            if(Selected==TEXT("meadow_return")&&!WFEconomy::DueFreight(Live))')
    j=s.index('        },19);',i)
    s=s[:i]+'''            const auto& Car=Runtime->Game->Cargo;
            const auto Book=M(M(Live,"economy"),"dispatch");
            const auto Last=M(Book,"last");
            const auto Code=S(M(Live,"receipt"),"id");
            const bool Posted=!Code.IsEmpty()&&S(Last,"id")==Code&&S(Last,"order")==Selected&&
                I(Last,"total")>0&&I(Last,"total")==I(Last,"posted");
            const bool Unloading=Car.TransferOutbound() && Car.PendingUnits()>0;
            if(Unloading||WFEconomy::DueFreight(Live)>0){
                if(Selected==TEXT("greenhouse"))return FString(TEXT("收货方   三号温室"));
                if(Selected==TEXT("meadow_return"))return FString(TEXT("收货方   启明港"));
                return FString(TEXT("收货方   观测组"));
            }
            if(Selected==TEXT("relief")){
                if(Posted)return FString::Printf(TEXT("观测组的补给够用 %d 班"),WFEconomy::WatchShifts(M(Live,"economy")));
                return FString(TEXT("收货方   观测组"));
            }
            if(Selected==TEXT("meadow_return")){
                if(Posted)return FString(TEXT("合作社的首批收成已入库"));
                return FString(TEXT("合作社首批收成"));
            }
            if(!Posted)return FString(TEXT("收货方   三号温室"));
            return WFEconomy::PortWatch(Live,Selected,S(M(Live,"flight"),"dock"),true);
'''+s[j:]
    # Remove the duplicate textual cargo flow in the superseded restoring branch.
    i=s.index('            if(G.Cargo.Busy()&&G.Cargo.TransferOutbound()&&Pump&&AtLift){')
    j=s.index('            if(!AtBoard||I(Site,"playerUnits")>0)',i)
    s=s[:i]+s[j:]
    # A comparison view, not a second order screen.
    s=patch(s,'TSharedRef<SWidget> OfferColumns(const Map& Item,bool Selected,bool Header){',
        'TSharedRef<SWidget> OfferColumns(const Map& Item,bool Selected,bool Header,bool PreviewOnly=false){')
    s=patch(s,'WatchLabel(CargoName,Header?16:19,Selected?WFBenchColor::Amber:Ink)',
        'WatchLabel(CargoName,Header?16:19,Selected&&!PreviewOnly?WFBenchColor::Amber:Ink)')
    s=patch(s,'const auto Soft=Selected?Ink298(TEXT("ffdf9d")):Fit?WFBenchColor::Secondary:WFBenchColor::Muted;',
        'const auto Soft=Selected?(PreviewOnly?WFBenchColor::Text:Ink298(TEXT("ffdf9d"))):Fit?WFBenchColor::Secondary:WFBenchColor::Muted;')
    s=patch(s,'Row->AddSlot().FillWidth(.341f).VAlign(VAlign_Center)[WatchLabel(CargoName',
        'Row->AddSlot().FillWidth(PreviewOnly?.300f:.341f).VAlign(VAlign_Center)[WatchLabel(CargoName')
    s=patch(s,'Row->AddSlot().FillWidth(.152f).VAlign(VAlign_Center)[WatchLabel(Readout,16,Need>0?Soft:Signal)];',
        '''if(PreviewOnly)
        Row->AddSlot().FillWidth(.11f).VAlign(VAlign_Center)[WatchLabel(Header?TEXT("温控"):B(Item,"cold")?TEXT("冷藏"):TEXT("常温"),16,Soft)];
    Row->AddSlot().FillWidth(.152f).VAlign(VAlign_Center)[WatchLabel(Readout,16,Need>0?Soft:Signal)];''')
    start=s.index('void BerthBoard(')
    end=s.index('void Orders299(',start)
    a=s[start:end]
    a=patch(a,'TEXT("本港报价")','TEXT("下趟报价")')
    a=patch(a,'Header->AddSlot().AutoWidth().VAlign(VAlign_Bottom)[WatchLabel(TEXT("未接单"),18,WFBenchColor::Secondary)];','')
    a=patch(a,'ChartWindow(Body,Place,TEXT("运输条件"),true,B(Active,"cold")?TEXT("冷藏"):TEXT("常温"));','')
    a=patch(a,'OfferColumns(Make(),false,true)','OfferColumns(Make(),false,true,true)')
    a=patch(a,'[SelectedContent(OfferColumns(Deal,Selected,false),Selected,EBenchControl::Row)]',
            '[OfferColumns(Deal,Selected,false,true)]')
    s=s[:start]+a+s[end:]
    s=patch(s,'BerthBoard(Mid);','''BerthBoard(Mid);
            if(CargoDesk298()&&Cargo.Busy())BayView298(Right);''')
    s=patch(s,'}else AccountTotal(Right,TEXT("运费已入账"),I(LastReceipt,"net"),true);','''}else if(Browse)
            Row298(Right,TEXT("本趟已收"),FString::Printf(TEXT("%+d CR"),I(LastReceipt,"net")),WFBenchColor::Good,true);
        else AccountTotal(Right,TEXT("运费已入账"),I(LastReceipt,"net"),true);''')
    s=patch(s,'FString Name=Repair?TEXT("维修"):TEXT("装卸");','''FString Name=Repair?TEXT("维修"):ReadingBerthBoard&&G.Cargo.Busy()?TEXT("看卸货"):TEXT("装卸");''')
    s=patch(s,'''            if(ReadingBerthBoard)
                BenchAction(TEXT("quay:back"),TEXT("看卸货"),[this](){ReadingBerthBoard=false;Rebuild();});
            else BenchAction(TEXT("quay:browse"),''',
            '''            if(!ReadingBerthBoard)BenchAction(TEXT("quay:browse"),''')
    s=patch(s,'}else BenchAction(TEXT("act:next"),OrderStepLabel(TEXT("next")),[this](){OpenNextOrders();},CanRefresh,CanRefresh&&!QuoteOnLanding);',
        '''}else BenchAction(TEXT("act:next"),Browse&&UnsavedOrderStep!=TEXT("next")?FString(TEXT("核对委托")):OrderStepLabel(TEXT("next")),[this](){OpenNextOrders();},CanRefresh,CanRefresh&&!QuoteOnLanding);''')
    s=patch(s,'RetryWorkDeparture()?TEXT("重试启航   C"):TEXT("启航   C")',
            '''RetryWorkDeparture()?TEXT("重试启航   C"):
                Ready&&G.Session.Allowed(TEXT("next"))&&!UI.Units&&!PhysicallyOnBoard(Cargo)?TEXT("空船启航   C"):TEXT("启航   C")''')
    write(f,s)
