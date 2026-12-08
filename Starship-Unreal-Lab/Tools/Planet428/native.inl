    const auto StateBefore=Json(F.D());const int WritesBefore=F.Writes;
    FString Error;Check(TEXT("legacy locations and all signed route endpoints remain valid"),WFStellar::Validate(Error));
    const auto* Green=WFPlanetSurface::Find(TEXT("agri_world"));const auto* Moon=WFPlanetSurface::Find(TEXT("mining_moon"));
    if(!Check(TEXT("full scale bodies reuse six thousand and eighteen hundred kilometre radii"),Green&&Moon&&Green->RadiusMetres==6000000.&&Moon->RadiusMetres==1800000.))return Finish();
    bool Ground=true,Frames=true,Precise=true;double MaxRoundtrip=0;List Colonies;
    for(const auto& C:WFPlanetSurface::Colonies()){
        auto* Body=WFPlanetSurface::Find(C.Body);const auto S=WFPlanetSurface::Sample(*Body,C.Frame.Origin);
        const auto Local=C.Frame.ToLocal(S.Point);
        Ground&=S.Valid&&FMath::Abs(Local.Y+1.9)<.0001&&FMath::Abs(Local.X)<.0001&&FMath::Abs(Local.Z)<.0001;
        Frames&=FMath::Abs((C.Frame.Origin-Body->Center).GetSafeNormal().Dot(C.Frame.Up)-1.)<1e-9;
        auto Point=C.Frame.ToSystem(FVector3d(.0123,.0245,-.0678));auto Back=C.Frame.ToLocal(Point);
        MaxRoundtrip=FMath::Max(MaxRoundtrip,(Back-FVector3d(.0123,.0245,-.0678)).Size());
        Precise&=MaxRoundtrip<.00002;
        Colonies.Add(V(Make({{"port",C.Port},{"body",C.Body},{"surfaceBelowShipM",S.AltitudeMetres},{"referenceElevationM",(C.Frame.Origin-Body->Center).Size()-Body->RadiusMetres}})).Data);
    }
    Check(TEXT("both colonies have radial up and tangent ground 25cm beneath authored pad"),Ground&&Frames);
    Check(TEXT("centimetre detail survives system to local roundtrip at astronomical coordinates"),Precise);
    bool Anywhere=true;for(const auto* B:{Green,Moon})for(const auto& U:{FVector3d(1,0,0),FVector3d(-1,0,0),FVector3d(0,-1,0),FVector3d(0,0,1),FVector3d(0,0,-1)}){
        auto S=WFPlanetSurface::Sample(*B,B->Center+U*(B->RadiusMetres+1998.1));
        Anywhere&=S.Valid&&FMath::Abs(S.AltitudeMetres-1000.)<.0001&&FMath::Abs((S.Point-B->Center).Size()-B->RadiusMetres-998.1)<.0001;
    }
    Check(TEXT("entire surface including antipodes and poles has real-scale ground, not only port planes"),Anywhere);
    bool Orbits=true;List OrbitRows;
    for(const auto& O:WFPlanetSurface::StationOrbits()){
        Orbits&=FVector3d::Distance(WFPlanetSurface::OrbitAt(O,0),WFStellar::Find(O.Port)->Frame.Origin)<.0001&&O.RadiusMetres>O.ParentRadiusMetres;
        for(double T:TArray<double>{0.,.5*UE_DOUBLE_PI,UE_DOUBLE_PI,1.5*UE_DOUBLE_PI,2.*UE_DOUBLE_PI})Orbits&=FMath::Abs((WFPlanetSurface::OrbitAt(O,T)-O.ParentCenter).Size()-O.RadiusMetres)<.0001;
        OrbitRows.Add(V(Make({{"port",O.Port},{"parent",O.Parent},{"orbitalRadiusM",O.RadiusMetres},{"heightM",O.RadiusMetres-O.ParentRadiusMetres},{"movingInProduction",false}})).Data);
    }
    Check(TEXT("station orbital anchors preserve the exact production epoch and constant orbital radius"),Orbits&&OrbitRows.Num()==5);
    const auto& L=*WFStellar::Find(TEXT("agri_surface"));const auto Patch=WFPlanetSurface::BuildPatch(*Green,L.Frame.Origin);
    bool Geometry=Patch.Valid,FiniteMesh=true,Winding=true;TMap<uint64,int> Edges;double MaxRadiusError=0;
    for(const auto& V0:Patch.VerticesMetres){auto P0=Patch.Anchor.ToSystem(V0);auto S=WFPlanetSurface::Sample(*Green,P0);FiniteMesh&=!V0.ContainsNaN()&&S.Valid;MaxRadiusError=FMath::Max(MaxRadiusError,FMath::Abs(S.AltitudeMetres));}
    for(int I=0;I<Patch.Triangles.Num();I+=3){const auto A=Patch.Triangles[I],B=Patch.Triangles[I+1],C=Patch.Triangles[I+2];
        auto N=(Patch.VerticesMetres[B]-Patch.VerticesMetres[A]).Cross(Patch.VerticesMetres[C]-Patch.VerticesMetres[A]);
        Winding&=N.SizeSquared()>1e-9&&N.Dot(Patch.Normals[A])>0;
        for(auto E:TArray<FIntPoint>{{A,B},{B,C},{C,A}}){uint64 K=(uint64(FMath::Min(E.X,E.Y))<<32)|uint32(FMath::Max(E.X,E.Y));Edges.FindOrAdd(K)++;}
    }
    int Borders=0;bool Manifold=true;for(const auto& E:Edges){Borders+=E.Value==1;Manifold&=E.Value==1||E.Value==2;}
    Check(TEXT("bounded near mesh has outward winding, no internal open seams and only outer boundary"),Geometry&&FiniteMesh&&Winding&&Manifold&&Borders==128&&MaxRadiusError<.0001);
    const auto Edge=Patch.Anchor.ToSystem(Patch.VerticesMetres.Last());auto LocalEdge=L.Frame.ToLocal(Edge);
    Check(TEXT("surface drops with true curvature at 64km instead of continuing as a flat world"),LocalEdge.Y< -330.&&LocalEdge.Y> -350.);
    Check(TEXT("solid guard blocks a through-planet segment while preserving clear orbital travel"),!WFPlanetSurface::ClearSegment(Green->Center+FVector3d(7000000,0,0),Green->Center-FVector3d(7000000,0,0),20)&&WFPlanetSurface::ClearSegment(Green->Center+FVector3d(7000000,0,0),Green->Center+FVector3d(7000000,1000,0),20));
    Check(TEXT("invalid input fails closed and cannot allocate unbounded mesh"),!WFPlanetSurface::Sample(*Green,Green->Center).Valid&&!WFPlanetSurface::BuildPatch(*Green,L.Frame.Origin,1e12).Valid&&!WFPlanetSurface::ClearSegment(L.Frame.Origin,L.Frame.Origin,-1));
    const auto IVS=UWorld::InitializationValues().AllowAudioPlayback(false).RequiresHitProxies(false).CreatePhysicsScene(true).CreateNavigation(false).CreateAISystem(false).ShouldSimulatePhysics(false).SetTransactional(false);
    auto World=UWorld::CreateWorld(EWorldType::Game,false,FName(TEXT("Planet428Physics")),nullptr,true,ERHIFeatureLevel::Num,&IVS);
    if(!Check(TEXT("isolated native physics world created"),World!=nullptr))return Finish();
    auto Terrain=World->SpawnActor<AWayfarerPlanetTerrain>();
    WFFlightSpace::FSnapshot Space;Space.Valid=true;Space.Frozen=false;Space.FrameId=L.Id;Space.LocalContext=L.Id;Space.ShipSystemMetres=L.Frame.Origin;
    Terrain->Apply(Space,FQuat::Identity,-1.65);
    FHitResult Hit;FCollisionQueryParams Query(SCENE_QUERY_STAT(Planet428),true);
    bool HitGround=World->LineTraceSingleByChannel(Hit,FVector(1000,1000,1000),FVector(1000,1000,-1000),ECC_Visibility,Query);
    Check(TEXT("actual procedural surface has native blocking contact under colony, not a background-only sphere"),B(Terrain->Inspect(),"walkCollisionReady")&&HitGround&&FMath::Abs(Hit.ImpactPoint.Z+190.)<.1&&Hit.ImpactNormal.Z>.999);
    const int Rebuilds=I(Terrain->Inspect(),"rebuilds");Space.ShipSystemMetres=L.Frame.ToSystem(FVector3d(100,0,0));Terrain->Apply(Space,FQuat::Identity,-1.65);
    Check(TEXT("ordinary movement transforms existing near surface without rebuilding triangles"),I(Terrain->Inspect(),"rebuilds")==Rebuilds);
    Space.ShipSystemMetres=L.Frame.ToSystem(FVector3d(0,100000,0));Terrain->Apply(Space,FQuat::Identity,-1.65);
    Check(TEXT("orbital departure removes local contact and near surface visibility"),!B(Terrain->Inspect(),"walkCollisionReady")&&!B(Terrain->Inspect(),"visible"));
    Terrain->Destroy();World->DestroyWorld(false);
    Check(TEXT("terrain and orbital queries do not migrate or modify synthetic save"),F.Writes==WritesBefore&&Json(F.D())==StateBefore);
    Set(Stats,"colonies",Colonies);Set(Stats,"orbits",OrbitRows);Set(Stats,"maxLocalRoundtripErrorM",MaxRoundtrip);Set(Stats,"triangles",Patch.Triangles.Num()/3);Set(Stats,"vertices",Patch.VerticesMetres.Num());Set(Stats,"maxGroundErrorM",MaxRadiusError);
    return Finish();
