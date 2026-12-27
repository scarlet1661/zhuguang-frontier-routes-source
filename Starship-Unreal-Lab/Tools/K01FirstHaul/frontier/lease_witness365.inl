        if(Arg==TEXT("quote365")){
            auto current365=book364();
            const auto view365=WFEconomy::MandateView362(M(trial364.Data(),"economy"));
            auto offer365=ZGLease365::quoteExit(view365,current365,I(trial364.Data(),"credits"));
            Set(result364,"preview",FWayfarerSaveStore::Encode(trial364.Data()));
            Set(result364,"forecast",Make({{"stock",offer365.Units},{"cost",offer365.Cost},{"free",offer365.Available},{"wait",offer365.Wait}}));
            return offer365.Units==8&&offer365.Cost==262&&entry364==Json(trial364.Data())&&current365.Stored==0&&current365.End==0&&current365.Float==2700;
        }