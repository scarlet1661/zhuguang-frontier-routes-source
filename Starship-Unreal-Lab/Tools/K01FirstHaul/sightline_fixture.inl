// Visual stress case in a dedicated observer build. Use the real
        // K01 packing and collision adapter on a copy, without modifying
        // the session, the order, the trade ledger, the profile or its seed.
        else if(Op==TEXT("sightload")&&!G.Paused&&G.Started&&G.Seated&&!G.External&&
                !G.Cargo.Busy()&&!G.Cargo.UsesCustomRig()&&
                S(G.Session.Data(),"stage")==TEXT("available")&&I(G.Session.Data(),"credits")==0&&
                (Arg==TEXT("empty")||Arg==TEXT("24"))){
            auto Trial=Clone(G.Session.Data());
            auto Hold=M(M(Trial,"economy"),"hold");
            const int32 Desired=Arg==TEXT("24")?24:0;
            if(Hold&&Hold->HasField(TEXT("parts"))){
                Hold->GetObjectField(TEXT("parts"))->SetNumberField(TEXT("units"),Desired);
                int32 Count=0;
                for(const auto& Rack:FWayfarerCargo::Plan(Trial))Count+=Rack.Units;
                if(Count==Desired&&G.Cargo.Sync(Trial))FirstHaulAck=Op;
            }
        }
