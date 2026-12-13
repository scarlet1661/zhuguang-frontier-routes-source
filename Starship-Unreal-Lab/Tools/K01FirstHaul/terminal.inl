// The low return girder of the starboard gallery ends at a vertical
    // dry sump. Two grey-water drums can be withdrawn from below the yoke.
    // The opposite side is kept open onto the outbound lighter.
    void services(){
        auto p=[](double x,double y,double z){return V3(x,74.+y,z);};
        for(double j:{-1.,1.}){
            const double y=9.*j;
            V3 a=p(14.,y-12.,-26.),b=p(102.,y-6.,-34.);
            V3 c=p(184.,y,-29.),d=p(223.,y,-18.);
            loft(Y,Z,{{a,13.,16.,HardSteel},{a+X*33.,9.,14.,Edge},
                      {b,6.,6.,Porcelain},{c,8.,8.,Edge},{d,11.,9.,Primer}});
            V3 tower=p(230.,y,35.);
            loft(X,Y,{{p(222.,y,-26.),16.,7.,HardSteel},{d,22.,9.,Primer},
                      {p(230.,y,16.),11.,7.,Edge},{tower,16.,12.,HardSteel}});
            hull(HardSteel,b,p(52.,y-13.,14.),Y,5.,4.,6.,5.);
            hull(Primer,b,p(134.,y-11.,19.),Y,5.,6.,3.,4.);
            hull(Primer,p(134.,y-11.,19.),c,Y,3.,4.,4.,5.);
            hull(Edge,c,p(230.,y,23.),Y,4.,7.,4.,4.);
            V3 last=a-Z*7.;
            for(auto next:{b-Z*3.1,c-Z*4.,d-Z*6.}){
                spun(Primer,last,next,1.5,1.5,9);
                spun(Edge,last,next*.088+last*.912,1.87,1.87,9);
                last=next;
            }
            auto bowl=p(209.,j*6.,4.);
            cistern(bowl,Z,5.25,27.,Porcelain);
            for(double end:{-1.,1.}){
                auto socket=bowl+Z*(end*16.7);
                spun(Edge,socket,socket+Z*(end*6.),1.6,1.6,12);
                auto a0=bowl+Z*(end*6.6);
                spun(Mark,a0-Z*.75,a0+Z*.75,5.32,5.32,16);
                hull(Edge,a0+X*3.,p(228.,y,4.+end*6.6),Y,4.,3.6,5.,3.8);
            }
        }
        for(int i:{0,1,2}){
            V3 f=p(104.+i*35.,-6.+i*3.,-34.+i*2.1);
            V3 a=f-Y*11.,b=f+Y*11.;
            hull(Edge,a,b,X,4.,8.3,4.,8.3);
            panel(Mark,a-Y*.26,X,Z,-Y,3.4,5.8,.58);
            panel(Frost,a-Y*.34+Z*1.5,X,Z,-Y,2.69,.92,.39);
        }
        auto seat=p(221.,0.,-17.);
        loft(X,Y,{{seat-Z*17.,17.,18.,Edge},{seat-Z*12.,27.,25.,Primer},
                  {seat-Z*7.,39.,30.,HardSteel},{seat-Z*3.,46.,33.,Edge},
                  {seat+Z*4.,45.,32.,Primer},{seat+Z*6.,38.,28.,HardSteel}});
        V3 dest=p(221.,0.,24.);
        hull(Edge,dest-X*21.,dest+X*9.,Y,27.,7.,29.,6.);
        for(int i:{-1,1}){
            V3 a=seat+X*i*22.4;
            galleryLine(a-Y*i*12.,a+Y*i*12.,Z,6.75,8,4);
            hull(Mark,a-Y*13.-Z*3.5,a+Y*13.-Z*3.5,X,1.3,1.6,1.3,1.6);
            for(double t:{-1.,1.}){
                auto lower=seat+Y*t*10.+X*i*13.;
                hull(Edge,lower-Z*6.,lower-Z*12.,X,4.,7.,3.,6.);
            }
        }
        auto heel=seat-Y*16.;
        galleryLine(heel-X*19.,heel+X*19.,Z,6.,14,13);
        // The occupied conveyor level below the side bay continues down
        // the inner stringer of the new span to the stores.
        auto f=p(104.,-6.,-34.),r=p(184.,0.,-29.);
        hull(HardSteel,f,r,Y,15.,8.,15.,8.);
        hull(Edge,p(20.,-11.,-26.),f,Y,16.,9.,15.,8.);
        hull(HardSteel,r,seat,Y,15.,8.,19.,11.);
        galleryLine(p(21.,-21.,-26.),p(103.,-16.,-34.),Z,4.8,21,11);
        galleryLine(p(103.,-16.,-34.),p(184.,-10.,-29.),Z,4.8,20,7);
    }
    // Origin is the centre of the suspension. Two doors, rail shoes
    // and a folding gangway are all clocked to the actual gradient.
    void customsCab(){
        auto line=(Y+Z*.066).GetSafeNormal(),up=(Z-Y*.066).GetSafeNormal();
        auto c=[&](double d){return line*d-up*4.65;};
        loft(X,up,{{c(-11.2),3.4,3.65,Edge},{c(-10.4),5.8,5.1,Mark},
              {c(-8.1),6.17,5.36,Porcelain},{c(8.1),6.17,5.36,Mark},
              {c(10.4),5.8,5.1,Edge},{c(11.2),3.4,3.65,Seal}});
        for(double side:{-1.,1.}){
            V3 a=c(-8.)+X*3.14*side,b=c(8.)+X*3.14*side;
            if(side<0.)galleryLine(b,a,up,3.04,8,9);
            else galleryLine(a,b,up,3.04,8,6);
            hull(Mark,a-up*1.94,b-up*1.94,X,.39,.6,.39,.6);
            hull(Edge,c(-9.)+X*side*1.3-up*2.67,c(9.)+X*side*1.3-up*2.67,X,1.14,.8,1.14,.8);
            for(double s:{-1.,1.}){
                auto end=c(11.*s)+X*1.38*side;
                panel(Frost,end+line*s*.23-up*.55,X,up,line*s,.63,.53,.67,.09,.026);
                auto shoe=c(s*5.7)+up*4.65;
                hull(HardSteel,shoe+X*side*3.7,shoe+X*side*2.-up*2.3,line,2.7,1.14,3.4,1.9);
                hull(Edge,shoe+X*side*3.7-line*1.93,shoe+X*side*3.7+line*1.93,X,2.91,1.36,2.91,1.36);
            }
        }
    }
