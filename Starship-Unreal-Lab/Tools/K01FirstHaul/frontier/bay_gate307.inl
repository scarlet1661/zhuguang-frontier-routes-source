        // Include fully hidden failed cuts as well as stale cached ones.
        // An invisible shell isn't a successful split either. Count only
        // the current contact, not a parked mesh previously in this slot.
        {
            WFData::List stops307,passing307;
            const auto plane307=FHaulLens252::Door();
            for(const auto& edge307:Mdl.Parts){
                auto* from307=edge307.Origin.Get();
                if(!FHaulLens252::Draws(from307)||!edge307.Copy||!Mdl.Live)continue;
                const UStaticMesh* shape307=edge307.Copy->GetStaticMesh();
                if(!shape307)continue;
                const auto pose307=edge307.Copy->GetComponentTransform();
                const FBox bounds307=shape307->GetBoundingBox().TransformBy(pose307);
                const int flag307=plane307.Test(bounds307);
                const auto name307=shape307->GetName();
                const bool hot307=edge307.Trimmed&&edge307.Trimmed->IsVisible();
                if(edge307.Copy->IsVisible()&&bounds307.Max.Y>320.001)
                    stops307.Add(MakeShared<FJsonValueString>(name307+TEXT(" exposed")));
                if(flag307==0&&edge307.Failed)
                    stops307.Add(MakeShared<FJsonValueString>(name307+TEXT(" CPU")));
                if(!name307.StartsWith(TEXT("SM_Insulated")))continue;
                double tip307=-1.e6;
                int tris307=0;
                if(hot307)for(int section307=0;section307<edge307.Trimmed->GetNumSections();++section307){
                    const auto* clip307=edge307.Trimmed->GetProcMeshSection(section307);
                    if(!clip307)continue;
                    tris307+=clip307->ProcIndexBuffer.Num()/3;
                    for(const auto& point307:clip307->ProcVertexBuffer)
                        tip307=FMath::Max(tip307,edge307.Trimmed->GetComponentTransform().TransformPosition(point307.Position).Y);
                }
                if(flag307==0||hot307)passing307.Add(MakeShared<FJsonValueArray>(WFData::Array({
                    name307,bool(shape307->bAllowCPUAccess),bounds307.Min.Y,bounds307.Max.Y,
                    flag307,hot307,edge307.Copy->IsVisible(),tris307,tip307,
                    hot307&&edge307.Trimmed->GetMaterial(0)==from307->GetMaterial(0)})));
            }
            Section->SetArrayField(TEXT("fail307"),stops307);
            Section->SetArrayField(TEXT("cuts307"),passing307);
        }
