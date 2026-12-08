    {
        auto Gun=Seed;const auto Legacy=Json(WFFreightPursuit::Record(Gun));FState Reloaded;
        Check(TEXT("old pursuit loads without enabling a weapon or rewriting"),WFFreightPursuit::Restore(Parse(Legacy),Reloaded)&&!Reloaded.DefenseReady&&I(WFFreightPursuit::Record(Reloaded),"rules")==1&&!Has(WFFreightPursuit::Record(Reloaded),"gun")&&Reloaded.Anchor.Equals(Gun.Anchor,.0001)&&Reloaded.Basis.AngularDistance(Gun.Basis)<1e-7);
        Check(TEXT("self defense authorizes three shots without immediate ammo debit"),WFFreightPursuit::RequestDefense(Gun,true)&&Gun.Run.Gun.Ammo==18&&Gun.BurstEnd==3&&Gun.Run.Gun.Fired==0);
        bool OK=true;for(int J=0;J<1000&&Gun.Run.Gun.Fired==0;++J)OK&=WFFreightPursuit::Advance(Gun,.02);
        if(!Check(TEXT("existing turret aim and ballistic integration actually fire"),OK&&Gun.Run.Gun.Fired>0&&!Gun.Run.Gun.Rounds.IsEmpty()))return Finish();
        FFileHelper::SaveStringToFile(Json(WFFreightPursuit::Record(Gun)),*(Out/TEXT("gun-mid.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
        auto Stop=Gun;Check(TEXT("cease preserves already airborne rounds and spent ammunition"),WFFreightPursuit::RequestDefense(Stop,false)&&Stop.Run.Gun.Rounds.Num()==Gun.Run.Gun.Rounds.Num()&&Stop.Run.Gun.Fired==Gun.Run.Gun.Fired);
        const auto Frozen=Json(WFFreightPursuit::Record(Gun));for(int J=0;J<20;++J)OK&=WFFreightPursuit::Advance(Gun,.1,{},0,true,true);
        Check(TEXT("hold freezes turret ammunition projectiles and evasion"),OK&&Json(WFFreightPursuit::Record(Gun))==Frozen);
        auto Invalid=Parse(Frozen);Set(M(Invalid,"gun"),"ammo",18);Check(TEXT("corrupted ammo conservation is rejected"),!WFFreightPursuit::Restore(Invalid,Reloaded));
        Invalid=Parse(Frozen);Set(M(Invalid,"gun"),"burstEnd",18);Check(TEXT("forged unlimited burst is rejected"),!WFFreightPursuit::Restore(Invalid,Reloaded));
        const auto Start=Gun;auto NoFire=Seed;
        for(int J=0;J<700;++J)OK&=WFFreightPursuit::Advance(Gun,.02);
        for(int J=0;J<FMath::RoundToInt(Gun.Elapsed/.02);++J)WFFreightPursuit::Advance(NoFire,.02);
        Check(TEXT("one burst stops at three and cannot auto-win"),OK&&Gun.Run.Gun.Fired==3&&Gun.Run.Gun.Ammo==15&&!Gun.Run.Gun.Authorized&&Gun.Run.Result==WFPursuit::EResult::Pursuing);
        Check(TEXT("actual incoming own round forces enemy off its pursuit track"),Gun.Run.Gun.Breaks>0&&FVector::Dist(Gun.Run.Raider.Position,NoFire.Run.Raider.Position)>100.);
        Set(Stats,"defense",Make({{"seconds",Gun.Elapsed},{"fired",Gun.Run.Gun.Fired},{"hits",Gun.Run.Gun.Hits},{"evasions",Gun.Run.Gun.Breaks},
            {"enemyDisplacement",FVector::Dist(Gun.Run.Raider.Position,NoFire.Run.Raider.Position)},{"rangeWithDefense",WFPursuit::Separation(Gun.Run)},{"rangeWithoutDefense",WFPursuit::Separation(NoFire.Run)}}));
        FFileHelper::SaveStringToFile(Json(WFFreightPursuit::Record(Gun)),*(Out/TEXT("gun-end.json")),FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    }
