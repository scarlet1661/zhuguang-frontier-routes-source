// Cross-over, landside. At Haven the port track is given to a transfer
// car under the very same beam as the stairs opposite. Keep the shutters
// closed and the doors interlocked. A through aisle runs behind the frames.
void embark(){
    // Two parallel steel ways carried in sliding shoes. The suspension
    // frames underneath the cabin match a 9.9m centre-to-centre bogie pitch.
    for(double v:{.913,2.688}){
        tube(Edge,18.96,35.03,v,.947,.167,16);
        for(int i=0;i<8;i++){
            double x=19.538+i*2.14;
            hull(Primer,p(x,v,0.),p(x,v,.933),X,.564,1.063,.366,.671);
            hull(HardSteel,p(x-.311,v,.758),p(x+.311,v,.758),Z,.207,.573,.207,.573);
        }
    }
    for(double x:{21.955,31.855}){
        for(double v:{.913,2.688}){
            for(int i:{-1,1}){
                const V3 wheel=p(x+.87*i,v,1.487);
                shaft(HardSteel,wheel-A*.166,wheel+A*.175,.388,24);
                shaft(Edge,wheel+A*.16,wheel+A*.213,.303,24);
                shaft(Seal,wheel+A*.211,wheel+A*.255,.208,18);
                shaft(Mark,wheel+A*.247,wheel+A*.287,.101,12);
            }
            hull(Edge,p(x-1.199,v-.188,1.664),p(x+1.199,v-.188,1.664),Z,.431,.32,.432,.341);
            hull(HardSteel,p(x,v,1.37),p(x,v,2.029),X,.726,.491,.856,.661);
        }
    }
    // Rounded pentagonal end frames. The glass ribbon and the doors
    // are recessed between two separate extrusions of the hull.
    front();
    skin(Seal,26.89,3.703,14.578,3.981,.516,2.499,.632,.171);
    skin(Primer,26.89,3.779,14.356,3.704,2.151,2.622,.511,.138);
    skin(Glass,26.89,4.282,13.828,1.674,2.486,2.729,.37,.096);
    skin(Porcelain,26.89,2.919,13.655,.955,2.586,2.939,.246,.074);
    skin(Mark,26.89,3.266,13.126,.233,2.914,2.99,.078,.028);
    skin(Seal,26.89,2.193,12.696,.298,2.3,2.966,.114,.047);
    skin(Edge,26.89,5.201,13.242,.351,2.611,2.93,.156,.052);
    skin(Mark,26.89,5.468,12.349,.217,2.599,2.775,.068,.046);
    for(double x:{20.834,22.286,23.749,30.101,31.526,32.981}){
        skin(HardSteel,x,4.262,1.383,1.352,2.72,2.837,.219,.052);
        skin(Glass,x,4.274,1.268,1.212,2.831,2.873,.185,.016);
        skin(Frost,x,4.808,.878,.069,2.869,2.925,.024,.011);
        skin(Primer,x,3.779,.79,.168,2.853,2.916,.042,.014);
        skin(Seal,x,3.709,.806,.042,2.912,2.949,.016,.009);
    }
    for(double x:{25.121,28.6}){
        skin(HardSteel,x,3.634,1.231,2.861,2.686,3.011,.143,.021);
        skin(Primer,x,3.584,1.093,2.655,3.009,3.046,.102,.016);
        skin(Seal,x,4.179,.771,1.203,3.041,3.085,.162,.014);
        skin(Glass,x,4.179,.677,1.095,3.06,3.095,.138,.009);
        skin(Mark,x,3.189,1.041,.283,3.045,3.083,.044,.015);
        skin(Lamp,x,5.152,.958,.089,2.91,3.056,.019,.011);
    }
    skin(Porcelain,26.865,3.656,2.18,2.998,2.675,3.036,.162,.076);
    skin(Seal,26.865,4.426,1.951,.944,3.014,3.074,.151,.025);
    for(int i=-2;i<=2;i++)
        skin(i==0?Lamp:Mark,26.86+i*.326,4.416,.16,.54,3.063,3.116,.062,.021);
    for(double u:{19.81,33.96}){
        skin(Porcelain,u,3.816,.496,2.476,2.126,2.903,.239,.077);
        skin(Seal,u,3.045,.389,.713,2.887,2.971,.088,.023);
        skin(Lamp,u,3.056,.227,.379,2.969,3.007,.05,.014);
    }
    // Connection mast to the switch room, not a floating roof beacon.
    fold(19.49,34.32,{{.494,7.337,HardSteel},{2.698,7.337,Seal},{3.027,7.645,Edge},
                          {3.012,8.019,Primer},{1.487,8.013,Primer},{.39,7.995,Seal}},Edge);
    for(double u:{20.726,26.93,33.164}){
        hull(Edge,p(u,.665,9.855),p(u,2.766,7.885),X,.251,.308,.292,.238);
        hull(HardSteel,p(u,1.166,7.335),p(u,1.166,5.663),X,.456,.496,.361,.451);
        skin(Mark,u,7.732,5.83,.173,3.017,3.064,.046,.02);
    }
    for(int i=-5;i<=5;i++){
        const double u=26.916+i*1.289;
        skin(HardSteel,u,8.752,1.232,1.284,.41,.638,.094,.038);
        skin(Glass,u,8.782,1.093,1.129,.625,.771,.082,.043);
        skin(Frost,u,9.215,.821,.061,.763,.809,.026,.012);
        skin(Porcelain,u,8.21,1.103,.178,.691,.813,.034,.018);
    }
}

