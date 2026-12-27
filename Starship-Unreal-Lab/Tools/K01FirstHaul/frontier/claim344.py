"""Carry the same handover ledger to personal F1/F3 controls."""
def install(change, read, unit):
    old='''        return WatchReturn298(Board,Seat,helm?TEXT("helm:take"):TEXT("watch:take"),
            outbound?TEXT("接手卸货"):TEXT("接手装货"),!WFLane::QuayBusy()&&!G.Session.ReadOnly);'''
    extended='''        const FString takeKey=helm?TEXT("helm:take"):TEXT("watch:take");
        const auto stamp=ReturnStamp298(Board,Seat,takeKey);
        if(!WatchReturn.IsEmpty()&&WatchReturn!=stamp)WatchReturn.Reset();
        auto actions=WatchReturn298(Board,Seat,takeKey,
            outbound?TEXT("接手卸货"):TEXT("接手装货"),!WFLane::QuayBusy()&&!G.Session.ReadOnly);
        if(WatchReturn!=stamp)return actions;
        const auto bill=M(Seat,"handover");
        auto receipt=SNew(SVerticalBox);
        // Cancel stays under the original button on repeated input.
        receipt->AddSlot().AutoHeight().HAlign(HAlign_Left)[actions];
        if(Has(bill,"job")){
            Manifest343(receipt,bill);
            receipt->AddSlot().AutoHeight().Padding(0,3,0,2)
                [WatchLabel(TEXT("运单保留   ·   货管费照付 ")+CR298(I(bill,"retained")),19,WFBenchColor::Text)];
        }else Kicker(receipt,TEXT("接手后仍需完成运单"));
        if(helm)return SNew(SBox).WidthOverride(460.f)[receipt];
        return receipt;'''
    change("Workbench298.inl",(old,extended))
