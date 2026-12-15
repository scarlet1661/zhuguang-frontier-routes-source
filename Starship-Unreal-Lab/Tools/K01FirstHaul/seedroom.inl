static bool cropRoom(AWayfarerWorld& Owner,USceneComponent* Room,UFont* Font,UMaterialInterface** Finish,UMaterialInterface* Laminate){
    using A=Harvest;
    constexpr double y=A::p,f=A::f;
    auto* Rim=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WayRim.M_WayRim"));
    // Washable enamel skin in the wet room. Old M_Structural exposed the
    // same ship-scale corrosion through the sterile liners and the crate.
    auto* Enamel=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulPlating/M_WayVitreous.M_WayVitreous"));
    auto* Foliage=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/FirstHaulCatchments/M_Produce.M_Produce"));
    if(!Enamel||!Foliage||!Rim||!Laminate||!Owner.HouseBar)return false;
    auto finish=[&](FLinearColor enamel,float rough,float alloy){
        auto* coat=UMaterialInstanceDynamic::Create(alloy>.3f?Rim:Enamel,&Owner);
        coat->SetVectorParameterValue(TEXT("Tint"),enamel);
        coat->SetScalarParameterValue(TEXT("Roughness"),rough);
        coat->SetScalarParameterValue(TEXT("Metallic"),alloy);
        return coat;
    };
    UMaterialInterface* Rack[Count];
    UMaterialInterface* Greens[Count];
    for(int k=0;k<Count;k++){Rack[k]=Finish[k];Greens[k]=Finish[k];}
    Rack[Porcelain]=finish({.355f,.388f,.368f},.52f,.037f);
    Rack[Seal]=finish({.027f,.033f,.031f},.871f,.023f);
    Rack[HardSteel]=finish({.141f,.154f,.159f},.498f,.799f);
    Rack[Edge]=finish({.244f,.268f,.279f},.572f,.713f);
    Rack[Mark]=finish({.584f,.193f,.016f},.557f,.027f);
    Rack[Glass]=Laminate;
    Rack[Primer]=finish({.103f,.158f,.157f},.715f,.058f);
    Rack[Frost]=Owner.HouseBar.Get();
    auto* outer=UMaterialInstanceDynamic::Create(Foliage,&Owner);
    auto* young=UMaterialInstanceDynamic::Create(Foliage,&Owner);
    Greens[Glass]=outer;Greens[Mark]=young;
    Owner.OuterLeaf=outer;Owner.NewLeaf=young;
    for(int index=0;index<3;index++){
        Metal insert;A unit(insert);unit.replaceable(index);
        auto* pack=insert.mount(Owner,Room,Room,Rack,TEXT("Circulator"));
        if(!pack)return false;
        pack->SetCastShadow(true);pack->SetVisibility(index==0);
        Owner.PumpInserts.Add(pack);
    }
    {
        Metal Frame;A bay(Frame);bay.install();
        auto* boxes=Frame.mount(Owner,Room,Room,Rack,TEXT("CultivationFloor"));
        if(!boxes)return false;
        boxes->SetCastShadow(true);
    }
    {
        Metal Bloom;A bed(Bloom);bed.living();
        auto* leaves=Bloom.mount(Owner,Room,Room,Greens,TEXT("CultivationRows"));
        if(!leaves)return false;
        leaves->SetCastShadow(true);
    }
    Metal Gate;A bar(Gate);bar.grate();
    auto* guard=Gate.mount(Owner,Room,Room,Rack,TEXT("GreenhouseGuard"));
    landsideBody(Owner,guard,{-49.79,2.72,Daybreak::Floor+.78},{.113,12.052,.83});
    guard->SetRelativeLocation({0.,0.,-192.});
    Owner.CropRail=guard;
    A::bodies([&](V3 c,V3 half){landsideBody(Owner,Room,c,half);});
    for(int plane=0;plane<2;plane++)for(double s:{-1.,1.}){
        Metal Skin;A sheet(Skin);sheet.leaf(s);
        auto* shutter=Skin.mount(Owner,Room,Room,Rack,TEXT("GlasshouseSlide"));
        landsideBody(Owner,shutter,{A::hatch,y+.472*s,f+1.30},{.084,.473,1.306});
        shutter->SetRelativeLocation({-615.*plane,0.,0.});
        Owner.CropLeaves.Add(shutter);
    }
    // The sign is on a fixed riser. The pump readout alone carries the
    // operating condition; it is changed only by ReportFarm.
    const FLinearColor Ink(.845f,.811f,.699f,1.f);
    plate(Owner,Room,Room,Font,TEXT("三号温室"),{-4885.,y*100.,182.},{1,0,0},197.,36.,Ink);
    plate(Owner,Room,Room,Font,TEXT("机库"),{-6250.,y*100.,146.},{-1,0,0},131.,31.,Ink);
    Owner.FarmNotice=plate(Owner,Room,Room,Font,TEXT("三号温室"),
        (A::controls()+V3(.035,0.,.036))*100.,{1,0,0},52.,17.,Ink);
    for(double x:{-51.4,-58.81,-63.59})houseLamp(Owner,Room,{x,y,f+3.14},{x-.877,y,f+.36},125.,6.,true);
    for(double x:{-68.,-74.68,-79.29,13.48,18.15,23.24}){
        double c=x<0.?y:A::run;
        for(double h:{-1.,1.,3.}){
            if(h>2.&&x>=0.)continue;
            double row=c+h*2.44;
            houseLamp(Owner,Room,{x,row,f+3.87},{x,row,f+.87},113.,7.69,true);
        }
        if(x>0.){
            for(double h:{-3.,3.})houseLamp(Owner,Room,{x,c+h*2.57,f+3.87},{x,c+h*2.55,f+.88},78.,7.57);
        }else{
            houseLamp(Owner,Room,{x,2.56,f+3.87},{x,1.87,f+.87},123.,7.58);
        }
    }
    houseLamp(Owner,Room,{-77.1,y,f+3.48},{-79.45,y,f+1.57},151.,5.52);
    // Walking light stays on regardless of crop state. The spectrum and
    // intensity of the shelf lights follow the working circuit only.
    auto illuminate=[&](V3 source,V3 target,double range){
        Owner.GrowCircuit.Add(houseLamp(Owner,Room,source,target,66.,range));
    };
    auto reveal=[&](int type,V3 at,V3 side,V3 along){
        if(!type)return;
        if(type==4){
            illuminate(at+side*4.70+V3(0,0,4.86),at+side*4.11+V3(0,0,1.56),7.41);
            illuminate(at+side*11.48+V3(0,0,4.89),at+side*9.54+V3(0,0,1.25),6.878);
        }else if(type==3){
            houseLamp(Owner,Room,at+side*2.214+V3(0,0,3.18),at+side*3.28+V3(0,0,1.33),46.,4.965,true);
        }else for(double h:{-1.668,1.668}){
            auto eye=at+along*h;
            illuminate(eye+side*2.375+V3(0,0,3.081),eye+side*3.11+V3(0,0,1.162),4.052);
        }
    };
    for(double x:{13.62,22.758})for(double h:{-1.,1.}){
        // One task light per side of the picking walk, set back from the front edge.
        illuminate({x,A::run+h*2.06,f+3.93},{x,A::run+h*2.62,f+1.279},6.069);
        houseLamp(Owner,Room,{x,A::run+h*4.81,f+4.28},{x,A::run+h*2.48,f+6.3},66.,7.22,true);
    }
    for(int i=0;i<19;i++){
        const double t=-17.4-149.6*(i+.5)/19.;
        for(double h:{-1.,1.})reveal(A::gallery(true,i,h),{A::cross,t,f},{h,0,0},{0,-1,0});
        bool pier=i<1||i==5||i==6||i==12||i==13||i==18;
        const bool high=i>=7&&i<=11;
        houseLamp(Owner,Room,{A::cross,t,f+(high?4.835:3.302)},{A::cross,t,f+.08},
            high?238.:pier?137.:83.,high?9.47:8.88,pier);
        if(high){
            houseLamp(Owner,Room,{A::cross-1.5,t,f+3.393},{A::cross+.6,t,f+4.807},64.,5.992,true);
        }else if((i%3)==0){
            houseLamp(Owner,Room,{A::cross-1.1,t,f+2.47},{A::cross+1.69,t-1.,f+1.68},67.,5.481,true);
        }
    }
    for(int i=0;i<11-A::ArcBays;i++){
        const double t=A::cross+2.+81.5*(i+.5)/11.;
        for(double h:{-1.,1.})reveal(A::gallery(false,i,h),{t,A::run,f},{0,h,0},{1,0,0});
        houseLamp(Owner,Room,{t,A::run,f+3.302},{t,A::run,f+.08},i<2||i==10?163.:53.,7.31,true);
    }
    // Place the work light at each crossover, not behind the leaf canopies.
    for(double h:{-1.,1.}){
        const double l=A::crossHead(h);
        houseLamp(Owner,Room,{l,A::run+h*4.73,f+3.913},{l,A::run+h*6.63,f+.831},67.,5.83,true);
        const double q=A::threshold+(h<0.?6.5:2.5)*A::cell;
        const double at=f+(h<0.?0.:A::story);
        houseLamp(Owner,Room,{q,A::run+h*2.98,f+3.744},{q,A::run+h*6.12,f+.973},154.,6.85);
        houseLamp(Owner,Room,{q,A::run+h*5.62,at+4.06},{q,A::run+h*7.23,at+1.21},237.,6.83,true);
    }
    // Recess lights in the handrail columns. The crop shelves stay on
    // their own circuit so the pedestrian bridge never loses its lighting.
    for(int k=0;k<=A::ArcBays;k+=2){
        double x=A::threshold+k*A::cell;
        for(double h:{-1.,1.}){
            double reach=k==A::ArcBays?-3.6:k==0?3.6:h*3.3;
            houseLamp(Owner,Room,{x,A::run+h*1.58,f+3.019},{x+reach,A::run+h*.15,f+.69},191.,11.644,h>0.);
        }
        if(k==A::ArcBays)continue;
        x+=A::cell;
        for(double h:{-1.,1.}){
            houseLamp(Owner,Room,{x,A::run+h*3.76,f+4.78},{x,A::run+h*6.77,f+2.87},257.,11.24,h<0.);
            houseLamp(Owner,Room,{x,A::run+h*3.64,f+8.82},{x,A::run+h*7.,f+16.287},333.,22.71);
            houseLamp(Owner,Room,{x,A::run+h*3.91,f-2.113},{x,A::run+h*7.,f-5.817},263.,12.1);
        }
    }
    return Owner.FarmNotice!=nullptr&&Owner.CropLeaves.Num()==4;
}
