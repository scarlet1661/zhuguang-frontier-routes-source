if(Name==TEXT("ground.png")){
                        const auto FindMesh=[&](const TCHAR* Id){
                            auto** P=Primitives.FindByPredicate([&](UPrimitiveComponent* C){return C->GetFName()==Id;});
                            return P?Cast<UProceduralMeshComponent>(*P):nullptr;
                        };
                        auto* Upper=FindMesh(TEXT("FreightUpperDustWiper"));
                        auto* LowerLip=FindMesh(TEXT("FreightLowerDustWiper"));
                        auto* Leaf=Cast<UProceduralMeshComponent>(Bridge);
                        auto* Pin=FindMesh(TEXT("K01DockBridgePins"));
                        if(!Need(Upper&&LowerLip&&Leaf&&Pin,TEXT("installed dust wipers and hinged bridge")))return Result(false);
                        auto Profiles=[&](UProceduralMeshComponent* Comp){
                            List Sections;
                            for(int S=0;S<Comp->GetNumSections();++S){
                                List Vertices;
                                for(const auto& Vtx:Comp->GetProcMeshSection(S)->ProcVertexBuffer){
                                    const FVector Pos=Vtx.Position;
                                    Vertices.Add(V(Make({{"x",Pos.X},{"y",Pos.Y},{"z",Pos.Z}})).Data);
                                }
                                Sections.Add(V(Vertices).Data);
                            }
                            return Sections;
                        };
                        auto Basis=[](USceneComponent* C){
                            const auto F=C->GetRelativeTransform();const auto Y=F.TransformVectorNoScale(FVector::RightVector);
                            return Make({{"y",F.GetLocation().Y},{"z",F.GetLocation().Z},{"cos",Y.Y},{"sin",Y.Z}});
                        };
                        List Samples;
                        for(int I=0;I<=400;++I){
                            R.Ship->SetLift((-133.5f-30.f*I/400.f)/100.f,0.f);
                            Samples.Add(V(Make({{"d",I/400.},{"leaf",Basis(Leaf)},{"top",Basis(Upper)},{"bottom",Basis(LowerLip)},{"pin",Basis(Pin)}})).Data);
                        }
                        R.Ship->SetLift(-1.635f,0.f);
                        Metrics.Add(V(Make({{"sealSweep",Samples},{"leafGeometry",Profiles(Leaf)},
                            {"upperGeometry",Profiles(Upper)},{"lowerGeometry",Profiles(LowerLip)},{"pinsGeometry",Profiles(Pin)}})).Data);
                    }

