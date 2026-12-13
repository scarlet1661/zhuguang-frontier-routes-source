"""Change the load-bearing bays beyond the crane track. Two new receiving
cells per port and a local work-light response to house 3 measurements."""
def install(read,write,unit,patch,version):
    f='WayfarerWorld.h'
    s=patch(read(f),'    void ReportFarm(const FString& Phase);','''    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> HouseGreens;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> HouseTips;
    UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> HouseBar;
    TArray<TWeakObjectPtr<class USpotLightComponent>> HouseWorklights;
    void ReportFarm(const FString& Phase);''')
    write(f,s)
    f='WayfarerHangarSigns.cpp'
    s=patch(read(f),'static bool outfit(AWayfarerWorld& Owner,',
            unit('lockside_shop.inl')+'\nstatic bool outfit(AWayfarerWorld& Owner,')
    s=patch(s,'            chase(from,to,deck);','            if(i==2&&s>0.)return;\n            chase(from,to,deck);')
    s=patch(s,'fitted.build();','fitted.build();\n'+unit('dock_clock.inl'))
    s=patch(s,'Assembly.build(Side,FarmBay);','''const bool ServiceBay=Port.Id==TEXT("relay")&&Side==1;
            Assembly.build(Side,FarmBay||ServiceBay);
            if(ServiceBay)
                plate(Owner,Valve,Room,Font,TEXT("中继阵列  检修库"),{4744,680,24},{-1,0,0},916,160,{.588f,.853f,1.f,1.f});''')
    s=patch(s,'    if(FarmGlass){',unit('farm_change.inl')+'\n    if(FarmGlass){')
    write(f,s)
