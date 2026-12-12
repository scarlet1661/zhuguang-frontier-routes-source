"""Per-leaf portlight metal uses the original outside finish, and keeps the original motion."""
def stage(source,cabin):
    def patch(f,old,new):
        s=f.read_text('utf8')
        assert s.count(old)==1,old
        f.write_text(s.replace(old,new),'utf8')
    path=source/'WayfarerKestrelHelm.cpp'
    p='const FVector Inward=AnchorFrame'
    patch(path,p,'''const bool HasWindows=Plan->HasField(TEXT("throughPort84")) && Plan->GetBoolField(TEXT("throughPort84"));
            '''+p)
    p='const FString Tag=FString::Printf(TEXT("part_%05d"),Id);\n                AActor* Actor=Actors.FindRef(Tag);'
    patch(path,p,'''if(HasWindows && (Id==1097 || Id==1108)) continue;
                '''+p)
    p='for(auto& Finish:OriginalFinishes)'
    patch(path,p,'''if(HasWindows){
                MatchFinish(TEXT("PortSkinAft84"),TEXT("part_01097"),0);
                MatchFinish(TEXT("PortSkinFwd84"),TEXT("part_01108"),0);
            }
            '''+p)
    # Intermediate amber luminance reflects latch closure; the other light guides remain white.
    patch(cabin,'const FLinearColor Day=J==1?FLinearColor(1.f,.455f,.126f):J<3?',
          'const FLinearColor Day=J==1?FLinearColor(1.f,.177f,.014f):J<3?')
    patch(cabin,'const float Floor=J==1?.094f:', 'const float Floor=J==1?.065f:')
    patch(cabin,'Floor+(J<3?.88f:1.24f)*Press','Floor+(J==1?.625f:J<3?.88f:1.24f)*Press')
    patch(path,'Mat->GetFName()!=TEXT("MI_Cast1038") && Diffuser','Mat->GetFName()!=TEXT("MI_Cast1038") && Mat->GetFName()!=TEXT("MI_Touch1045") && Diffuser')
