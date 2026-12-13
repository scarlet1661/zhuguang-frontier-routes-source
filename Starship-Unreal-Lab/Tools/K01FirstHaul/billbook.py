"""Unify live counts, quoted amounts, and the route proposed before accepting."""
def install(read,write,unit,patch,version):
    f='WayfarerWorkbenchColors.h'
    s=patch(read(f),'131c1ff5','142026ff')
    write(f,patch(s,'0c1315f5','0b1215ff'))
    f='WayfarerCabinPresentation.cpp'
    s=patch(read(f),'int32 Occupied=-1, Total=-1;','int32 Occupied=-1, Total=-1, RoomLeft=-1; bool Quoted=false;')
    s=patch(s,'FSnapshot& V,int32 Count,int32 Capacity){','FSnapshot& V,int32 Count,int32 Capacity,int32 FreeSpace,bool Proposed){')
    s=patch(s,' && Occupied==Count && Total==Capacity)return false;',''' && Occupied==Count && Total==Capacity &&
            Quoted==Proposed && RoomLeft==FreeSpace)return false;
        Quoted=Proposed;RoomLeft=FreeSpace;''')
    s=patch(s,'Label(970,75,TEXT("目的地"),31,Sea,280,true);','Label(970,75,Quoted?TEXT("预选 · 未接单"):TEXT("目的地"),31,Quoted?Amber:Sea,320,true);')
    s=patch(s,'TEXT("剩余舱容"),35','TEXT("可用舱容"),35')
    s=patch(s,'TEXT("%d U"),FMath::Max(0,Total-Occupied)),40,Paper','TEXT("%d U"),RoomLeft),40,Paper')
    s=patch(s,'MessPanel->Update(Projection,Used,Cap)','MessPanel->Update(Projection,Used,Cap,Free,Projection.Docked && Game.Session.Stage()==TEXT("available") && Game.Session.Dock()!=TEXT("industrial_exchange"))')
    s=patch(s,'Units[J]=Game.Cargo.BayVisible[J]?Game.Cargo.Visible[J].Units:0;','Units[J]=Game.Cargo.BayUnitsOnBoard(J);')
    write(f,s)
    f='WayfarerHoldPlan298.h'
    s=read(f)
    key='Text(L+12,T+62,!Installed?'
    lo=s.index(key)
    hi=s.index('if(Installed&&Units)',lo)
    s=s[:lo]+'''const bool Held=Moving&&!Outbound && !Cargo.CarrierVisible && Units==0;
            const bool AboardFork=Moving&&!Outbound && Cargo.CarrierVisible && Cargo.HasCarrier();
            const bool Wide=W[J]>200.f;
            const auto SlotValue=!Installed?FString(TEXT("未安装")):
                Held?FString::Printf(TEXT("预留 %d U"),Cargo.Carrier.Units):
                AboardFork?FString(TEXT("转运中")):
                FString::Printf(TEXT("%d / %d U"),Units,FWayfarerCargo::BayCapacity[J]);
            Text(L+12,T+62,SlotValue,!Installed?18:Wide?26:18,Held||Fetching?Amber:Ink);
            '''+s[hi:]
    write(f,s)
    f='WayfarerWorkbench298.inl'
    s=read(f)
    lo=s.index('TSharedRef<SWidget> OfferColumns(')
    hi=s.index('void AccountTotal(',lo)
    s=s[:lo]+unit('berth_sheet.inl')+'\n'+s[hi:]
    s=patch(s,'Stat(TEXT("目的地"),[this](){return UI.Destination;});',
            'Stat(HasPortBoard()?TEXT("预选航向 · 未接单"):TEXT("目的地"),[this](){return UI.Destination;});')
    s=patch(s,'Set(Offer,"pickupRank",(B(Offer,"acceptable")?0:2)+(Contract.FixedOrigin.IsEmpty()?1:0));',
            '''const bool Preferred=Contract.Id==S(D,"order_key")&&B(Offer,"acceptable");
        Set(Offer,"pickupRank",Preferred?-1:(B(Offer,"acceptable")?0:2)+(Contract.FixedOrigin.IsEmpty()?1:0));''')
    s=patch(s,'TEXT("净收入上限"):TEXT("本批净收入上限")','TEXT("无扣款净额"):TEXT("本批无扣款净额")')
    s=patch(s,'Line(Detail,TEXT("已接单"),22);','''Detail->AddSlot().AutoHeight().Padding(0,10,0,0)[WatchLabel(
        G.Session.Allowed(TEXT("load"))?TEXT("已接单  ·  待装货"):TEXT("已接单"),21,WFBenchColor::Good)];''')
    lo=s.index('static FString TransferLine(')
    hi=s.index('FString DepartureCause()',lo)
    s=s[:lo]+s[hi:]
    lo=s.index('if(Cargo.Busy()||Cargo.ReceivedThisBatch()>0)')
    hi=s.index('const auto OrderState=',lo)
    s=s[:lo]+'''if(Cargo.Busy()||Cargo.ReceivedThisBatch()>0)ParcelGauge(Right);
        '''+s[hi:]
    s=patch(s,'if(C.FinalReturn())return TEXT("搬运车归位后可启航。");',
            '''if(C.FinalReturn())return C.TransferOutbound()?TEXT("已卸完，等空车归位。"):TEXT("装货完毕，等空车归位。");''')
    write(f,s)
