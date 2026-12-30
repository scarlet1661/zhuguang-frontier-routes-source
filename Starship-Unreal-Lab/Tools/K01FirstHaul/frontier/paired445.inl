// A white mark is a map annotation, not an assay. Keep the two readings
// attached to the actual bore, even after changing strata or selling a report.
struct FWhiteLine445 {
    ZGStrata::Core Point[2];
    int Report=0;
    bool Archive=false;
    static int Index(int id){return id==1?0:id==3?1:-1;}
    void Put(const ZGStrata::Core& sample){
        const int i=Index(sample.Rock);
        if(i>=0&&ZGStrata::listed(sample))Point[i]=sample;
    }
    int Echo(int i) const{
        return ZGStrata::listed(Point[i])?ZGAssay::response(ZGStrata::body(Point[i])):-1;
    }
    int Samples() const{return int(ZGStrata::listed(Point[0]))+int(ZGStrata::listed(Point[1]));}
    int Match() const{
        if(Samples()!=2)return 0;
        return Echo(0)==Echo(1)?1:2;
    }
    FWhiteLine445(const ZGStrata::Notes& log,const ZGAtlas::History& personal){
        Put(log.One);Put(log.Two);
        // A partial new pair must not inherit its missing side from an older report.
        if(Samples()){
            if(Samples()==2&&log.Result&&log.Result==ZGStrata::verdict(log.One,log.Two))Report=log.Result;
            return;
        }
        const auto& pair=personal.Last;
        if(!pair.Office||!pair.Report||!ZGAtlas::legend(pair.Lead,pair.Check,false)||
           pair.Report!=ZGStrata::verdict(pair.Lead,pair.Check))return;
        Put(pair.Lead);Put(pair.Check);
        Archive=true;
        Report=pair.Report;
    }
};
