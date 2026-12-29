    WFBacking401::Gauge Berth401;
    WFBacking401::Motion Motion401;
    int Camera401=0;
    FString Limit401(double Gap)const{
        if(Gap<-.005)return FString::Printf(TEXT("超 %.1f"),FMath::Max(.1,-Gap));
        return FString::Printf(TEXT("%.1f"),FMath::Max(0.,Gap));
    }
    FString Rate401()const{
        if(!Motion401.Ready)return TEXT("测速中");
        if(FMath::Abs(Motion401.Rate)<.05)return TEXT("保持");
        return FString::Printf(TEXT("%s %.1f m/s"),Motion401.Rate>0?TEXT("接近"):TEXT("远离"),FMath::Abs(Motion401.Rate));
    }
    FString Stop401()const{
        if(FMath::Abs(Berth401.ToStop)<.05)return TEXT("到线");
        return FString::Printf(TEXT("%s %.1f m"),Berth401.ToStop>0?TEXT("距停点"):TEXT("过停点"),FMath::Abs(Berth401.ToStop));
    }
    FString CameraText401()const{
        return Camera401<0?TEXT("后视失效"):Camera401==1?TEXT("接入中"):TEXT("后视");
    }
    FString Detail401()const{
        if(!Berth401.Valid)return CameraText401()+TEXT(" · 测距不可用");
        return FString::Printf(TEXT("%s · %s\n%s · %s\n左 %s m · 船尾 %s m · 右 %s m"),
            *CameraText401(),Berth401.Door?TEXT("门框"):TEXT("泊线"),*Stop401(),*Rate401(),
            *Limit401(Berth401.Left),*Limit401(Berth401.Tail),*Limit401(Berth401.Right));
    }
