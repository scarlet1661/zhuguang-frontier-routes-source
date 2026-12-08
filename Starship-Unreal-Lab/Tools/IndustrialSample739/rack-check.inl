  if(!Check(TEXT("industrial stock assembly plus the single optional rack visible"),
      Root && I(Inside,"visible")==33 && I(Inside,"contacts")==36))return End(false);
  TArray<UStaticMeshComponent*> Mounted;
  R.Stations->GetComponents(Mounted);
  for (auto C:Mounted)
  {
      if (!C || !C->ComponentTags.Contains(FName(TEXT("industrial_exchange/interior/s01")))) continue;
      if (!Check(TEXT("only one industrial sample cassette rack"),SampleRack==nullptr))return End(false);
      SampleRack=C;
  }
  if (!Check(TEXT("original station mount, mesh and both installed materials"),
      SampleRack && SampleRack->GetStaticMesh() && SampleRack->IsVisible() &&
      SampleRack->GetStaticMesh()->GetName()==TEXT("SM_W06I_SampleCassetteRack") &&
      SampleRack->GetRelativeLocation().Equals(FVector(-316,11200,-40),.02) &&
      SampleRack->GetMaterial(0) && SampleRack->GetMaterial(0)->GetName()==TEXT("MI_W06_Industrial_Frame") &&
      SampleRack->GetMaterial(1) && SampleRack->GetMaterial(1)->GetName()==TEXT("MI_mat_0003") &&
      SampleRack->GetCollisionEnabled()==ECollisionEnabled::NoCollision &&
      !SampleRack->GetGenerateOverlapEvents())) return End(false);
  FVector TradePoint, TradeNormal;
  if (!Check(TEXT("original trade point reachable from the counter eye"),
      R.Stations->StationServicePoint(TEXT("station_trade"),TradePoint,TradeNormal) &&
      R.Stations->StationServiceReach(TEXT("station_trade"),
          SampleRack->GetAttachParent()->GetComponentTransform().TransformPosition(FVector(-316,10710,5)))))return End(false);
