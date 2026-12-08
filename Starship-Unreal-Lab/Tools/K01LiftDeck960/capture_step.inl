// The review drives the same model and presentation as loading a real order.
        // Hold each resolved state for exposure settling; the personal save is never opened.
        const FString& RequestedFrame=AccessPoses[Step].File;
        static TOptional<FWayfarerCargo> FrozenTrip;
        if(RequestedFrame.StartsWith(TEXT("load-"))){
            if(!Warm&&!Pending){
                auto Empty=Clone(Loaded);
                Set(Empty,"stage","available");Set(Empty,"loaded",0);
                auto E=M(Empty,"economy");Set(E,"ledger",List{});
                for(const auto& Good:WFEconomy::Goods(E)){
                    Set(M(E,"hold")->GetObjectField(Good),"units",0);
                    Set(M(E,"hold")->GetObjectField(Good),"cost",0);
                }
                auto Full=Clone(Empty);Set(M(M(M(Full,"economy"),"hold"),"ore"),"units",8);
                R.Cargo->Model.Finish(Empty);R.Cargo->Apply();R.Cargo->Enqueue(Empty,Full);
                bool Found=false;
                for(int I=0;I<1400&&R.Cargo->Model.Busy();++I){
                    R.Cargo->Advance(.005f,true);
                    const auto& Model=R.Cargo->Model;
                    if(!Model.CarrierVisible || !Model.RoverVisible || FMath::Abs(Model.RoverPosition.X-6.44f)>.003f)continue;
                    const float H=Model.LiftHeight*100.f;
                    if((RequestedFrame==TEXT("load-park.png")&&H< -163.35f)||
                       (RequestedFrame==TEXT("load-closed.png")&&H>=-133.5f&&H< -131.f)||
                       (RequestedFrame==TEXT("load-rise.png")&&H>=-100.7f&&H<=-99.7f)){
                        Found=true;break;
                    }
                }
                if(!Need(Found,TEXT("normal transfer reached requested laden pose")))return Result(false);
                FrozenTrip.Emplace(R.Cargo->Model);
            }
            R.Cargo->Model=FrozenTrip.GetValue();R.Cargo->Apply();
        }

