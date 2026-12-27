        // Observation twin only. Read the actual static-mesh transforms as
        // well as the packing plan. A plan alone cannot detect a shifted mesh.
        {
            const auto& Real306=Mdl.Subject->Model;
            const auto& View306=Mdl.Live||!Mdl.Pattern.IsValid()?Real306:Mdl.Pattern->Model;
            WFData::List AddressRows306,LotRows306,PressRows306;
            for(const auto& a306:Mdl.Addresses306){
                const int j306=a306.Slot;
                if(!Real306.Homes.IsValidIndex(j306)||!View306.Visible.IsValidIndex(j306))continue;
                const auto h306=FHaulLens252::ShipCm(Real306.Homes[j306]);
                const auto& visible306=View306.Visible[j306];
                AddressRows306.Add(MakeShared<FJsonValueArray>(WFData::Array({j306+1,a306.Capacity,a306.Delta,a306.Upper,
                    h306.X,h306.Y,h306.Z,Real306.BayUnitsOnBoard(j306),View306.BayUnitsOnBoard(j306),Real306.BayMoving(j306)})));
                if(View306.BayUnitsOnBoard(j306))for(const auto& part306:visible306.Cases){
                    const auto pos306=h306+FHaulLens252::ShipCm(part306.Position);
                    LotRows306.Add(MakeShared<FJsonValueArray>(WFData::Array({j306+1,part306.Units,part306.Code,part306.Kind,part306.Role,
                        part306.Good,part306.ContentGood,pos306.X,pos306.Y,pos306.Z})));
                }
            }
            auto shell306=[&](int layer306,UStaticMeshComponent* mesh306,const FTransform& local306){
                if(!mesh306||!mesh306->GetStaticMesh())return;
                const auto& meshName306=mesh306->GetStaticMesh()->GetName();
                if(!meshName306.StartsWith(TEXT("SM_Insulated")))return;
                const auto p306=local306.GetLocation(),s306=local306.GetScale3D();
                const auto q306=local306.GetRotation();
                auto* dye306=Cast<UMaterialInstanceDynamic>(mesh306->GetMaterial(0));
                const auto c306=dye306?dye306->K2_GetVectorParameterValue(TEXT("Mould")):FLinearColor::Black;
                PressRows306.Add(MakeShared<FJsonValueArray>(WFData::Array({layer306,meshName306,p306.X,p306.Y,p306.Z,
                    q306.X,q306.Y,q306.Z,q306.W,s306.X,s306.Y,s306.Z,double(c306.R),double(c306.G),double(c306.B)})));
            };
            auto read306=[&](int kind306,AWayfarerCargoPresentation* actor306){
                TInlineComponentArray<UStaticMeshComponent*> all306(actor306);
                for(auto* m306:all306)if(FHaulLens252::Draws(m306))
                    shell306(kind306,m306,m306->GetComponentTransform().GetRelativeTransform(actor306->GetActorTransform()));
            };
            read306(0,Mdl.Subject.Get());
            if(!Mdl.Live&&Mdl.Pattern.IsValid())read306(1,Mdl.Pattern.Get());
            for(const auto& v306:Mdl.Parts)if(v306.Copy&&v306.Copy->IsVisible())
                shell306(2,v306.Copy,v306.Copy->GetComponentTransform());
            Section->SetArrayField(TEXT("slots306"),AddressRows306);
            Section->SetArrayField(TEXT("cases306"),LotRows306);
            Section->SetArrayField(TEXT("skins306"),PressRows306);
        }
