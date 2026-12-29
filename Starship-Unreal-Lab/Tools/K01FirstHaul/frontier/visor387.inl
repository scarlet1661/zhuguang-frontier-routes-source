// Follow the physical instrument's projection once per visible frame.
        // Structural workbench refresh stays at 10 Hz. Each visor has its
        // own cache, and no route, fuel or angle values are integrated here.
        struct FFrame387 {
            uint64 Frame=~uint64(0);
            double Speed=0.,Right=0.;
            bool Valid=false,Berth=false;
        };
        const auto Dial387=MakeShared<FFrame387>();
        const auto Read387=[this,Dial387]()->const FFrame387&{
            if(Dial387->Frame!=GFrameCounter&&Runtime.IsValid()&&Runtime->Game){
                const auto Now387=WFUI225::Read(*Runtime->Game);
                Dial387->Speed=Now387.Speed;
                Dial387->Valid=Now387.DynamicVisible&&Now387.Guide.Valid&&Now387.Guide.Distance>=.5
                    &&FMath::IsFinite(Now387.Guide.RightDegrees)&&FMath::IsFinite(Now387.Guide.UpDegrees);
                Dial387->Right=Dial387->Valid?Now387.Guide.RightDegrees:0.;
                Dial387->Berth=Now387.HasBerthPlot;
                Dial387->Frame=GFrameCounter;
            }
            return *Dial387;
        };
        auto Rate385=Dynamic([Read387]()->FString{
            const double V=Read387().Speed;
