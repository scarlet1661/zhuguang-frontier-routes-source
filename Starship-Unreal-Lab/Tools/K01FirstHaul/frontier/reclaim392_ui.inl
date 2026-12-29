if(b.Support||b.Made||b.Grant){
    if(!WFEconomy::Statement363(d,StatementBook363)||
       !StatementBook363.Recovery392.matches(b,StatementBook363.Papers392.Num())){
        Kicker(right,TEXT("石脊回收账待核"),WFBenchColor::Amber);
        return;
    }
    const auto& cycles392=StatementBook363.Recovery392;
    const auto& papers392=StatementBook363.Papers392;
    Topic(right,TEXT("石脊回收线"),24);
    if(cycles392.Paid){
        Row298(right,TEXT("报告"),ZGReclaim392::paper(papers392[cycles392.Paid-1]));
        const auto left392=b.Support?FString::Printf(TEXT("余 %d 次"),b.Support):FString(TEXT("已完成"));
        Row298(right,FString::Printf(TEXT("矿仓增收  %d / 4 U"),cycles392.Added),left392,WFBenchColor::Good,true);
        MeterSteps(right,4,cycles392.Added);
        if(cycles392.Added){
            FString paid392;
            for(int pos392=0;pos392<cycles392.Added;++pos392){
                if(pos392)paid392+=TEXT("、");
                paid392+=FString::FromInt(cycles392.On[pos392]);
            }
            Kicker(right,FString::Printf(TEXT("第 %s 班各入仓 1 U"),*paid392));
        }else if(!cycles392.Skipped)Kicker(right,TEXT("等首班开工"));
        if(cycles392.Skipped){
            Kicker(right,FString::Printf(TEXT("第 %d 班顺延 · %s"),cycles392.Skipped,*ZGReclaim392::delay(cycles392.Why)),
                cycles392.Skipped==cycles392.Through?WFBenchColor::Amber:WFBenchColor::Secondary);
        }
        if(cycles392.Paid>1)Row298(right,TEXT("累计增收"),FString::Printf(TEXT("%d U"),b.Made));
    }
    if(!b.Support&&b.Grant){
        Row298(right,TEXT("待投报告"),ZGReclaim392::paper(papers392[cycles392.Paid]));
        Row298(right,TEXT("增收"),TEXT("1 U × 4 次"));
        Kicker(right,TEXT("停工或无仓位顺延"));
        if(!foundry)Row298(right,TEXT("投资"),CR298(FS::Cost));
        if(foundry){
            op(FS::BackWorks,FString(TEXT("投资    −"))+CR298(FS::Cost),I(d,"credits")>=FS::Cost);
            if(I(d,"credits")<FS::Cost)Kicker(right,FString::Printf(TEXT("还缺 %d CR"),FS::Cost-I(d,"credits")),WFBenchColor::Amber);
        }else route(TEXT("mine_surface"),TEXT("石脊矿港"));
    }
}