if(!own366&&route367.Valid){
                const auto regular367=ZGCapacity367::predict(x362,b,station366,false,recover367);
                if(regular367.Valid){
                    const int gain367=route367.Total-regular367.Total;
                    Row298(Mid,TEXT("后 16 班 · 原线 → 扩建"),FString::Printf(TEXT("%d → %d U"),regular367.Total,route367.Total));
                    Row298(Mid,FString::Printf(TEXT("加班产出 %d U"),route367.Overtime),
                        FString::Printf(TEXT("总量变化 %+d U"),gain367),gain367>0?WFBenchColor::Good:WFBenchColor::Amber);
                }
            }