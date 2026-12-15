    // Rack, cart, onboard and receiving rack use the very same mesh tree on
    // a straight transfer. A split/merged manifest rebuilds just that tray.
    const bool Standard=Ship&&!Model.UsesCustomRig();
    const bool Wrapped=Standard||Secured;
    for(int J=0;J<Model.Visible.Num();++J){
        const auto& Bay=Model.Visible[J];
        const bool OnDeck=Model.BayVisible[J];
        if(Standard&&!OnDeck&&Model.BayMoving(J)&&Model.TransferOutbound()&&
           Model.CarrierVisible&&Bays[J]&&BayKeys[J]==Key(Model.Carrier,true)){
            Erase(Carrier); Carrier=Bays[J]; CarrierKey=BayKeys[J];
            Bays[J]=nullptr; BayKeys[J].Empty();
        }
        if(!OnDeck&&Standard){
            if(!Bay.Units&&Bays[J]){Erase(Bays[J]);Bays[J]=nullptr;BayKeys[J].Empty();}
            if(Bays[J])Active(Bays[J],false);
            continue;
        }
        const auto K=Key(Bay,Wrapped);
        if(K!=BayKeys[J]){
            Erase(Bays[J]);Bays[J]=nullptr;
            if(Bay.Units>0){
                if(Standard&&Carrier&&!Model.CarrierVisible&&CarrierKey==K){
                    Bays[J]=Carrier;Carrier=nullptr;CarrierKey.Empty();
                }else Bays[J]=Visual(Bay,Wrapped,!Standard&&!Bay.Upper);
            }
            BayKeys[J]=K;
        }
        if(Bays[J])Bays[J]->SetRelativeLocationAndRotation(Unity(Model.Homes[J]),FRotator::ZeroRotator);
        Active(Bays[J],OnDeck);
    }
