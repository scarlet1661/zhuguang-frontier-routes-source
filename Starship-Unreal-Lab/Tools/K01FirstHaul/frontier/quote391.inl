// Preview this exact batch without posting a ledger entry. Delivery still
// requires the real station, a free ship, a live shift and an explicit signature.
struct FResearch391 {
    int Reason=ZGStrata::Material, Cash=0, Grants=0;
    bool Filed=false, Exclusive=false, Bulletin=false;
    static FResearch391 Estimate(const ZGStrata::Notes& Book391,int Now391,int Wallet391,bool Sell391){
        FResearch391 Z391;
        if(Book391.Result&&Book391.Result!=ZGStrata::verdict(Book391.One,Book391.Two))return Z391;
        auto Copy391=Book391;
        ZGStrata::Context Context391;
        Context391.At=Now391;
        Context391.Money=Wallet391;
        Context391.PlaceId=Sell391?ZGStrata::Pit:ZGStrata::University;
        Z391.Reason=ZGStrata::act(Copy391,Context391,Sell391?ZGStrata::Licence:ZGStrata::Deposit,Z391.Cash);
        if(Z391.Reason!=ZGStrata::Ok)return Z391;
        Z391.Grants=Copy391.Grant-Book391.Grant;
        Z391.Filed=Book391.Result&&!Sell391;
        Z391.Exclusive=Book391.Result&&Sell391;
        Z391.Bulletin=Z391.Filed&&(ZGAtlas::legend(Book391.One,Book391.Two,false)||ZGAtlas::legend(Book391.One,Book391.Two,true));
        return Z391;
    }
};