// Close to the ship a dismantled reflector sits in the jig. Banks of
// replacement mirror leaves stand vertically, edge-protected for transport.
void spares(){
    reflector(30.133,3.86,2);
    front();
    skin(HardSteel,22.473,.353,6.496,.732,.478,3.018,.151,.064);
    skin(Edge,22.469,.637,6.376,.149,.619,3.131,.029,.012);
    for(int i=-2;i<=2;i++){
        const double x=22.448+1.223*i;
        const double z=i<0?4.094:3.628;
        const V3 n=(A*.817-X*.576).GetSafeNormal();
        const V3 u=perp(n,X);
        const V3 base=p(x,1.978,.628);
        const V3 end=base-u*.79+Z*(z*2.0);
        // Stay within the cage. Each tilted petal has its own strap
        // and edge guard. The carrier shoes lock on to two rolled rails.
        hull(Primer,base+Z*.084,end,u,1.301,.267,.416,.468,.145,Edge);
        hull(HardSteel,base+u*.652,end+u*.233,u,.156,.421,.141,.613);
        hull(Edge,base+u*.528+n*.113,end+u*.118+n*.171,u,.106,.126,.113,.204);
        hull(Edge,base-u*.546+n*.127,end-u*.146+n*.184,u,.126,.116,.129,.204);
        for(double t:{.193,.774}){
            V3 mid=FMath::Lerp(base,end,t);
            hull(Mark,mid-Z*.142+n*.052,mid+Z*.143+n*.052,u,1.489-t*.838,.461,1.49-t*.846,.463);
        }
        hull(Seal,p(x,1.86,.616),p(x,1.86,1.211),X,1.189,2.174,1.011,1.241);
        skin(Primer,x,.437,1.194,.275,3.013,3.066,.042,.021);
    }
    for(double x:{19.302,25.455}){
        hull(Edge,p(x,2.905,.437),p(x,2.905,9.879),X,.239,.334,.186,.324);
        hull(Primer,p(x,.438,7.119),p(x,2.93,8.931),X,.253,.348,.248,.327);
    }
    for(double z:{1.745,5.064}){
        tube(Primer,19.363,25.52,2.914,z,.151,12);
        tube(Mark,19.388,25.49,3.041,z,.051,9);
    }
}
