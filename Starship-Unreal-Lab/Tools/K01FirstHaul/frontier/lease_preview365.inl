                const auto probe365=ZGLease365::quoteExit(x362,b,I(d,"credits"));
                if(probe365.Units){
                    Row298(Mid,FString::Printf(TEXT("本班最多备 %d U"),probe365.Units),
                        FString::Printf(TEXT("货款 %d CR"),probe365.Cost));
                    if(probe365.Wait)Row298(Mid,TEXT("停航留仓 · 到期估计满仓"),
                        FString::Printf(TEXT("再等 %d 班可卖 %d U"),probe365.Wait,probe365.Available),WFBenchColor::Amber);
                    else if(probe365.Available)Row298(Mid,TEXT("停航留仓 · 到期估计"),
                        FString::Printf(TEXT("可卖 %d U"),probe365.Available));
                    else Kicker(Mid,TEXT("停航留仓 · 到期暂无收货余位"));
                }else if(probe365.Block&&b.Float>=Ch::LeaseFee){
                    Row298(Mid,TEXT("租后暂不能备货"),MandateWhy298(probe365.Block),WFBenchColor::Amber);
                }else Row298(Mid,TEXT("当地收货余位"),FString::Printf(TEXT("%d U"),Lease364::opening(x362,b)));