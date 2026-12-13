        // Static ink, shared only when face layout, localized caption and unit count agree.
        // The plate dimensions are defined by GP002; the text stays 1 mm off that plane.
        if(!FSlateApplication::IsInitialized()||!FApp::CanEverRender())continue;
        const FString Print=FString::Printf(TEXT("%s:%d:%s"),*Key,Label.Units,*Label.Name);
        auto* Ink=Printed.FindRef(Print).Get();
        if(!Ink){
            const bool Side=Mount.Layout==TEXT("P2");
            FSlateFontInfo Title(Font,Side?42:50),Count(Font,Side?32:38);
            Title.TypefaceFontName=Count.TypefaceFontName=TEXT("Medium");
            const auto TextBlock=SNew(SVerticalBox)
                +SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Font(Title).Text(FText::FromString(Label.Name))
                    .ColorAndOpacity(FLinearColor(.76,.85,.82,1)).Justification(Side?ETextJustify::Left:ETextJustify::Center)]
                +SVerticalBox::Slot().AutoHeight()[SNew(STextBlock).Font(Count)
                    .Text(FText::FromString(FString::Printf(TEXT("%d U"),Label.Units)))
                    .ColorAndOpacity(FLinearColor(.76,.85,.82,1)).Justification(Side?ETextJustify::Left:ETextJustify::Center)];
            auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Engine/EngineMaterials/Widget3DPassThrough_Masked_OneSided.Widget3DPassThrough_Masked_OneSided"));
            if(!Base)continue;
            auto* Press=new FWidgetRenderer(false,true);
            auto* LabelMap=Press->DrawWidget(TextBlock,FVector2D(FMath::RoundToInt(Size.X*16),FMath::RoundToInt(Size.Y*16)));
            BeginCleanup(Press);
            if(!LabelMap)continue;
            Ink=UMaterialInstanceDynamic::Create(Base,Owner);
            Ink->SetTextureParameterValue(TEXT("SlateUI"),LabelMap);
            Ink->SetVectorParameterValue(TEXT("TintColorAndOpacity"),FLinearColor::White);
            Ink->SetVectorParameterValue(TEXT("BackColor"),FLinearColor::Transparent);
            Ink->SetScalarParameterValue(TEXT("OpacityFromTexture"),1.f);
            Printed.Add(Print,Ink);
        }
        auto* Paper=NewObject<UStaticMeshComponent>(Owner);
        Owner->AddInstanceComponent(Paper);
        Paper->SetMobility(EComponentMobility::Movable);Paper->SetupAttachment(Parent);
        Paper->SetRelativeLocation(Mount.Point(Center.X,Center.Y,true));
        Paper->SetRelativeRotation(FRotator(0,Mount.Yaw,0));
        Paper->SetRelativeScale3D(FVector(1.,Size.X/Mount.Size.X,Size.Y/Mount.Size.Y));
        Paper->SetStaticMesh(Mesh);Paper->SetMaterial(0,Ink);
        Paper->SetCollisionEnabled(ECollisionEnabled::NoCollision);Paper->SetGenerateOverlapEvents(false);
        Paper->SetCastShadow(false);Paper->SetCanEverAffectNavigation(false);
        Paper->ComponentTags={TEXT("CargoLabelText"),FName(Key)};
        Paper->RegisterComponent();
