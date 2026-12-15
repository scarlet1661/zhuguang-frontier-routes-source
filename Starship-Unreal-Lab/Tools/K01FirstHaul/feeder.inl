// The dock cooperative's tender, shuttle variant and fold-back locking leaves.
// Build in the same contractor sections as the extensible gallery, in metres.
// Individual powered parts are emitted on their own axes, not painted doors.
struct Basin : OrbitPier {
    explicit Basin(Metal& m):OrbitPier(m){}
    // CargoLighter
    void hoist(){
        hull(HardSteel,-Y*14.4,Y*14.4,X,4.,.9,4.,.9);
        for(double s:{-1.,1.}){
            hull(Mark,-Y*14.+X*(1.94*s),Y*14.+X*(1.94*s),X,.25,.76,.25,.76);
            panel(Primer,Y*(s*13.68)+Z*.72,X,Y,Z,4.67,1.45,1.25,.34);
            panel(Lamp,X*(s*2.08),Y,Z,X*s,6.77,.36,.24,.08);
        }
        panel(Edge,-Z*.07,X,Y,Z,5.2,9.9,1.55,.44);
        panel(HardSteel,-Z*1.4,X,Y,Z,4.32,8.66,.63,.15);
    }
    void runway(bool active=true){
        // The lens follows the reveal on the inclined return of the frame.
        // All basins have the same track. Only the assigned one is energised.
        for(double h:{-1.,1.}){
            const V3 t=(Y*h*.66+X*.68).GetSafeNormal();
            const V3 n=(X*.66-Y*h*.68).GetSafeNormal();
            const auto p=V3(50.15+.34-.031,h*15.33,6.10);
            const V3 roof=(X*.68+Z*.66).GetSafeNormal(),toPilot=(X*.66-Z*.68).GetSafeNormal();
            for(int j=0;j<5;j++){
                const V3 m=V3(50.15+.34-.04,h*((j+.5)*2.65),15.64);
                panel(Seal,m+toPilot*.009,Y*h,roof,toPilot,2.649,.732,.011,.01,.004);
                panel(active?Frost:Glass,m+toPilot*.021,Y*h,roof,toPilot,2.57,.663,.013,.02,.004);
            }
            for(int j=0;j<4;j++){
                const V3 v=p+Z*((j-1.5)*3.184);
                panel(Seal,v+n*.007,t,Z,n,.726,3.183,.009,.009,.003);
                panel(active?Frost:Glass,v+n*.014,t,Z,n,.625,3.119,.009,.03,.003);
            }
        }
    }

};
