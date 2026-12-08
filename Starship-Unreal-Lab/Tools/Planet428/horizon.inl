    const auto Before=Json(F.D());const int Writes=F.Writes;
    const auto IVS=UWorld::InitializationValues().AllowAudioPlayback(false).RequiresHitProxies(false).CreatePhysicsScene(true).CreateNavigation(false).CreateAISystem(false).ShouldSimulatePhysics(false).SetTransactional(false);
    auto World=UWorld::CreateWorld(EWorldType::Game,false,FName(TEXT("Planet428Horizon")),nullptr,true,ERHIFeatureLevel::Num,&IVS);
    if(!Check(TEXT("isolated horizon world"),World!=nullptr))return Finish();
    auto Terrain=World->SpawnActor<AWayfarerPlanetTerrain>();
    const auto* Anchor=WFStellar::Find(TEXT("agri_surface"));
    WFFlightSpace::FSnapshot Space;Space.Valid=true;Space.Frozen=false;Space.FrameId=Anchor->Id;
    bool Covered=true,Budget=true,Depth=true,Atlases=true,PlanetExact=true,Unloaded=true,FrontFaces=true;List Samples;
    for(const auto& Body:WFPlanetSurface::Bodies())for(double Height:TArray<double>{2.,2000.,60000.,180000.,399000.}){
        const auto Up=(WFStellar::Find(Body.Id==TEXT("agri_world")?TEXT("agri_surface"):TEXT("mine_surface"))->Frame.Origin-Body.Center).GetSafeNormal();
        Space.ShipSystemMetres=Body.Center+Up*(Body.RadiusMetres+WFPlanetSurface::TerrainDatumMetres+Height);
        Terrain->Apply(Space,FQuat::Identity,-1.65);auto D=Terrain->Inspect();
        TArray<UProceduralMeshComponent*> Meshes;Terrain->GetComponents(Meshes);
        FrontFaces&=Meshes.Num()==1&&Meshes[0]->GetProcMeshSection(0)!=nullptr;
        if(Meshes.Num()==1)if(auto Section=Meshes[0]->GetProcMeshSection(0)){
            const auto& V=Section->ProcVertexBuffer;const auto& T=Section->ProcIndexBuffer;
            for(int32 I=0;I<T.Num();I+=3){const auto& A=V[T[I]];const auto& B=V[T[I+1]];const auto& C=V[T[I+2]];
                FrontFaces&=(B.Position-A.Position).Cross(C.Position-A.Position).Dot(A.Normal+B.Normal+C.Normal)<0.;}
        }
        const double Horizon=(Body.RadiusMetres+WFPlanetSurface::TerrainDatumMetres)*FMath::Acos((Body.RadiusMetres+WFPlanetSurface::TerrainDatumMetres)/(Body.RadiusMetres+WFPlanetSurface::TerrainDatumMetres+Height+100.));
        Covered&=B(D,"visible")&&N(D,"radiusMetres")>Horizon+10000.;
        Budget&=I(D,"triangles")<55000&&I(D,"vertices")<28000;
        Depth&=Terrain->BackgroundDepthCm()>(Height+N(D,"radiusMetres"))*100.;
        Atlases&=B(D,"materialReady")&&Terrain->RenderedBody()==Body.Id;
        const auto P=WFWorldReference::Read(Space,FQuat::Identity,FVector3d::ZeroVector,true);
        const int Index=Body.Id==TEXT("agri_world")?0:1;double HitDistance=0;
        PlanetExact&=P.Valid&&WFWorldReference::Hit(P,P.Bodies[Index].Direction,&HitDistance)==Index&&FMath::Abs(HitDistance-Height)<.002;
        Samples.Add(V(D).Data);
        Space.ShipSystemMetres=Body.Center+Up*(Body.RadiusMetres+WFPlanetSurface::TerrainDatumMetres+401000.);
        Terrain->Apply(Space,FQuat::Identity,-1.65);D=Terrain->Inspect();
        Unloaded&=!B(D,"visible")&&!B(D,"walkCollisionReady")&&Terrain->RenderedBody().IsEmpty()&&Terrain->BackgroundDepthCm()==10000000.;
    }
    Check(TEXT("real-depth patch extends past the physical horizon at ground, atmosphere and low orbit"),Covered);
    Check(TEXT("fixed bounded mesh budget at all sampled altitudes"),Budget);
    Check(TEXT("background stars and far bodies stay behind the depth-writing cap"),Depth);
    Check(TEXT("frozen global albedo material is present for both bodies"),Atlases);
    Check(TEXT("single-sided Unreal clockwise triangles face outward after basis reflection"),FrontFaces);
    Check(TEXT("far sphere and near ground use one physical radius datum"),PlanetExact);
    Check(TEXT("far handoff disables local mesh and collision together"),Unloaded);
    bool ColonyLayers=true;List Foundations;
    for(const auto& C:WFPlanetSurface::Colonies()){
        const auto& Body=*WFPlanetSurface::Find(C.Body);double Highest=-1.e9;
        // Existing VistaGround is a +/-2500m square, top -2.085/-2.075m.
        // Include its corners and representative yard floor, not only the pad.
        for(double X:TArray<double>{-2500.,0.,2500.})for(double Z:TArray<double>{-2500.,0.,2500.}){
            const auto S=WFPlanetSurface::Sample(Body,C.Frame.ToSystem(FVector3d(X,10.,Z)));
            const double Y=C.Frame.ToLocal(S.Point).Y;Highest=FMath::Max(Highest,Y);
            ColonyLayers&=S.Valid&&Y< -2.405;
        }
        Foundations.Add(V(Make({{"port",C.Port},{"highestFoundationMetres",Highest},{"yardLowestMetres",-2.305}})).Data);
    }
    Check(TEXT("planet support stays beneath existing authored colony ground and yard layers"),ColonyLayers);
    Set(Stats,"colonyFoundations",Foundations);
    Space.ShipSystemMetres=Anchor->Frame.Origin;Terrain->Apply(Space,FQuat::Identity,-1.65);
    const int Builds=I(Terrain->Inspect(),"rebuilds");
    Space.ShipSystemMetres=Anchor->Frame.ToSystem(FVector3d(100,100,0));Terrain->Apply(Space,FQuat::Identity,-1.65);
    Check(TEXT("small lateral/vertical movement reuses the topology and material"),I(Terrain->Inspect(),"rebuilds")==Builds);
    bool Contacts=true;int ContactCount=0;List ContactSamples;
    for(const auto& Body:WFPlanetSurface::Bodies())for(auto U:TArray<FVector3d>{{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}}){
        Space.ShipSystemMetres=Body.Center+U*(Body.RadiusMetres+WFPlanetSurface::TerrainDatumMetres+100.);
        const FQuat Q=FRotator(17,31,-9).Quaternion();Terrain->Apply(Space,Q,-1.65);
        const auto Ground=WFPlanetSurface::Sample(Body,Space.ShipSystemMetres);
        const FVector Down=WFPlanetSurface::ToShipCm(Anchor->Frame,Q,Space.ShipSystemMetres,Ground.Point).GetSafeNormal();
        FHitResult Hit;FCollisionQueryParams Params(SCENE_QUERY_STAT(PlanetHorizon428),true);
        const bool Did=World->LineTraceSingleByChannel(Hit,FVector::ZeroVector,Down*10200.,ECC_Visibility,Params);
        // One axial sample coincides with the colony foundation. Its actual
        // height is deliberately below the global datum to retain author art.
        const double ExpectedCm=(Ground.Point-Space.ShipSystemMetres).Size()*100.;
        const bool OK=Did&&FMath::Abs(Hit.Distance-ExpectedCm)<2.&&Hit.ImpactNormal.Dot(-Down)>.999;
        ContactSamples.Add(V(Make({{"body",Body.Id},{"expectedCm",ExpectedCm},{"actualCm",Hit.Distance},{"passed",OK}})).Data);
        Contacts&=OK;++ContactCount;
    }
    Check(TEXT("native walkable contact exists away from colonies including poles and antipodes"),Contacts&&ContactCount==12);
    auto P=WFWorldReference::Read(Space,FQuat::Identity,FVector3d::ZeroVector,true);
    const auto Ray=P.Bodies[1].Direction;P.Bodies[1].Visible=false;
    Check(TEXT("hidden analytic body relinquishes ray ownership to the physical cap"),WFWorldReference::Hit(P,Ray)!=1);
    Terrain->Destroy();World->DestroyWorld(false);
    Check(TEXT("presentation and native contact never write synthetic campaign"),Before==Json(F.D())&&Writes==F.Writes);
    Set(Stats,"samples",Samples);Set(Stats,"globalContactSamples",ContactCount);Set(Stats,"contactSamples",ContactSamples);
    return Finish();
