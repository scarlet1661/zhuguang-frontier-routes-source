"""T0086. Read-only yard comparison. The real offer and switching code stay authoritative."""
DECL = """    // Preview another layout without replacing the live book, selecting an order or signing.
    Map OfferFrom418(const Map& projected,const FString& job) const {
        auto probe=*this;
        probe.State=projected;
        return probe.OrderOffer(job);
    }
"""

def install(change, read, unit):
    mark='    Map OrderOffer(const FString& Key) const; // Pure quote and admission reasons.\n'
    change("Session.h",(mark,mark+DECL))
    insert='void ListHull209('
    change("Shipyard463.inl",
        (insert,unit("pair418.inl")+insert),
        ('''            if(!Assigned&&!WFEconomy::UnderCharter(E,FleetSelection463)&&
               (!Quoted||B(View,"switching")))
                FleetBrief210(Detail,E,Fleet,FleetSelection463,selected,own,Active);''',
         '''            if(!Assigned&&!WFEconomy::UnderCharter(E,FleetSelection463)){
                if(!Quoted){
                    if(!Bays418)Pair418(Mid,Detail,Fleet,FleetSelection463);
                    else FleetBrief210(Detail,E,Fleet,FleetSelection463,selected,own,Active);
                    Toggle418(Mid);
                }else if(B(View,"switching")){
                    FleetBrief210(Detail,E,Fleet,FleetSelection463,selected,own,Active);
                    Leaving418(Detail,G.Session.Data());
                }
            }'''),
        ('''            LeadAmount(Detail,TEXT("货舱容量"),TEXT("32"),TEXT("U"),WFBenchColor::Text,42);''',
         '''            if(!Quoted)Pair418(Mid,Detail,M(View,"fleet"),FString());
            else LeadAmount(Detail,TEXT("货舱容量"),TEXT("32"),TEXT("U"),WFBenchColor::Text,42);'''))

def verdict419(change):
    # Keep the existing 418 witness reproducible. A longer verdict must never
    # displace the comparison value, especially on the second hull.
    change('Shipyard463.inl',
        ('''            else if(ok&&need<=available)extra=FString::Printf(TEXT("余 %d U"),available-need);''',
         '''            else if(need>available)extra=FString::Printf(TEXT("差 %d U"),need-available);
            else extra=FString::Printf(TEXT("余 %d U"),available-need);'''),
        ('''        const bool narrow=state.Len()>9;''',
         '''        const bool narrow=state.Len()>13;'''),
        ('''        if(!wear.IsEmpty())Kicker(side,wear,WFBenchColor::Amber);''',
         '''        if(narrow&&!extra.IsEmpty())Kicker(side,extra);
        if(red&&!core){
            const auto fit=Parts418(bank,key);
            if(!fit.IsEmpty())Kicker(side,fit);
        }
        if(!wear.IsEmpty())Kicker(side,wear,WFBenchColor::Amber);'''),
        ('else if(I(q,"shortfall")>0)state=FString::Printf(TEXT("整单缺 %d U"),I(q,"shortfall"));',
         'else if(I(q,"shortfall")>0)state=TEXT("整单装不下");'))
