// A survey card keeps the face on which the bit was sent out, even after the
// sector clock advances. This is only an eligibility test for the sample box.
// It does not assay the core, surrender the permit or write an entry.
struct FCollect371 {
    enum { Used=101, ReadOnly=102, Shared=103, WaitForCart=104, Service=105 };
    static int Test(const ZGStrata::Notes& book,const ZGStrata::Core& sample,int at,int cash,bool spent){
        auto copy=book;
        int paid=0;
        const ZGStrata::Context request{at,ZGStrata::Excavation,0,0,cash,sample};
        const int result=ZGStrata::act(copy,request,ZGStrata::Stow,paid);
        if(result!=ZGStrata::Ok)return result;
        return spent?int(Used):int(ZGStrata::Ok);
    }
    static ZGStrata::Core Candidate(const ZGAssay::Lot& l,const ZGAssay::Card& card,
                                    int rock,int line,int at,int issued){
        // Already selected, on the probe rack, or about to bore.
        if(l.Phase==ZGAssay::Sample&&l.Line&&rock==l.Rock)
            return {rock,l.Lease,l.Line,l.Number};
        if(card.waiting())return {rock,card.Face,card.Line,card.Seq};
        const int high=l.Number>issued?l.Number:issued;
        return {rock,ZGAssay::lease(at),line,high>=2147483647?0:high+1};
    }
};