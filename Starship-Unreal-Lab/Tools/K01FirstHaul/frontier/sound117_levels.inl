// The player's levels: one for everything, three for what the ear tells apart. Local to this installation like the
// view settings, no save or network fields. The page in the HUD calls Level, Quiet, Edit, Slide and Commit.
namespace WFSound117 {
enum { Main, Air, Drive, Hand, Rows };
struct FPreferences {
    int32 Percent[Rows]={100,100,100,100};
    bool Off[Rows]={};
    bool Loaded=false,Pending=false;
    static const TCHAR* Key(int32 I,bool Mute){
        static const TCHAR* const Names[]={TEXT("Main"),TEXT("Air"),TEXT("Drive"),TEXT("Hand")};
        static const TCHAR* const Mutes[]={TEXT("MainOff"),TEXT("AirOff"),TEXT("DriveOff"),TEXT("HandOff")};
        return Mute?Mutes[I]:Names[I];
    }
    static constexpr const TCHAR* Group=TEXT("WayfarerSound");
    void Read(){
        if(Loaded||!GConfig||GGameUserSettingsIni.IsEmpty())return;
        for(int32 I=0;I<Rows;++I){
            // GetInt treats invalid text like a deliberate mute at 0%. Only use an actual slider stop.
            FString Raw;
            if(GConfig->GetString(Group,Key(I,false),Raw,GGameUserSettingsIni)){
                Raw.TrimStartAndEndInline();
                int32 P=0;
                bool Valid=Raw.Len()>0&&Raw.Len()<=3;
                for(int32 K=0;Valid&&K<Raw.Len();++K){
                    Valid=Raw[K]>=TEXT('0')&&Raw[K]<=TEXT('9');
                    if(Valid)P=P*10+(Raw[K]-TEXT('0'));
                }
                if(Valid&&P<=100&&P%5==0)Percent[I]=P;
            }
            GConfig->GetBool(Group,Key(I,true),Off[I],GGameUserSettingsIni);
        }
        Loaded=true;
    }
    void Write(){
        if(!Loaded||!GConfig||GGameUserSettingsIni.IsEmpty())return;
        for(int32 I=0;I<Rows;++I){
            GConfig->SetInt(Group,Key(I,false),Percent[I],GGameUserSettingsIni);
            GConfig->SetBool(Group,Key(I,true),Off[I],GGameUserSettingsIni);
        }
        GConfig->Flush(false,GGameUserSettingsIni);
        Pending=false;
    }
};
static FPreferences& Local(){static FPreferences P;P.Read();return P;}
// The settings stand over a paused, silent game. The row that is being moved is heard for a second.
struct FTrial {int32 Row=-1;float Left=0;bool Knock=false;};
static FTrial Trial;
static void Try(int32 I){Trial={I,1.1f,I==Main||I==Hand};}
int32 Level(int32 I){return Local().Percent[I];}
bool Quiet(int32 I){return Local().Off[I];}
void Slide(int32 I,float Raw){
    if(I<0||I>=Rows||!FMath::IsFinite(Raw))return;
    auto& P=Local();
    const int32 N=5*FMath::RoundToInt(FMath::Clamp(Raw,0.f,100.f)/5.f);
    if(P.Percent[I]==N&&!P.Off[I])return;
    P.Percent[I]=N;P.Off[I]=false;P.Pending=true;Try(I);
}
bool Commit(){
    auto& P=Local();
    if(!P.Pending)return false;
    P.Write();return !P.Pending;
}
// Step 0 mutes a row and brings it back at the level it had. Row -1 puts everything back.
void Edit(int32 I,int32 Step){
    auto& P=Local();
    if(I==-1){for(int32 J=0;J<Rows;++J){P.Percent[J]=100;P.Off[J]=false;}Try(Main);}
    else if(I>=0&&I<Rows){
        if(Step)Slide(I,float(P.Percent[I]+(Step>0?5:-5)));
        else{P.Off[I]=!P.Off[I];if(!P.Off[I])Try(I);}
    }else return;
    P.Write();
}
// Half way on the slider sounds half as loud: ten decibels.
static float Curve(int32 I){const auto& P=Local();return P.Off[I]||P.Percent[I]<=0?0.f:FMath::Pow(P.Percent[I]*.01f,1.66f);}
}
