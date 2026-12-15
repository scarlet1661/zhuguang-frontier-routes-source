// Recessed centre-line signals are visible from both sides of the threshold.
// The occupant light is a separate circuit above the two inspection windows.
static void rangeGlass(Metal& Body,Metal& Light,int Side) {
    const V3 Out(1.,0.,0.),Right(0.,double(Side),0.),Up(0.,0.,1.);
    // The mounting plane follows the 45 degree return. Glass stays inside
    // the groove, leaving the bronze guide surface visible to a passing ship.
    const V3 mid=Out*5087.+Up*1495.+Right*1464.;
    const V3 rail=(Right-Up)*.70710678118655, transverse=(Right+Up)*.70710678118655;
    Body.place(mid,rail,transverse,Out);
    Light.place(mid,rail,transverse,Out);
    Body.pad(HardSteel,0.,0.,233.,19.,-4.,2.,3.,1.);
    Body.pad(Seal,0.,0.,227.,14.,1.,2.5,2.,.61);
    Light.pad(Frost,0.,0.,208.,7.3,1.9,2.7,2.,.6);
    Body.place({4870.,0.,0.},Right,Up,Out);
    Light.place({4870.,0.,0.},Right,Up,Out);
}
