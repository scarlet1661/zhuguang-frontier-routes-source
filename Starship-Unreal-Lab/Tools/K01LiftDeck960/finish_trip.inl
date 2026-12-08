if(AccessPoses[Step].File==TEXT("load-rise.png") && FrozenTrip.IsSet()){
            R.Cargo->Model=FrozenTrip.GetValue();
            auto RunTrip=[&](){
                bool SawLoad=false;
                for(int I=0;I<9000&&R.Cargo->Model.Busy();++I){
                    R.Cargo->Advance(.02f,true);
                    SawLoad|=R.Cargo->Model.RoverVisible && R.Cargo->Model.CarrierVisible;
                }
                return SawLoad && !R.Cargo->Model.Busy();
            };
            if(!Need(RunTrip(),TEXT("normal loaded trip finished and rover returned")))return Result(false);
            auto Empty=Clone(Loaded);Set(Empty,"stage","available");Set(Empty,"loaded",0);
            auto E=M(Empty,"economy");Set(E,"ledger",List{});
            for(const auto& Good:WFEconomy::Goods(E)){
                Set(M(E,"hold")->GetObjectField(Good),"units",0);Set(M(E,"hold")->GetObjectField(Good),"cost",0);
            }
            auto Full=Clone(Empty);Set(M(M(M(Full,"economy"),"hold"),"ore"),"units",8);
            R.Cargo->Enqueue(Full,Empty);
            if(!Need(RunTrip()&&R.Cargo->Model.Received.Num()>0,TEXT("normal unloading returned freight to dock")))return Result(false);
            FrozenTrip.Reset();
        }

