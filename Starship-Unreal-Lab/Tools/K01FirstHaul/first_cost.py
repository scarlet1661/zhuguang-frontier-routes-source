"""Short CPU and renderer timings for the first transfer. Never shipped."""
def tick(read,write,hud,patch):
    f='WayfarerGameRuntime.cpp'
    c=patch(read(f),'const bool Ok=Save->Persist(Payload);','''double BeganWriting=FPlatformTime::Seconds();
        const bool Ok=Save->Persist(Payload);
        FirstHaulObserver::WriteMs=(FPlatformTime::Seconds()-BeganWriting)*1000.;''')
    c=patch(c,'Cargo->Apply();if(!VesselBinding||!VesselBinding->IsC03())',
              '''double BeforeMount=FPlatformTime::Seconds();Cargo->Apply();
    FirstHaulObserver::PartsMs=(FPlatformTime::Seconds()-BeforeMount)*1000.;
    if(!VesselBinding||!VesselBinding->IsC03())''')
    write(f,'namespace FirstHaulObserver {double WriteMs=0.,PartsMs=0.;}\n'+c)
    hud=patch(hud,'double HaulNext=0;','double HaulNext=0,EndFeed=0,FollowUntil=0;')
    hud=patch(hud,'if(!In && Now<HaulNext)return;',
                    'if(In)FollowUntil=Now+.64; if(!In && Now<HaulNext && Now>=FollowUntil)return;')
    hud=patch(hud,'ObserveHaul(Delta);RefreshBayImage(Time);','''ObserveHaul(Delta);
        {double T0=FPlatformTime::Seconds(); RefreshBayImage(Time);EndFeed=1000.*(FPlatformTime::Seconds()-T0);}''')
    hud=patch(hud,'    Map Packet=Make({','''    Map Packet=Make({
        {"commandMs",1000.*(FPlatformTime::Seconds()-Now)},{"cargoMs",O::PartsMs},
        {"diskMs",O::WriteMs},{"eyeMs",EndFeed},''')
    return 'namespace FirstHaulObserver { extern double WriteMs,PartsMs; }\n'+hud
