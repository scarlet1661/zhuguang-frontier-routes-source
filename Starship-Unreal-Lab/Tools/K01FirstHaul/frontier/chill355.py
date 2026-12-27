"""Compare the held or blended medicine lot through the same physical and price curves."""
def install(change,read,unit):
    base='#include "WayfarerColdChain.h"'
    common=unit('cold_rate355.h')
    change('ShipProfile.cpp',(base,base+'\n'+common),
        ('WFCold::WarmRate(Insulation)*(Current(E)==TEXT("cold_chain")?.5:WFEconomy::Equipped(E,ZGBus::Thermo)?.6:1.)',
         'ZGChill355::ConfigurationRate(Insulation,Current(E)==TEXT("cold_chain"),WFEconomy::Equipped(E,ZGBus::Thermo))'))
    change('ViewTrade.cpp',(base,base+'\n#include "WayfarerShipProfile.h"'),
        ('double Rate=WFCold::WarmRate(WFEconomy::Level(M(D,"economy"),TEXT("insulation")));',
         'double Rate=WFShipProfile::WarmRate(M(D,"economy"),WFEconomy::Level(M(D,"economy"),TEXT("insulation")));'))
    change('ClientHUD.cpp',(base,base+'\n'+common+'\n'+unit('cold355.h')))
    point='void Trade298(TSharedRef<SVerticalBox> ListBox,TSharedRef<SVerticalBox> Details){'
    row='const bool article=quote&&Trade.Total.IsSet()&&Trade.Quantity>0;'
    change('Workbench298.inl',(point,unit('chill355.inl')+'\n'+point),
        ('void Pick298(const FString& Good){','void Pick298(const FString& Good){\nClose355();'),
        ('void Switch298(EBench Next){','void Switch298(EBench Next){\nClose355();'),
        ('void LeaveOffer334(){','void LeaveOffer334(){\nClose355();'),
        ('Heading250(Details,WFEconomy::GoodName(Good),Trade.Phase==Phase::Quote?', 'Heading250(Details,WFEconomy::GoodName(Good),Inspect355?FString(TEXT("冷链估价")):Trade.Phase==Phase::Quote?'),
        (row,row+'''
const bool buy355=article&&Trade.Buying&&Quote&&B(Quote,"ok")&&Has(Quote,"forecastQuality");
const bool view355=Good==TEXT("medicine")&&!Moving&&!G.Session.Dock().IsEmpty()&&
    (buy355||Held>0)&&Trade.Phase!=Phase::Retry&&Trade.Phase!=Phase::Unavailable;
if(!view355)Close355();
else if(Inspect355){
    ColdPage355(Details,D,Held+(buy355?Trade.Quantity:0),buy355?N(Quote,"forecastQuality"):N(M(Hold,"medicine"),"quality"));
    return;
}
auto open355=[&](){
    Details->AddSlot().AutoHeight().Padding(0,5)[BenchButton(TEXT("cold:price"),TEXT("冷链估价"),[this](){
        Inspect355=true;Delay355=0;Rebuild();
    })];
};
if(view355&&!buy355)open355();
'''),
        ('if(Good==TEXT("medicine"))Line(Details,TEXT("冷藏运输 · 2–8 °C"),16);','if(view355&&buy355)open355();'),
        ('24+4*WFEconomy::Level(E,TEXT("hold"))-(Cold?4:0)',
         'ZGChill355::BaseSpace(E)+(Cold?-4:WFEconomy::Equipped(E,ZGBus::Thermo)?ZGBus::Modules[ZGBus::Thermo].Space:0)'),
        ('WFCold::WarmRate(WFEconomy::Level(E,TEXT("insulation")))*(Cold?.5:1.)','ZGChill355::ConfigurationRate(WFEconomy::Level(E,TEXT("insulation")),Cold,WFEconomy::Equipped(E,ZGBus::Thermo))'))
