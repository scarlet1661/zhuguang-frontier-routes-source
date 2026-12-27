"""Spend loading time checking the signed route or comparing the next jobs.
No task, clock, physical transfer or departure condition is changed.
"""
def install(change):
    # The map keeps an owning page. Only the ordinary close action should
    # return to that page. A successful navigation command still goes to F1.
    change('Navigation580.inl',
        ('else Switch298(EBench::Helm);}return true;}',
         'else Switch298(Bench==EBench::Work?EBench::Work:EBench::Helm);}return true;}'),
        ('Navigation580.Cancel(*Runtime->Game);Switch298(EBench::Helm);',
         'Navigation580.Cancel(*Runtime->Game);Switch298(Bench==EBench::Work?EBench::Work:EBench::Helm);'))
    # The regular order browser already groups by port. The in-progress
    # unloading list mixes ports, so it needs the destination on each row.
    actions='for(FString Action:{TEXT("load"),TEXT("test"),TEXT("release"),TEXT("deliver")})'
    change('Workbench298.inl',
        ('const FString& status,FLinearColor alert,bool fit,bool selected,bool number){',
         'const FString& status,FLinearColor alert,bool fit,bool selected,bool number,bool showPort305){'),
        ('line->AddSlot().FillWidth(1).VAlign(VAlign_Center)[Light247(name,19,tint,249)];',
         '''if(showPort305&&!place.IsEmpty()){
    auto route305=SNew(SVerticalBox);
    route305->AddSlot().AutoHeight()[Light247(name,19,tint,249)];
    route305->AddSlot().AutoHeight()[Light247(place,16,WFBenchColor::Secondary,249)];
    line->AddSlot().FillWidth(1).VAlign(VAlign_Center)[route305];
}else line->AddSlot().FillWidth(1).VAlign(VAlign_Center)[Light247(name,19,tint,249)];'''),
        ('return Contract245(Item,CargoName,Place,UnitT,Income,Readout,Signal,Fit,Selected,Amount);',
         'return Contract245(Item,CargoName,Place,UnitT,Income,Readout,Signal,Fit,Selected,Amount,PreviewOnly);'),
        ('if(C.Busy())return TEXT("回位后可启航");',
         '''if(C.Busy()){
            if(C.FinalReturn())return TEXT("待搬运车归位");
            if(C.TransferOutbound()&&C.FeedingRack()>0)return TEXT("等待货物上架");
            return C.TransferOutbound()?TEXT("卸货未完成"):TEXT("装货未完成");
        }'''),
        (actions,'''if(Promised&&Cargo.Busy()&&!Cargo.TransferOutbound()&&G.Seated&&G.StationService.IsEmpty()&&
               !WFLane::AwaitingCrew()&&!WFLane::StationBrake()&&!G.Session.ReadOnly){
                BenchAction(TEXT("work:course"),TEXT("查看航线"),[this](){
                    if(Bench==EBench::Work&&BenchAvailable()&&Runtime->Game->Seated&&
                       !Runtime->Game->Flight.State.Dock.IsEmpty()&&!WFLane::StationBrake()&&!WFLane::AwaitingCrew())
                        OpenNavigation580();
                });
            }
            '''+actions))
