// Ship reference dimensions in cm. A pair of continuous packing bands belongs
// to the pallet. The ship only grips its runners. Both faces of a pair are
// driven from one shaft, with a cam on the last 20% of the ram travel.
static void cabinStock(AActor& Owner,UMaterialInterface** Fin){
    Fin[Seal]      =facing(Owner,{.029f,.036f,.038f},{.001f,.0015f,.002f},.71f,.014f);
    Fin[HardSteel] =facing(Owner,{.16f,.194f,.205f},{.0033f,.0044f,.0048f},.37f,.60f);
    Fin[Primer]    =facing(Owner,{.258f,.302f,.256f},{.0038f,.0049f,.0038f},.53f,.095f);
    Fin[Porcelain] =facing(Owner,{.61f,.60f,.527f},{.008f,.008f,.006f},.47f,.108f);
    Fin[Edge]      =facing(Owner,{.54f,.52f,.455f},{.0065f,.007f,.006f},.246f,.74f);
    Fin[Mark]      =facing(Owner,{.76f,.348f,.038f},{.015f,.0063f,.002f},.515f,.098f);
    Fin[Glass]     =facing(Owner,{.075f,.142f,.124f},{.008f,.015f,.013f},.17f,.205f);
    Fin[Lamp]      =facing(Owner,{.77f,.73f,.524f},{1.4f,1.180f,.704f},.27f,.06f);
    Fin[Frost]     =facing(Owner,{.16f,.44f,.35f},{.102f,1.05f,.794f},.26f,.19f);
}

static void dressCabin(AActor& Owner,USceneComponent* Ship,UMaterialInterface** Fin){
    Metal Hold;
    livedCabin(Hold);
    Hold.mount(Owner,Ship,Ship,Fin,TEXT("KestrelHold"));
}

// origin at each rail's contact with an aligned saddle, local X outwards,
// local Z up. The moving flange is well outside the entire fork sweep.
// Inboard runner face X=54; guide rail at 60. Bottom rails Z=3.6.
void FitTrackTools(AActor& Owner,USceneComponent* Ship,TArray<TWeakObjectPtr<USceneComponent>>& Stages){
    if(Stages.Num())return;
    UMaterialInterface* Fin[Count]={};
    cabinStock(Owner,Fin);
    dressCabin(Owner,Ship,Fin);
    for(int k=0;k<5;++k){
        const bool Tier=k==2||k==4;
        const V3 Home(k==3?-580.:-380.,(k==1||k==4?1.:-1.)*(Tier?216.:222.),Tier?190.:30.);
        Metal Shoes,Sliders[2];
        for(int side=0;side<2;++side){
            const double sign=side?1.:-1.;
            const V3 X(sign,0,0),Y(0,sign,0),Z(0,0,1);
            // The upper shelf has its own extension. No hardware in the
            // entrance while the shelf is absent.
            if(Tier){
                Shoes.place(Home+X*60.,X,Y,Z);
                Shoes.pad(HardSteel,0,0,6.8,96.,-1.3,3.6,.8,.23);
            }
            for(double t:{-30.,30.}){
                auto& Ram=Sliders[side];
                const V3 P=Home+X*60.+Y*t+Z*3.6;
                Shoes.place(P,X,Y,Z);
                for(double e:{-1.,1.}){
                    Shoes.pad(HardSteel,e*1.86,0,1.3,11.,0.,1.05,.25,.13);
                    Shoes.pad(HardSteel,2.35,e*3.71,8.8,2.65,1.02,6.85,.68,.34,0,Edge);
                    Shoes.pad(Seal,3.3,e*3.71,3.,1.56,6.85,7.01,.43,.06);
                    Shoes.pad(Edge,3.3,e*3.71,1.38,1.34,7.01,7.16,.36,.05);
                    Shoes.pad(Seal,3.3,e*3.71,.86,.19,7.16,7.18,.055);
                }
                Shoes.pad(HardSteel,1.65,0,8.34,10.2,1.05,2.32,.57,.2);
                Shoes.pad(Primer,6.27,0,3.1,9.1,2.32,6.4,.71,.31);
                // Two stepped chromed lands and the scraper at the back of the slot.
                Shoes.pad(Seal,4.62,0,.38,4.76,2.62,5.86,.15,.054);
                Ram.place(P,X,Y,Z);
                Ram.pad(Edge,.16,0,8.93,3.77,2.74,5.72,.25,.19);
                Ram.pad(HardSteel,-4.205,0,2.36,4.73,1.26,7.35,.41,.272,0,Edge);
                Ram.pad(Seal,-5.69,0,.62,4.45,1.41,7.11,.154,.085);
                Ram.pad(Mark,-4.205,0,1.61,3.72,7.35,7.53,.22,.065);
                // Witness mark is revealed by travel, never by toggling.
                Ram.pad(Frost,.63,0,.46,3.17,5.72,5.76,.175);
                Shoes.pad(HardSteel,2.97,0,3.28,5.1,5.82,6.66,.57,.162);
            }
        }
        Stages.Add(Shoes.mount(Owner,Ship,Ship,Fin,TEXT("FreightRunner")));
        for(auto& Ram:Sliders)Stages.Add(Ram.mount(Owner,Ship,Ship,Fin,TEXT("FreightCam")));
    }
}
