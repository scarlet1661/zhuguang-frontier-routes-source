"""Two real hold lenses. Follow the pallet being worked on, then let the
pilot inspect the port side when 4 is fitted. No fake or replay frames."""
def install(read,write,unit,patch,version):
    f='WayfarerGameplayStellar.cpp'
    a='constexpr double Lead=.245;'
    write(f,patch(read(f),a,unit('transit_flush.inl')+'\n    '+a))
    f='WayfarerClientHUD.cpp'
    s=read(f)
    a='bool SideFeed=false,ReceivingFeed=false,ImageReady=false;'
    s=patch(s,a,a+'\n    bool PortLens=false;int32 HoldView=-1;')
    s=patch(s,'if(!SideFeed)return FString(TEXT("舱内货位"));',
        'if(!SideFeed)return FString(PortLens?TEXT("左舷货位"):TEXT("舱内货位"));')
    a='for(int Slot=0;Slot<2;Slot++){'
    s=patch(s,a,'''TSharedPtr<SButton> Lens;
        auto Name298=Dynamic([this](){return FString(PortLens?TEXT("看前排"):TEXT("看左舷"));},17);
        Contents->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(12,10)[
            SAssignNew(Lens,SButton).ButtonStyle(&WFBenchColor::Style(EBenchControl::Action,false,false,false))
            .ContentPadding(FMargin(12,4))
            .Visibility_Lambda([this](){
                if(!Runtime.IsValid()||!Runtime->Game||SideFeed)return EVisibility::Collapsed;
                const auto& Hold=Runtime->Game->Cargo;
                return !Hold.Busy()&&Hold.BayUnitsOnBoard(3)>0?EVisibility::Visible:EVisibility::Collapsed;
            })
            .OnClicked_Lambda([this](){
                if(!BlockSeatCommand()&&!Runtime->Game->Cargo.Busy()){
                    HoldView=PortLens?0:1; ImageReady=false;
                }
                return FReply::Handled();
            })[Name298]
        ];
        '''+a)
    s=patch(s,'const int32 Count=M.BayUnitsOnBoard(Slot);', '''const int32 Which=PortLens?(Slot?0:3):Slot;
            const int32 Count=M.BayUnitsOnBoard(Which);''')
    s=patch(s,'TEXT("货位 %d   %d U"),Slot+1,Count','TEXT("货位 %d   %d U"),Which+1,Count')
    s=patch(s,'return M.BayUnitsOnBoard(Slot)>0','return M.BayUnitsOnBoard(PortLens?(Slot?0:3):Slot)>0')
    a='const bool Cut=!ImageReady || SideFeed!=Side || Receiving!=ReceivingFeed;'
    s=patch(s,a,'''const bool OnlyAft=Model.BayUnitsOnBoard(3)>0&&Model.BayUnitsOnBoard(0)==0&&Model.BayUnitsOnBoard(1)==0;
        if(Model.Busy()||!Model.BayUnitsOnBoard(3))HoldView=-1;
        const bool Port=!Side&&(Model.Busy()?Model.BayMoving(3):(HoldView<0?OnlyAft:HoldView==1));
        const bool Cut=!ImageReady || SideFeed!=Side || Receiving!=ReceivingFeed || Port!=PortLens;
        PortLens=Port;''')
    s=patch(s,'Side?(CartSpot-Arm).Rotation():FRotator(-25,0,0));',
        '''Side?(CartSpot-Arm).Rotation():FRotator(-25,0,0));
        if(Port){
            Feed->FOVAngle=76.f;
            Feed->SetRelativeLocationAndRotation(FVector(-482.,85.,214.),FRotator(-21.,-90.,0.));
        }''')
    write(f,s)
