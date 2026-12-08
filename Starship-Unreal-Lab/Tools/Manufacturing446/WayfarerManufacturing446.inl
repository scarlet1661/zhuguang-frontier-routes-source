    FWayfarerManufacturingPanel ModulePanel446;
    FString FactoryProduct446;
    TSharedPtr<SWayfarerModelPreview> FactoryPreview446;
    void Factory348(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Detail){
        auto& G=*Runtime->Game;
        const auto View=ModulePanel446.Read(G);
        if(FactoryProduct446.IsEmpty())FactoryProduct446=B(View,"active")?TEXT("module"):TEXT("parts");
        Line(Mid,TEXT("委托加工"),30);
        for(FString Id:{TEXT("parts"),TEXT("module")}){
            Mid->AddSlot().AutoHeight().Padding(0,3)[BenchButton(TEXT("factory:product:")+Id,
                Id==TEXT("parts")?TEXT("工程配件"):TEXT("冷链组件"),[this,Id](){FactoryProduct446=Id;ModulePanel446.Cancel();Rebuild();},true,FactoryProduct446==Id)];
        }
        if(FactoryProduct446!=TEXT("module")){if(FactoryPreview446)FactoryPreview446->Suspend();PartsFactory348(Mid,Detail);return;}
        if(!FactoryPreview446)FactoryPreview446=SNew(SWayfarerModelPreview)
            .AssetPath(TEXT("/Game/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent.SM_ColdChainComponent")).Font(Style(18));
        FactoryPreview446->Resume();
        Line(Detail,TEXT("冷链组件"),30);
        // Keep the nominal 4:3 preview in the detail column. Narrow layouts fit it;
        // actions remain in the independent bottom area outside the detail scroll.
        Detail->AddSlot().AutoHeight().Padding(0,10)[SNew(SBox).HeightOverride(384)
            [SNew(SScaleBox).Stretch(EStretch::ScaleToFit)[SNew(SBox).WidthOverride(512).HeightOverride(384)[FactoryPreview446.ToSharedRef()]]]];
        if(B(View,"owned")){
            Line(Detail,TEXT("已拥有"),22);
            BenchAction(TEXT("module:profile"),TEXT("查看船舶专长"),[this](){DockPage(TEXT("upgrades"));Refit=TEXT("profile_cold_chain");Rebuild();},true,true);return;
        }
        const FString Phase=S(View,"phase"),Reason=S(View,"reason"),Feedback=S(View,"feedback");
        if(B(View,"active")){
            Line(Detail,Phase==TEXT("ready")?TEXT("已完工"):FString::Printf(TEXT("还需完成 %d 段航程"),I(View,"remaining")),22);
        }else{
            Row298(Mid,TEXT("自营工程配件"),FString::Printf(TEXT("%d U"),I(View,"parts")));
            Row298(Detail,TEXT("自备配件"),FString::Printf(TEXT("%d U"),I(View,"inputUnits")));
            Row298(Detail,TEXT("制造费"),CR298(I(View,"fee")),WFBenchColor::Text,true);
            if(Has(View,"arrivals"))Line(Detail,FString::Printf(TEXT("完成 %d 段航程后，回启明港空舱安装。"),I(View,"arrivals")),18);
            if(B(View,"quoted"))Row298(Detail,TEXT("付款后余额"),CR298(I(View,"afterCredits")),WFBenchColor::Text,true);
        }
        // One local failure/guard beside the action, no repeated rules or toast.
        const FString Cause=Feedback.IsEmpty()?Reason:Feedback;
        if(!Cause.IsEmpty()&&!(Phase==TEXT("working")&&Cause==TEXT("组件制造中。")))Line(BenchActions.ToSharedRef(),Cause,18);
        const FString Action=S(View,"action");const int Job=I(View,"job");
        BenchAction(Action,S(View,"caption"),[this,Action,Job](){
            auto& Game=*Runtime->Game;
            if(Action==TEXT("module:quote"))ModulePanel446.Preview(Game);
            else if(Action==TEXT("module:confirm"))ModulePanel446.Confirm(Game);
            else if(Action==TEXT("module:install"))ModulePanel446.Install(Game,Job);
            Rebuild();
        },B(View,"canAct"),true);
        if(B(View,"quoted"))BenchAction(TEXT("module:cancel"),TEXT("取消报价"),[this](){ModulePanel446.Cancel();Rebuild();});
    }
