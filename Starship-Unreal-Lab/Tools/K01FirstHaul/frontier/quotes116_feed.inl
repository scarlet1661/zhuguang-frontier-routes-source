    // The open quote page alone reads the market, and only when a figure on it can have moved.
    bool Take116(const FWayfarerGameplay& Game){
        using namespace WFData;
        Offered116=WFQuotes116::Available(Game);
        if(Page!=1){Basis116.Reset();Newer116=false;return false;}
        if(!Offered116){
            Page=0;
            Newer116=false;
            Basis116.Reset();
            Quotes116=WFQuotes116::FPage();
            Invalidate(EInvalidateWidgetReason::Paint);
            return true;
        }
        Newer116=WFQuotes116::Newer(Game);
        const auto E=M(Game.Session.Data(),"economy");
        FString Basis=FString::Printf(TEXT("%s|%s|%d|%d|%d"),*Game.Flight.Destination,*Game.Flight.State.Dock,
            I(M(E,"watch"),"rev"),I(M(E,"district"),"shift"),I(M(M(E,"district"),"wire"),"asof"));
        if(Basis==Basis116)return false;
        Basis116=MoveTemp(Basis);
        Quotes116=WFQuotes116::Read(Game);
        Invalidate(EInvalidateWidgetReason::Paint);
        return true;
    }
