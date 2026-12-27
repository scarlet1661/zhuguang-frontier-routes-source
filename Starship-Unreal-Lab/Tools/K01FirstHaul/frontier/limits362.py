"""Expose the very same market snapshot to the owner screen, never a second balance."""
def install(change,read,unit):
    bridge='ZGRegion::State MandateView362(const WFData::Map& market362)'
    offer='ZGCharter::Estimate FreightOffer(const Map& E,const ZGCharter::Terms& p,bool own){'
    change("Economy.cpp",(offer,bridge+'{return District::snapshot(market362);}\n'+offer))
    inc='#include "WayfarerEconomy.h"'
    change("ClientHUD.cpp",(inc,inc+'\nnamespace WFEconomy { '+bridge+'; }\n'+unit('limits362.h')))
    page='void Company298(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Right){'
    anchor='auto actual=WFEconomy::FreightOffer(e,b.Plan,b.Own!=0);'
    old='const FString status=b.Mode||b.Stop||done?BoatState298(b,at):FString(MandateWhy298(actual.ReasonCode));'
    new='''const FString status=b.Mode||b.Stop||done?BoatState298(b,at):
            live362.Count>1?FString::Printf(TEXT("%d 项未满足"),live362.Count):FString(MandateWhy298(live362.First));'''
    pay='if(!done&&!tally&&b.Net)Row298(Right,TEXT("净利"),gain(b.Net),dye(b.Net));'
    brief='''if(!tally&&!b.Mode){
            if(draft362){
                if(error362==Ch::Clear){
                    Kicker(Right,b.Stop?TEXT("改签试算 · 将复航"):TEXT("改签试算 · 重新计趟"));
                    if(view362.Count)Gaps362(Right,x362,copy362,view362,wallet362,false);
                    else Row298(Right,TEXT("现价"),MandateWhy298(view362.First));
                }else Kicker(Right,FString(TEXT("改签 · "))+MandateWhy298(error362),WFBenchColor::Amber);
            }else if(!done)Gaps362(Right,x362,b,live362,wallet362,true);
        }
        '''
    forecast='''const int wallet362=I(d,"credits");
    const auto x362=WFEconomy::MandateView362(e);
    const auto live362=ZGLimits362::inspect(x362,b);
    const bool draft362=CharterPage==0&&b.Active&&!b.Mode&&(
        b.Plan.Lane!=p.Lane||b.Plan.Units!=p.Units||b.Plan.Runs!=p.Runs||b.Plan.Crew!=p.Crew||
        b.Plan.Cap!=p.Cap||b.Plan.Floor!=p.Floor||b.Plan.Margin!=p.Margin||b.Run>=b.Plan.Runs);
    auto copy362=b;
    int error362=Ch::Clear;
    if(draft362){
        auto market362=x362;int delta362=0;
        error362=Ch::propose(copy362,market362,Ch::Reassign,p,0,b.Own!=0,wallet362,delta362);
    }else if(!b.Active){
        copy362.Plan=terms;copy362.Stop=0;copy362.Run=0;copy362.Active=1;
        copy362.Float=CharterCash;copy362.Own=int(own);
        error362=I(WFEconomy::CharterQuote(d,Ch::Commission,terms,CharterCash,CharterShip),"reason");
    }
    const auto view362=ZGLimits362::inspect(x362,copy362);'''
    oldReason='const int reason=q.ReasonCode==Ch::Cash?(CharterCash<q.Cost+q.Fees?int(Ch::Cash):0):q.ReasonCode;'
    stage='''const int reason=error362?error362:view362.First;'''
    price='LeadAmount(Right,TEXT("首趟所需"),GroupCR(q.Cost+q.Fees),TEXT("CR"));'
    funds='if(I(d,"credits")>=300)act(Right,Ch::Deposit,TEXT("追加 300 CR"),300);'
    change("Workbench298.inl",
        (page,unit("limits_panel362.inl")+page),(anchor,forecast),(old,new),(pay,brief+pay),
        ('status,done?WFBenchColor::Good:WFBenchColor::Amber);',
         'status,done||live362.First==Ch::Clear?WFBenchColor::Good:WFBenchColor::Amber);'),
        (funds,'''const int missing362=live362.gap(Ch::Cash);
            if(!draft362&&missing362&&missing362!=300&&wallet362>=missing362)
                choice(Right,TEXT("co:fill362"),FString::Printf(TEXT("补足 %d CR"),missing362),
                    WFEconomy::CharterQuote(d,Ch::Deposit,b.Plan,missing362,CharterShip));
            '''+funds),
        (oldReason,stage),
        (price,'''LeadAmount(Right,TEXT("首趟所需"),GroupCR(view362.Required),TEXT("CR"));
            if(wallet362<CharterCash)Row298(Right,TEXT("转入还差"),CR298(CharterCash-wallet362),WFBenchColor::Amber,true);
            Gaps362(Right,x362,copy362,view362,wallet362,false);'''))
