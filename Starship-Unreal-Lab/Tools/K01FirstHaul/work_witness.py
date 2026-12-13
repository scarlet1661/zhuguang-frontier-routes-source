"""Follow the same physical pallet from the fork slots to the deck."""
def install(read,write,patch,unit):
    f='WayfarerClientHUD.cpp'
    s=read(f)
    # Give each aisle one high corner on the opposite side. The same fixed
    # mounting covers both ends of the turn: drive, turn and fork insertion.
    a=s.index('    // The dock camera is fixed over')
    b=s.index('    Feed->SetRelativeLocationAndRotation(Side?Arm',a)
    s=s[:a]+unit('aisle_camera.inl')+'\n'+s[b:]
    s=patch(s,'if(ReceivingFeed)return FString(TEXT("仓库交接区"));','''if(ReceivingFeed){
            const auto& Cart=Runtime->Game->Cargo;
            return FString(Cart.FinalReturn()?TEXT("库内归位区"):TEXT("仓库交接区"));
        }''')
    # Bay captions stay over physical bays. A moving load belongs to
    # neither bay, so place its one caption on the optical centreline.
    s=patch(s,'''            if(M.BayMoving(Slot) && M.CarrierVisible)
                return FString::Printf(TEXT("车上  %d U"),M.Carrier.Units);
''','')
    s=patch(s,'''return M.BayUnitsOnBoard(Slot)>0 || (M.BayMoving(Slot)&&M.CarrierVisible)''',
              'return M.BayUnitsOnBoard(Slot)>0')
    s=patch(s,'    LivePane=ImageWidget;', '''    auto Truck=Dynamic([this](){
        const auto& M=Runtime->Game->Cargo;
        return FString::Printf(TEXT("车上  %d U"),M.Carrier.Units);},18);
    Truck->SetAutoWrapText(false);
    Contents->AddSlot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0,7)[
        SNew(SBorder).BorderImage(Theme->Brush(TEXT("toast"))).Padding(FMargin(9,3))
        .Visibility_Lambda([this](){
            if(SideFeed||!Runtime.IsValid()||!Runtime->Game)return EVisibility::Collapsed;
            const auto& M=Runtime->Game->Cargo;
            return M.HasCarrier()&&M.CarrierVisible ? EVisibility::HitTestInvisible : EVisibility::Collapsed;
        })[Truck]
    ];
    LivePane=ImageWidget;''')
    write(f,s)

    f='WayfarerHangarSigns.cpp'
    s=patch(read(f),'    // Existing wpart_01711:',unit('numbered_jamb.inl')+'\n    // Existing wpart_01711:')
    write(f,s)

    f='WayfarerInstrument225.h'
    s=patch(read(f),'if(Remaining>.5)Mode=FString::Printf(TEXT("调头  %d°"),FMath::CeilToInt(Remaining));',
        '''if(Remaining>.5){
            Mode=FString::Printf(TEXT("调头  %d°"),FMath::CeilToInt(Remaining));
            // Direction and remaining angle come from the same signed turn to
            // the bay. Never show a deceleration cue on a stopped translation.
            if(Staged&&Remaining<179.95){
                const double Tip=FRotator::NormalizeAxis(S.Heading)<0.?1.:-1.;
                Line(447-8*Tip,16,447+5*Tip,27,Sub,4);
                Line(447+5*Tip,27,447-8*Tip,38,Sub,4);
            }
        }''')
    write(f,s)

    f='WayfarerWorkbench298.inl'
    s=patch(read(f),'if(C.FinalReturn())return TEXT("搬运车归位中");',
        '''if(C.FinalReturn()){
        if(!C.UsesCustomRig()&&C.Retract>.01f)return TEXT("货叉收回中");
        return C.UsesCustomRig()?TEXT("搬运车归位中"):TEXT("空车返回库内");
    }''')
    s=patch(s,'if(C.RoverPosition.X>6.5f)return TEXT("从仓库接货");',
        '''if(C.RoverPosition.X>20.f)return TEXT("驶出仓库");
    if(C.RoverPosition.X>8.f)return TEXT("运往货梯");
    if(C.RoverPosition.X>6.46f)return TEXT("对正货梯");''')
    s=patch(s,'if(C.TransferOutbound())return OnTruck(C)>0 ?',
        '''if(C.TransferOutbound()&&OnRackForks(C))return TEXT("正在落架，搬运车归位后可启航。");
        if(C.TransferOutbound())return OnTruck(C)>0 ?''')
    write(f,s)

    f='WayfarerHoldPlan298.h'
    s=patch(read(f),'    const float Y0=AtRest?Stop[3]:Pos<=Lift?',
        '''    const float Park=Cargo.TransferOutbound()?28.f:27.5f;
    const float Tail=Cargo.FinalReturn()?FMath::Clamp((Cargo.RoverPosition.X-25.5f)/(Park-25.5f),0.f,1.f):0.f;
    const float Y0=AtRest?Stop[3]:Tail>0?FMath::Lerp(Stop[2],Stop[3],Tail):Pos<=Lift?''')
    s=patch(s,'AtRest?TEXT("已归位"):TEXT("归位点")','AtRest?TEXT("已归位"):TEXT("库内停车")')
    s=patch(s,'Line(Column-10,Top,Column+10,Top,Amber,14);',
        '''// Out at the rack, the load is suspended to one side of the wheels.
            const float Reach=Pos>21.f?FMath::Clamp(-Cargo.CarrierPosition.Z*12.5f,-24.f,24.f):0.f;
            if(FMath::Abs(Reach)>1.f)Line(Column,Y0-4,Column+Reach,Y0-4,Ink,3);
            Line(Column+Reach-10,Top,Column+Reach+10,Top,Amber,14);''')
    write(f,s)
