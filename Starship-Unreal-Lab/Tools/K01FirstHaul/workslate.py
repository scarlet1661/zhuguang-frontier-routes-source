"""Use the real flight selection and physical cargo jobs for player readouts."""
def apply(read,write,unit,patch,version):
    f="WayfarerCargo.h"
    s=patch(read(f),"    int PendingOutboundAt(int Slot) const;", """    int PendingOutboundAt(int Slot) const;
    int PendingInboundAt(int Slot) const {
        int Units=0;
        for(int J=Returning?1:0;J<Jobs.Num();++J)
            if(!Jobs[J].Outbound&&Jobs[J].Slot==Slot)Units+=Jobs[J].Load.Units;
        return Units;
    }""")
    write(f,s)
    f="WayfarerHoldPlan298.h"
    s=read(f)
    a=s.index('        Text(22,0,TEXT("货位分布")')
    b=s.index('        const int Received=',a)
    s=s[:a]+unit('manifest_slots.inl')+'\n'+s[b:]
    s=patch(s,'Dim=Color(TEXT("779093")),Rule=Color(TEXT("395052"))','Dim=Color(TEXT("869fab")),Rule=Color(TEXT("385568"))')
    s=patch(s,'const auto Amber=Color(TEXT("ffb547"))','const auto Amber=Color(TEXT("f1c181"))')
    s=patch(s,'Text(694,Stop[i]-15,Names[i],18,Here?Ink:Dim);','Text(689,Stop[i]-15,Names[i],18,Here?(AtRest?Mint:Ink):Dim);')
    write(f,s)
    f="WayfarerStarMap581.inl"
    s=read(f)
    s=patch(s,"                Nodes.Add(N);Center+=N.P;",'''                // A planetary marker represents a port group, not the dock.
                // Preserve the body and name the relevant berth underneath it.
                auto Pin=[&](const FString& Key){
                    for(int I:C.Members)if(Ports[I].Id==Key&&Ports[I].Name!=N.Name){
                        N.Name+=TEXT("\\n")+Ports[I].Name;return true;
                    }
                    return false;
                };
                if(N.Current)Pin(Dock);
                else if(N.Preview)Pin(Candidate);
                else if(N.Committed)Pin(Destination);
                Nodes.Add(N);Center+=N.P;''')
    s=patch(s,'FVector2f(750,32)','FVector2f(750,84)')
    s=patch(s,'const double H=FMath::Max(22.,double(N.R)*.84);','const double H=FMath::Max(22.,double(N.R));')
    write(f,s)
    f="WayfarerNavigation580.inl"
    s=read(f)
    s=patch(s,'BenchButton(TEXT("map:travel"),TEXT("启航 · C")','BenchButton(TEXT("map:travel"),HasPortBoard()&&UI.Units==0?TEXT("空船启航 · C"):TEXT("启航 · C")')
    s=patch(s,'if(!Sub.IsEmpty())Line(Card,Sub,21);','''if(!Sub.IsEmpty())Line(Card,Sub,21);
        if(HasPortBoard()&&UI.Units==0&&!Pending&&Target!=S(D,"dockedId"))
            Line(Card,TEXT("尚未接单，船上无货。"),18);''')
    a=s.index('            if(Stage==TEXT("remote")')
    b=s.index('        }\n        Right->AddSlot().FillHeight(1)',a)
    s=s[:a]+'''            const bool Local=Stage==TEXT("local");
            const auto Offer=M(Task,"offer");
            FString Indication;
            if(Stage==TEXT("remote"))Indication=S(Task,"targetId").IsEmpty()?TEXT("异地接单"):Port+TEXT("接单");
            else if(Stage==TEXT("loaded"))Indication=TEXT("送往")+Port;
            else if(Stage==TEXT("accepted"))Indication=TEXT("已接单");
            else if(Local)Indication=TEXT("送往")+WFEconomy::PortName(S(Offer,"destination"));
            const bool Pressed=NavigationTask580==Id;
            const bool Active=Action==TEXT("preview")||(Action==TEXT("orders")&&UI.Docked);
            auto Row=SNew(SHorizontalBox);
            Row->AddSlot().FillWidth(1).VAlign(VAlign_Center)[WatchLabel(Caption,20,Pressed?WFBenchColor::Amber:Active?WFBenchColor::Text:WFBenchColor::Muted)];
            Row->AddSlot().AutoWidth().VAlign(VAlign_Center)[WatchLabel(Indication,17,WFBenchColor::Secondary)];
            auto ButtonRow=SNew(SButton).ButtonStyle(&WFBenchColor::Style(EBenchControl::Row,Pressed,false,false)).IsEnabled(Active).IsFocusable(false).HAlign(HAlign_Fill)
                .ContentPadding(0).OnClicked_Lambda([this,Id](){if(!BlockSeatCommand())NavigationTaskClick580(Id);return FReply::Handled();})
                    [SelectedContent(SNew(SBox).Padding(FMargin(14,10))[Row],Pressed,EBenchControl::Row)];
            ButtonRow->SetOnMouseDoubleClick(FPointerEventHandler::CreateLambda([](const FGeometry&,const FPointerEvent&){return FReply::Handled();}));
            if(WFPackageAudit::Requested()||IsRunningCommandlet()){
                AuditButtons.Add(TEXT("map:task:")+Id,ButtonRow);
                AuditButtons.Add(Caption,ButtonRow);
            }
            TaskList->AddSlot().AutoHeight().Padding(0,0,0,3)[ButtonRow];
''' + s[b:]
    write(f,s)
