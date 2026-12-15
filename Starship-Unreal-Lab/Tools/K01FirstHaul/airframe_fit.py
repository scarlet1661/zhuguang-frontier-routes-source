"""Prepare only the isolated product selection. Keep the 86A source pack immutable."""
def apply(read,write,unit,patch,version):
    f='WayfarerKestrelHelm.cpp'
    s=read(f)
    # H24 added folded profiles around the sliding airlock after the airframe
    # had been rebuilt flush. Replace those three sheets, preserve the jamb.
    s=patch(s,unit('sill_bracket.inl')+'\n','')
    s=patch(s,'    SeatOuterPlate(Owner,Rack,Enamel);\n','')
    s=patch(s,'            const FString AssetPath=S(D,"asset");','''            const bool OutboardFrame=S(D,"name")==TEXT("BoardingFrame81");
            FString AssetPath=S(D,"asset");
            if(OutboardFrame){
                if(AssetPath!=TEXT("/Game/K01HabitatNative/SM_BoardingFrame81_125a4fe.SM_BoardingFrame81_125a4fe")){
                    Status.MissingAssets.Add(AssetPath+TEXT(":unmatched_coaming"));
                }
                AssetPath=TEXT("/Game/FirstHaulDoorway/SM_AirlockPocket.SM_AirlockPocket");
            }''')
    mark='            if(!Mesh)Status.MissingAssets.Add(AssetPath.IsEmpty()?TEXT("<empty_asset>"):AssetPath);'
    s=patch(s,mark,mark+'''
            if(OutboardFrame && Mesh){
                const FBox JambBounds=Mesh->GetBoundingBox();
                if(!JambBounds.Min.Equals(FVector(-114,321,-11),.076)||
                   !JambBounds.Max.Equals(FVector(114,352.01956,274),.076))
                    Status.MissingAssets.Add(AssetPath+TEXT(":invalid_coaming"));
                UE_LOG(LogTemp,Display,TEXT("K01 formed jamb %s %s"),*AssetPath,*JambBounds.ToString());
            }''')
    write(f,s)
    f='WayfarerCabinPresentation.cpp'
    s=read(f)
    s=patch(s,'if(HasBunkDoors && FCString::Strcmp(Sign.Name,TEXT("SIGN_Personal"))==0)C->SetVisibility(false);',
                'if(Exterior || (HasBunkDoors && FCString::Strcmp(Sign.Name,TEXT("SIGN_Personal"))==0))C->SetVisibility(false);')
    s=patch(s,'Good&=C->GetStaticMesh()->GetPathName()==TEXT("/Game/FirstHaulSill/SM_SillOuter.SM_SillOuter");',
          'Good&=!C->IsVisible() && C->GetStaticMesh()->GetPathName()==TEXT("/Game/FirstHaulSill/SM_SillOuter.SM_SillOuter");')
    write(f,s)
