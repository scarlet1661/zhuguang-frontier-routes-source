// Reparameterise a single straight quantum span. At either end the leading
// displacement is 1450 * elapsed^3 metres, independent of the interplanetary
// distance. Extra distance is absorbed in the middle with an order-8 integral.
// Both terms are monotone, mirror symmetric and C2 at rest. No camera offset.
#ifndef K01_PORT_SPAN
#define K01_PORT_SPAN
struct FPortSpan
{
    double Fraction,Rate,Slope;
    static double Shelf(double Duration,double Distance)
    {
        const double Leading=145.*Duration*Duration*Duration;
        return Distance>Leading?Leading/Distance:1.;
    }
    static double Peak(double Duration,double Distance)
    {
        const double Mix=Shelf(Duration,Distance);
        return 1.875*Mix+(51480./16384.)*(1.-Mix);
    }
    static FPortSpan Read(double T,double Duration,double Distance)
    {
        const double Mix=Shelf(Duration,Distance);
        const double X=T>.5?1.-T:T, U=X*(1.-X), U2=U*U, U6=U2*U2*U2;
        const double X2=X*X, X4=X2*X2;
        const double First=X2*X*(10.+X*(-15.+6.*X));
        const double Second=X4*X4*(6435.+X*(-40040.+X*(108108.+X*(-163800.+
            X*(150150.+X*(-83160.+X*(25740.-3432.*X)))))));
        const double Short=Mix*First+(1.-Mix)*Second;
        return {T>.5?1.-Short:Short,
                30.*Mix*U2+(1.-Mix)*51480.*U6*U,
                (1.-2.*T)*(60.*Mix*U+(1.-Mix)*(7.*51480.)*U6)};
    }
};
#endif
