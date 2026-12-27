namespace ZGChill355 {
inline double ConfigurationRate(int grade,bool cold,bool thermo){
    return WFCold::WarmRate(grade)*(cold?.5:thermo?.6:1.);
}
inline int BaseSpace(const WFData::Map& economy){
    const bool installed=WFShipProfile::Current(economy)==TEXT("cold_chain");
    return WFEconomy::Capacity(economy)+(installed?4:0)-
        (WFEconomy::Equipped(economy,ZGBus::Thermo)?ZGBus::Modules[ZGBus::Thermo].Space:0);
}
}