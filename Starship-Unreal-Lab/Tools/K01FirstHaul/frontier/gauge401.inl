// Body points in metres, projected onto the actual moving freight room.
// Positive Y is pilot right. The video is mirrored by the existing lens brush.
namespace WFBacking401 {
struct Tip { double X,Y,Z; };
/* profile */
struct Frame {
    Tip At, Forward, Right, Up;
    double Aperture;
};
struct Gauge {
    bool Valid=false, Door=false;
    double ToStop=0, Left=0, Right=0, Tail=0, Half=0;
    double AftLeft=0, AftRight=0, LeftX=0, RightX=0, AftY=0;
    int Near=0;
};
inline Gauge Solve(const Frame& F){
    Gauge G;
    // A broadside or inverted vehicle must not produce swapped pilot cues.
    if(!(F.Forward.X>.25 && F.Right.Y>.25 && F.Up.Z>.25 &&
         F.Aperture>=0 && F.Aperture<=1 &&
         F.At.X>=-20 && F.At.X<=175 && F.At.Y>=-55 && F.At.Y<=55))return G;
    double X0=1e5,X1=-1e5,Y0=1e5,Y1=-1e5;
    double WingL=1e5,WingR=-1e5;
    for(const Tip& T:Profile){
        const double X=F.At.X+F.Forward.X*T.X+F.Right.X*T.Y+F.Up.X*T.Z;
        const double Y=F.At.Y+F.Forward.Y*T.X+F.Right.Y*T.Y+F.Up.Y*T.Z;
        if(!(X>-500 && X<500 && Y>-500 && Y<500))return {};
        if(X<X0){X0=X;G.AftY=Y;}
        if(X>X1)X1=X;
        if(Y<Y0){Y0=Y;G.LeftX=X;}
        if(Y>Y1){Y1=Y;G.RightX=X;}
        // The aft quarter alone draws the transom. Keep the widest point of
        // the WHOLE hull for the numbers, including the forward shoulder.
        if(T.X< -7.5){
            if(Y<WingL)WingL=Y;
            if(Y>WingR)WingR=Y;
        }
    }
    G.Door=X1>=47.30;
    const double Opening=14.20*F.Aperture*F.Aperture*(3.-2.*F.Aperture);
    G.Half=G.Door?(Opening<14.?Opening:14.):8.46;
    G.Left=G.Half+Y0;
    G.Right=G.Half-Y1;
    G.Tail=13.46+X0;
    G.ToStop=F.At.X;
    G.AftLeft=WingL;G.AftRight=WingR;
    G.Near=G.Left<=G.Right?-1:1;
    if(!G.Door && G.Tail<(G.Near<0?G.Left:G.Right))G.Near=0;
    G.Valid=true;
    return G;
}
// Measured along the parking axis. A sideways correction with constant
// longitudinal offset is not closing on the stop mark.
struct Motion {
    double Previous=0,Elapsed=0,Rate=0;
    bool Ready=false,Started=false;
    void Sample(const Gauge& G,double Delta){
        if(!G.Valid || !(Delta>0. && Delta<=.35)){*this={};return;}
        if(!Started){Started=true;Previous=G.ToStop;return;}
        Elapsed+=Delta;
        if(Elapsed>=.12){
            const double D=(Previous-G.ToStop)/Elapsed;
            Ready=D>=-220. && D<=220.;
            Rate=Ready?D:0.;
            Previous=G.ToStop;Elapsed=0;
        }
    }
};
}
