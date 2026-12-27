const auto recover367=[notes367=WFEconomy::Logbook(e)](ZGRegion::State& area367,ZGRegion::Activity& shift367)mutable{
                if(notes367.Support>0)ZGStrata::recover(notes367,area367,shift367);
            };
            const auto route367=ZGCapacity367::predict(x362,b,station366,!own366,recover367);
            const auto future366=route367.First;