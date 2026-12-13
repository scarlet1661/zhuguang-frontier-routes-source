// Local metres would be too coarse for the gate hardware. The datum is in cm
// on the front skin of the original 70 cm leaf. Visible hardware always stays
// beneath the fixed lintel and between the two guides during the entire stroke.
struct Machined {
    Metal& W;
    explicit Machined(Metal& m):W(m){}
    void rod(int mat,V3 A,V3 B,double radius,int segments=12,int end=-1){
        V3 D=(B-A).GetSafeNormal();
        V3 T=(D^(FMath::Abs(D.Z)>.93?V3::XAxisVector:V3::ZAxisVector)).GetSafeNormal();
        V3 R=D^T;
        TArray<V3,TInlineAllocator<16>> p,q;
        for(int i=0;i<segments;i++){
            double a=UE_PI*(2.*i+1.)/segments;
            V3 b=(T*FMath::Cos(a)+R*FMath::Sin(a))*radius;
            p.Add(A+b);q.Add(B+b);
        }
        W.Sections[mat].cap(p,-D,T);W.Sections[end<0?mat:end].cap(q,D,T);
        for(int i=0;i<segments;i++){
            int j=(i+1)%segments;
            W.Sections[mat].quad(p[i],p[j],q[j],q[i],p[i]+p[j]-A*2.);
        }
    }
    V3 point(double u,double v,double t){return W.pt({u,v},t);}
    void nut(double u,double v,double d,double r,int mat=Edge){
        rod(mat,point(u,v,d-.15),point(u,v,d+r*.46),r,6);
    }
    void spine(int mat,V3 A,V3 B,double w,double first,double last){
        V3 C=(A+B)*.5,D=B-A;
        double tilt=FMath::Atan2(D.Y,D.X);
        W.pad(mat,C.X,C.Y,FMath::Sqrt(D.X*D.X+D.Y*D.Y),w,first,last,.062*w,.036*w,tilt);
    }
};
// Two leaves are identical from the workshop, but carry distinct services.
// Return channel behind each horizontal truss remains accessible end to end.
static void pressureWeb(Metal& M,double Side,bool Outer) {
    Machined Fab(M);
    // Existing pressed trays start at y=25..1375 and are 4 cm proud.
    // Blank the whole surface first. Lower blade is clear of the deck.
    M.pad(Seal,700,633.5,1397,1584,-.62,6.6,1.2,.53);
    for(double k:{-1.,1.}){
        double z=634.+389.*k;
        // Two independently replaceable skins with diagonal stiffeners.
        M.pad(HardSteel,725.,z,1300,766,6.4,7.91,5.,.66);
        for(int i=0;i<5;i++){
            double span=i==4?176.:271.;
            double u=89.+274.*i+span*.5;
            M.pad(HardSteel,u,z,span,747,7.81,8.55,2.1,.54);
            // Pressed break line and folded edge. 20 mm to pick up a grazing light.
            M.pad(i==3?Edge:HardSteel,u+span*.5-2.2,z,3.53,741,8.48,10.56,.48,.43);
        }
        double rail=634.+k*431.;
        M.pad(Seal,733,rail,1332,58.,8.4,11.,2.,1.);
        M.pad(Edge,733,rail+17.*k,1332,5.9,10.9,17.,.82,1.);
        M.pad(Primer,734,rail-15.*k,1330,13.,10.78,15.6,1.6,1.1);
        for(int i=0;i<18;i++)
            M.pad(HardSteel,134.+i*71.,rail,9.5,45.,10.33,17.57,1.7,1.3,.28*i/(i+1.));
        Fab.spine(Seal,{84.,rail+29.*k,0},{461.,rail+302.*k,0},61.,8.36,11.9);
        Fab.spine(HardSteel,{84.,rail+29.*k,0},{461.,rail+302.*k,0},42.,11.18,14.);
        Fab.spine(Edge,{90.,rail+20.*k,0},{461.,rail+288.*k,0},4.22,12.7,15.46);
        // A single swaged pressing between the folded return and the splice.
        // Shallow longitudinal ribs die into the formed end stops.
        for(int j=0;j<3;j++){
            double u=971.+j*21.,span=761.-j*42.;
            M.pad(HardSteel,u,rail+k*(92.+j*76.),span,23.,8.3,13.8,8.,5.);
        }
        for(double u:{555.,1353.}){
            M.pad(HardSteel,u,rail+k*169.,21.,249.,8.41,14.18,2.,1.);
            for(double n:{67.,264.})Fab.nut(u,rail+k*n,14.04,4.3,Primer);
        }
    }
    // The central rib carries the edge seal and its two removable returns.
    M.pad(Seal,20.,631.,38.,1587.,1.,12.2,2.,.81);
    M.pad(Edge,11.5,631,11.,1587.,12.,14.62,1.,.86);
    M.pad(Primer,50.,631.,26.,1587.,6.1,15.,1.,.75);
    M.pad(Mark,45.,631.,15.,1578.,14.8,15.45,.48,.2);
    for(int j=0;j<5;j++){
        const double z=-46.+326.*j;
        M.pad(Seal,43.,z,78.5,128.,14.5,18.,9.,2.2);
        M.pad(Edge,45.,z,63.,106.,17.2,20.73,6.,2.1);
        M.pad(HardSteel,45.,z,47.,75.,20.52,21.9,2.,.57);
        for(double h:{-1.,1.})Fab.nut(46.,z+h*43.,20.7,4.2);
        for(int t:{-1,1})M.pad(Mark,46.,z+t*15.,42.,9.,21.61,22.4,1.,.42,.26*Side);
    }
    M.pad(HardSteel,1381.,632.,31.,1557.,6.4,16.,1.5,.75);
    for(int i=0;i<2;i++){
        double z=i?1387.:-111.;
        M.pad(Seal,726.,z,1279.,72.,7.21,14.,5.,2.1);
        M.pad(Primer,726.,z,1264.,59.,13.86,18.,4.,1.25);
        M.pad(Edge,726.,z+(i?1.:-1.)*24.,1237.,5.1,17.2,20.,.64,.54);
        for(int j=0;j<4;j++){
            double u=227.+311.*j;
            M.pad(HardSteel,u,z,202.,35.,17.82,21.,2.,1.5);
            for(int h:{-1,1})Fab.nut(u+h*92.,z,21.,5.);
            M.pad(i?Edge:Mark,u,z,121.,7.,20.6,21.81,1.,.3);
        }
    }

    // A continuous set of spliced webs. The seal is duplicated at the back door,
    // the lettering, where fitted, sits between the stiffeners on captive studs.
    M.pad(Seal,718.,632.,1287.,86.,8.3,11.74,4.,.7);
    for(double t:{-1.,1.}){
        double y=640.+t*128.;
        M.pad(Primer,720.,y,1289.,21.,8.3,17.3,3.5,1.6);
        M.pad(Edge,720.,y+t*10.,1279.,4.5,16.,18.35,1.2,.74);
        for(int j=0;j<18;j++){
            double u=107.+j*72.;
            if(j%4==0||j==17){
                M.pad(HardSteel,u,y,67.,27.,17.2,19.65,3.,.94);
                for(double k:{-1.,1.})Fab.nut(u+k*22.,y,19.58,3.5);
            }
        }
        for(double u:{101.,1307.}){
            Fab.spine(HardSteel,{u,640.+t*141.,0.},{u+(u>400?-172.:172.),640.+t*388.,0.},24.,8.38,15.2);
            Fab.spine(Primer,{u,640.+t*141.,0.},{u+(u>400?-172.:172.),640.+t*388.,0.},7.,14.98,16.6);
        }
    }
    if(Side<0.&&!Outer){
        M.pad(Seal,688,640,732,235,10.,20.16,4.,.85);
        M.pad(HardSteel,688,640,706,226,20.1,22.1,3.,.7);
        for(double a:{-1.,1.})for(double b:{-1.,1.})
            Fab.nut(688+a*347.,640+b*93.,22.,3.95);
    }else{
        // Rail through the neutral axis, continuous in both directions.
        M.pad(HardSteel,718.,640.,1286.,225.,8.1,12.,2.,.82);
        for(double a:{-1.,1.}){
            M.pad(Seal,716.,640.+a*48.,1242.,30.,11.93,12.65,3.,.53);
            M.pad(HardSteel,716.,640.+a*48.,1238.,26.,12.57,17.,2.6,2.03);
            M.pad(Edge,716.,640.+a*56.,1233.,3.45,16.75,17.72,.6,.54);
        }
        for(double u:{123.,605.,652.,1264.}){
            M.pad(Primer,u,640.,28.,212.,11.67,18.,2.,1.24);
            for(double y:{557.,723.})Fab.nut(u,y,17.78,4.4);
        }
        M.pad(Outer?Mark:Primer,360.,640.,435.,6.,11.9,13.,.7,.4);
    }
}
static void leaf(Metal& M,double Direction){
    pressureWeb(M,Direction,false);
}
