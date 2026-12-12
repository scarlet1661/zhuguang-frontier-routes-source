"""Private host only. Keep the H18K and 1060 clients available as controls."""
def stage(here,source,cabin):
    def patch(path,*edits):
        text=path.read_text(encoding="utf8")
        for old,new in edits:
            if text.count(old)!=1:raise ValueError((path,old,text.count(old)))
            text=text.replace(old,new)
        path.write_text(text,encoding="utf8")
    patch(source/'WayfarerCabinPresentation.h',('    void ToggleWarmer();','''    void ToggleWarmer();
    void BindCabinKey(const FString& Id,UStaticMeshComponent* Component);
    FString KeyTarget(const FVector& Eye,const FVector& Aim,const AActor* Player) const;
    bool PressCabinKey(const FString& Id);
    void AdvanceCabinKeys(float Dt);
    int32 MessReadback() const;
    double KeyReadback(int32 I) const;
    TWeakObjectPtr<UStaticMeshComponent> CabinKeys[5];
    FVector KeyRest[5]{};
    float KeyAge[5]{1.f,1.f,1.f,1.f,1.f};
    TWeakObjectPtr<ULightComponent> ReadingSource;
    int32 ReadingLevel=4;
    float ReadingRated=0.f,ReadingGain=1.f;
    bool KeyFixture=false;'''))
    wheel='if(S(D,"name")==TEXT("WheelLight"))WheelLight=C;'
    patch(source/'WayfarerKestrelHelm.cpp',(wheel,wheel+'\n                BindCabinKey(S(D,"name"),C);'))
    before='// Shared by the local player and the isolated ray fixture.'
    seat='if(!MessFixture && !Game.Paused)AdvanceMessSeat(Delta);'
    patch(cabin,(before,(here/'local_keys1074.inl').read_text(encoding='utf8')+'\n'+before),
          (seat,seat+'\n    if(!KeyFixture && !Game.Paused)AdvanceCabinKeys(Delta);'))
    before='if(Cabin->MessGuest.IsValid())return TEXT("mess_rise");'
    patch(source/'WayfarerInteraction.cpp',(before,'''const FString Button=Cabin->KeyTarget(Eye,Forward,Player);
        if(!Button.IsEmpty())return Button;
        if(Cabin->MessGuest.IsValid()){
            if(!Cabin->MessLeaving && Cabin->MessTravel>=.999f && Cabin->WarmerAt(Eye,Forward,Player))return TEXT("mess_warmer");
            return TEXT("mess_rise");
        }'''))
    before='auto Id=InteractionTarget();if(Cabin&&(Id==TEXT("mess_sit")'
    patch(source/'WayfarerGameRuntime.cpp',(before,'auto Id=InteractionTarget();if(Cabin&&Cabin->PressCabinKey(Id))return;if(Cabin&&(Id==TEXT("mess_sit")'))
    patch(source/'WayfarerClientHUD.cpp',('if(Id==TEXT("mess_warmer"))return FString();','''if(Id==TEXT("mess_warmer"))return TEXT("E 切换保温");
        if(Id==TEXT("RouteMinus"))return TEXT("E 调暗航程屏");
        if(Id==TEXT("RoutePlus"))return TEXT("E 调亮航程屏");
        if(Id==TEXT("RoutePage"))return TEXT("E 切换航程页");
        if(Id==TEXT("BerthMinus"))return TEXT("E 调暗床头灯");
        if(Id==TEXT("BerthPlus"))return TEXT("E 调亮床头灯");'''))
    tail='        Samples.Add(V(SampleObj).Data);'
    before='    Pilot.Camera->SetWorldLocationAndRotation(E,(T-E).Rotation());'
    patch(source/'HelmInstallAudit.inl',
        ('const FVector Lens(100,-140,254.06);','const FVector Lens=S(D,"opticsLamp")==TEXT("bed")?FVector(113.65,-293.,127.):FVector(100,-140,254.06);'),
        (before,(here/'test_keys1074.inl').read_text(encoding='utf8')+'\n'+before),
        (tail,'''        if(D->HasField(TEXT("probeKey"))){
            auto& Deck=*R.Cabin;
            SampleObj->SetNumberField(TEXT("display"),Deck.MessReadback());
            SampleObj->SetNumberField(TEXT("readingStep"),Deck.ReadingLevel);
            SampleObj->SetNumberField(TEXT("gain"),Deck.ReadingGain);
            SampleObj->SetNumberField(TEXT("cd"),Deck.ReadingSource.IsValid()?Deck.ReadingSource->Intensity:-1.);
            SampleObj->SetNumberField(TEXT("keyMm"),Deck.KeyReadback(I(D,"probeKey")));
            SampleObj->SetStringField(TEXT("aimAt"),R.InteractionTarget());
            SampleObj->SetBoolField(TEXT("warmEnabled"),Deck.IsWarmerOn());
            SampleObj->SetBoolField(TEXT("inSeat"),Deck.MessGuest.IsValid());
        }
'''+tail))
