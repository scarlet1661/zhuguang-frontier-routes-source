}else{
        const bool Radio389=!WFEconomy::WatchCurrent(e,1);
        const bool Cargo389=!WFEconomy::WatchCurrent(e,2);
        if(Radio389||Cargo389)Kicker(box,TEXT("到岗后用时"));
        auto Offer389=[&](int Job389,const TCHAR* JobName389,const char* Key389,bool Enabled389){
            const int Count389=I(w,Key389);
            const TCHAR* Skill389=Count389>1?TEXT("熟练"):Count389?TEXT("做过 1 次"):TEXT("首次");
            WatchKey298(box,Job389+2,FString::Printf(TEXT("派去%s    %s · %d 秒"),JobName389,Skill389,
                WFEconomy::DutySeconds389(e,Job389,paired)),Enabled389);
        };
        if(Radio389)Offer389(1,TEXT("收报"),"comms",true);
        if(Cargo389)Offer389(2,TEXT("核舱"),"stow",!game.Cargo.Busy());
    }
    FoldKey(box,TEXT("training"),TEXT("船员履历"));
    if(Folio==TEXT("training"))Record389(box,d,paired);else WatchPage389=0;
}
