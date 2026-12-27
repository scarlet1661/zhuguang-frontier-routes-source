// GameUserSettings is local to this installation/profile. No save or network fields.
#include "Misc/ConfigCacheIni.h"
namespace WFLook302 {
struct FAxisPair {
    int32 Percent=100;
    bool Flip=false;
};
struct FPreferences {
    FAxisPair View[3];
    bool Loaded=false,Pending=false;
    static const TCHAR* RateKey(int32 Index){
        return Index==0?TEXT("WalkRate"):Index==1?TEXT("SeatRate"):TEXT("OrbitRate");
    }
    static const TCHAR* FlipKey(int32 Index){
        return Index==0?TEXT("WalkInvertY"):Index==1?TEXT("SeatInvertY"):TEXT("OrbitInvertY");
    }
    static constexpr const TCHAR* Group=TEXT("WayfarerLook");
    void Read(){
        if(Loaded||!GConfig||GGameUserSettingsIni.IsEmpty())return;
        for(int32 I=0;I<3;++I){
            int32 P=100;
            if(GConfig->GetInt(Group,RateKey(I),P,GGameUserSettingsIni)&&P>=25&&P<=250&&P%5==0)View[I].Percent=P;
            GConfig->GetBool(Group,FlipKey(I),View[I].Flip,GGameUserSettingsIni);
        }
        Loaded=true;
    }
    void Write(){
        if(!Loaded||!GConfig||GGameUserSettingsIni.IsEmpty())return;
        for(int32 I=0;I<3;++I){
            GConfig->SetInt(Group,RateKey(I),View[I].Percent,GGameUserSettingsIni);
            GConfig->SetBool(Group,FlipKey(I),View[I].Flip,GGameUserSettingsIni);
        }
        GConfig->Flush(false,GGameUserSettingsIni);
        Pending=false;
    }
};
static FPreferences& Local(){static FPreferences P;P.Read();return P;}
int32 Rate(int32 I){return Local().View[I].Percent;}
bool Flipped(int32 I){return Local().View[I].Flip;}
void Slide(int32 Index,float Raw){
    if(Index<0||Index>=3||!FMath::IsFinite(Raw))return;
    auto& P=Local();
    const int32 N=5*FMath::RoundToInt(FMath::Clamp(Raw,25.f,250.f)/5.f);
    if(!P.Loaded||P.View[Index].Percent==N)return;
    P.View[Index].Percent=N;
    P.Pending=true;
}
bool Commit(){
    auto& P=Local();
    if(!P.Pending)return false;
    P.Write();return !P.Pending;
}
void Edit(int32 Index,int32 Delta){
    auto& P=Local();
    if(Index==-1){for(auto& V:P.View)V=FAxisPair{};}
    else if(Index>=0&&Index<3){
        auto& V=P.View[Index];
        if(Delta==0)V.Flip=!V.Flip;
        else{
            const int32 N=FMath::Clamp(V.Percent+(Delta>0?5:-5),25,250);
            if(V.Percent==N)return;
            V.Percent=N;
        }
    }else return;
    P.Write();
}
static void Apply(bool Outside,bool Sitting,float& X,float& Y){
    const auto& V=Local().View[Outside?2:Sitting?1:0];
    const float Scale=V.Percent/100.f;
    X*=Scale;Y*=V.Flip?-Scale:Scale;
}
}
