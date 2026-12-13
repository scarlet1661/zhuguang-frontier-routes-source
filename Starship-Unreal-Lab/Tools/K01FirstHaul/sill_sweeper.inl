// A pair of staggered inspection stations above the signal lane.
        // Keep the lamps on the station itself. Their light travels across the
        // raised window post only as the ship actually changes attitude.
        if(i==(Side<0?6:8)){
            const double Mast=Side<0?779.:865.;
            DoubleWeb(HardSteel,x,395.,x,Mast,99,86,10,5);
            Contact(x,395.,x,Mast,110,91);
            DoubleWeb(Edge,x+219.,Top,x,Mast-50.,52,34,5,3);
            Contact(x+219.,Top,x,Mast-50.,52,34);
            const V3 Socket=P(x,Mast,-44.);
            const V3 Target(Side<0?9550.:10050.,0.,146.);
            auto Normal=(Target-Socket).GetSafeNormal();
            auto Over=(Normal^Z).GetSafeNormal();
            M.place(Socket,Over,Normal^Over,Normal);
            M.pad(HardSteel,0,0,227,146,-65.,18.,26,12);
            M.pad(Edge,0,0,203,121,15.,42.,20,7.);
            M.pad(Seal,0,0,183,104,41.,48.,13,3.);
            for(int f=-1;f<=1;f++){
                M.pad(Side<0?Frost:Lamp,53*f,0,45,79,47.,51.,6,1.5);
                M.pad(Edge,53*f,1.,45,6,50.,57.,1.7,.8);
            }
            M.pad(Primer,0,62.,218,13.,-34.,78.,6.,3.);
            M.place(P(x,0),X,Y,Z);
            M.pad(Edge,0,0,106,112,Mast-146.,Mast-89.,11,5);
            M.pad(Primer,0,0,78,88,Mast-101.,Mast-39.,9,4);
            M.pad(Mark,0,0,97,103,540.,577.,12,4);
            auto* Rake=NewObject<USpotLightComponent>(&Owner);
            Owner.AddInstanceComponent(Rake);
            Rake->SetupAttachment(Room);
            Rake->SetMobility(EComponentMobility::Movable);
            Rake->SetRelativeLocationAndRotation(Socket+Normal*59.,Normal.Rotation());
            Rake->SetUseInverseSquaredFalloff(true);
            Rake->SetIntensityUnits(ELightUnits::Candelas);
            Rake->SetIntensity(Side<0?1670.f:2410.f);
            Rake->SetLightColor(Side<0?FLinearColor(.66f,.862f,1.f):FLinearColor(1.f,.861f,.663f));
            Rake->SetSourceLength(134);
            Rake->SetSourceRadius(23);
            Rake->SetInnerConeAngle(7);
            Rake->SetOuterConeAngle(19);
            Rake->SetAttenuationRadius(Side<0?4680.f:5670.f);
            Rake->SetCastShadows(true);
            Rake->ComponentTags.Add(TEXT("FreightSweep"));
            Rake->RegisterComponent();
        }
