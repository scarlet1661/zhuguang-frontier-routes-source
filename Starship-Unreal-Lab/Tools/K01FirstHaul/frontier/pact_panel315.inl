        // Only the latest pact within this mandate. Never fold unrelated
        // receipts or a subsequent open-market load into these totals.
        int signed315=0;
        if(b.Expiry>0){
            const auto led315=A(e,"ledger");
            for(int k=led315.Num()-1;k>=0;--k){
                const auto row315=led315[k]->AsObject();
                if(S(row315,"kind")!=TEXT("charter_order"))continue;
                const int last315=Signed315(-1,I(row315,"op"));
                if(last315>=0){signed315=last315;break;}
            }
        }
        if(signed315||b.Pledged){
            const auto note315=Pact315(b,I(journal,"rate")>0);
            Ruling(Mid,8.f);
            Row298(Mid,FString::Printf(TEXT("保量  ·  %d CR / U"),b.Rate),Cutoff315(note315.Due));
            Row298(Mid,FString::Printf(TEXT("待发 %d U"),note315.Pending),
                FString::Printf(TEXT("已收 %d U"),note315.Received),WFBenchColor::Good);
            if(note315.Flying)
                Row298(Mid,FString::Printf(TEXT("在途 %d U"),note315.Flying),
                    FString::Printf(TEXT("预计第 %d 班到账"),note315.ETA),WFBenchColor::Amber);
            if(note315.Released)
                Kicker(Mid,FString::Printf(TEXT("逾期  ·  已解除 %d U 预留"),note315.Released),WFBenchColor::Amber);
            else if(note315.Pending)
                Kicker(Mid,FString::Printf(TEXT("当前第 %d 班  ·  逾期停航"),at),WFBenchColor::Amber);
        }
        if(!b.Pledged&&!b.Stop&&b.Plan.Runs-b.Run>=3){
            const auto pact=WFEconomy::CharterQuote(d,Ch::Contract,b.Plan,0,CharterShip);
            if(!signed315||!Has(pact,"reason")){
                Ruling(Mid,8.f);
                choice(Mid,TEXT("co:pact"),Has(pact,"reason")?FString(TEXT("保量协议")):
                    FString::Printf(TEXT("锁价 3 趟    %d CR / U"),I(pact,"rate")),pact);
                if(!Has(pact,"reason"))Kicker(Mid,Window315(Expires315(I(pact,"at"))),WFBenchColor::Amber);
            }
        }
