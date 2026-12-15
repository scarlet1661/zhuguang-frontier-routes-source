// Seconds along the existing inbound curve, with its first two derivatives.
// u begins at the material boundary.  The handoff is C2 at join, then the
// original motion is kept exactly, including braking markers and berth speed.
struct FHarbourClock {
    double At,Rate,Slope;
    static FHarbourClock Read(double u,double exitSpan){
        const double join=exitSpan*4.;
        if(exitSpan<=0. || u>=join)return {u-exitSpan,1.,0.};
        const double t=u/join, v=1.-t;
        // u - exitSpan + exitSpan*(1-u/join)^3, in a form stable at zero.
        return {u*(.25+t*(.75-.25*t)), 1.-.75*v*v, 1.5*v/join};
    }
};
