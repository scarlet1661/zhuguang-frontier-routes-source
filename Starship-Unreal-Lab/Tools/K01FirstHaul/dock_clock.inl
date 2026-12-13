// The apron changes trade, not just paint. Retain the rail, swept
        // clearway and deck collision from the measured berth.
        Metal Workcell;
        Lockside bayFront(Workcell,s,zone);
        bayFront.equip();
        UMaterialInterface* Cell[Count];
        for(int k=0;k<Count;k++)Cell[k]=Pal[k];
        if(heat){
            Cell[Primer]=gloss({.263f,.284f,.277f},.42f,.26f,{.018f,.015f,.013f});
            Cell[Glass]=gloss({.098f,.152f,.181f},.225f,.27f,{.041f,.082f,.119f});
            Cell[Mark]=gloss({.826f,.294f,.039f},.414f,.311f,{.075f,.023f,.001f});
            Cell[Porcelain]=gloss({.739f,.664f,.488f},.456f,.081f,{.068f,.044f,.017f});
        }
        else if(bay){
            Cell[Porcelain]=gloss({.649f,.724f,.714f},.32f,.518f,{.093f,.159f,.186f});
            Cell[Edge]=gloss({.372f,.484f,.584f},.354f,.564f,{.013f,.044f,.065f});
            Cell[Mark]=gloss({.843f,.462f,.161f},.44f,.416f,{.133f,.061f,.009f});
        }else{
            // The port bank stays working. Only the starboard bank belongs
            // to house 3. It has no independent clock, stock or save state.
            auto* Herbs=gloss({.166f,.381f,.063f},.53f,.035f,{.074f,.151f,.008f});
            auto* Heads=gloss({.319f,.548f,.043f},.41f,.039f,{.172f,.262f,.011f});
            auto* Light=gloss({.736f,.83f,.698f},.52f,.079f,{1.52f,2.39f,.926f});
            if(s>0.){
                Owner.HouseGreens=Herbs;
                Owner.HouseTips=Heads;
                Owner.HouseBar=Light;
                Herbs->SetVectorParameterValue(TEXT("Emission"),FLinearColor::Black);
                Heads->SetVectorParameterValue(TEXT("Emission"),FLinearColor::Black);
                Light->SetVectorParameterValue(TEXT("Emission"),FLinearColor::Black);
            }
            Cell[Glass]=Herbs;
            Cell[Mark]=Heads;
            Cell[Frost]=Light;
        }
        auto* PlantRoom=Workcell.mount(Owner,Room,Room,Cell,TEXT("LocksideHall"));
        PlantRoom->SetCastShadow(true);
        // Each louvre well sits under the rolled header. Bounce down the
        // facing shell, and keep the light cone below the travelling way.
        for(int branch:{-1,1}){
            auto* Pool=NewObject<USpotLightComponent>(&Owner);
            Owner.AddInstanceComponent(Pool);
            Pool->SetMobility(EComponentMobility::Movable);
            Pool->SetupAttachment(Room);
            const V3 Point=bayFront.p(bayFront.Orgin+branch*2.036,3.024,9.915);
            const V3 AimCell=bayFront.p(bayFront.Orgin+branch*1.375,1.691,3.82);
            Pool->SetRelativeLocationAndRotation(Point*100.,(AimCell-Point).Rotation());
            Pool->SetIntensityUnits(ELightUnits::Candelas);
            Pool->SetLightColor(heat?FLinearColor(1.f,.623f,.288f):bay?
                    FLinearColor(.61f,.842f,1.f):FLinearColor(.886f,1.f,.728f));
            Pool->SetSourceRadius(29.f);
            Pool->SetSoftSourceRadius(39.f);
            Pool->SetSourceLength(91.f);
            Pool->SetIntensity(heat?609.f:bay?782.f:518.f);
            Pool->SetInnerConeAngle(12.f);Pool->SetOuterConeAngle(48.f);
            Pool->SetAttenuationRadius(1090.f);
            Pool->SetCastShadows(false);
            if(zone==2&&s>0.){
                Owner.HouseWorklights.Add(Pool);
                Pool->SetIntensity(0.f);
            }
            Pool->RegisterComponent();
        }
