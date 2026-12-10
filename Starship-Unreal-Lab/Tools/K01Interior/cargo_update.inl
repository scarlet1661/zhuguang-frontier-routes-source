    for(auto& Bind:CargoMountBindings){
        auto* Comp=Bind.Component.Get();
        if(!Comp || Bind.Slot<0 || Bind.Slot>=5)continue;
        const bool BayOnBoard=Installed[Bind.Slot] && Game.Cargo.BayVisible[Bind.Slot] && !Moving[Bind.Slot] && Units[Bind.Slot]>0;
        bool bShow=false;
        if(BayOnBoard){
            if(Bind.Rule==ECargoMountRule::PalletPresent){
                bShow=true;
            }else{
                int32 ForeSmall=0,ForeLarge=0,AftSmall=0,AftLarge=0;
                for(const auto& Case:Game.Cargo.Visible[Bind.Slot].Cases){
                    const bool bFore=Case.Position.Z>0.f;
                    if(Case.Units==4){if(bFore)++ForeLarge;else ++AftLarge;}
                    else if(Case.Units==1){if(bFore)++ForeSmall;else ++AftSmall;}
                }
                switch(Bind.Rule){
                case ECargoMountRule::ForeRowLow:  bShow=(ForeLarge==0 && ForeSmall==2); break;
                case ECargoMountRule::ForeRowHigh: bShow=(ForeLarge>=1 || ForeSmall>=4); break;
                case ECargoMountRule::AftRowLow:   bShow=(AftLarge==0  && AftSmall==2);  break;
                case ECargoMountRule::AftRowHigh:  bShow=(AftLarge>=1  || AftSmall>=4);  break;
                default: break;
                }
            }
        }
        if(bShow!=Bind.LastVisible){Comp->SetVisibility(bShow,false);Bind.LastVisible=bShow;}
    }
