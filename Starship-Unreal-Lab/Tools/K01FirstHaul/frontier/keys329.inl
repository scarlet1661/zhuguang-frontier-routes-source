// Physical keys are translated exactly once at each native input boundary.
// Logical values remain the original command keys, including the alternate
// departure key. No profile, save or network changes.
#include "InputCoreTypes.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"

namespace WFKeys329 {
struct FSlot {
    FKey Command;
    const TCHAR* Title;
};
static const TArray<FSlot>& Slots(){
    static const TArray<FSlot> S={
        {EKeys::E,TEXT("交互 / 入座")},{EKeys::F,TEXT("手电")},
        {EKeys::M,TEXT("舱内导览")},{EKeys::J,TEXT("航行日志")},
        {EKeys::C,TEXT("启航 / 接管")},{EKeys::X,TEXT("紧急制动")},
        {EKeys::V,TEXT("切换视角")},{EKeys::R,TEXT("备用启航")},
        {EKeys::F1,TEXT("航行")},{EKeys::F2,TEXT("靠港")},
        {EKeys::F3,TEXT("作业")},{EKeys::H,TEXT("致意 / 回礼")}
    };
    return S;
}
const TArray<FKey>& Candidates(){
    static const TArray<FKey> Keys={
        EKeys::B,EKeys::C,EKeys::E,EKeys::F,EKeys::G,EKeys::H,EKeys::I,EKeys::J,
        EKeys::K,EKeys::L,EKeys::M,EKeys::N,EKeys::O,EKeys::P,EKeys::Q,EKeys::R,
        EKeys::T,EKeys::U,EKeys::V,EKeys::X,EKeys::Y,EKeys::Z,
        EKeys::F1,EKeys::F2,EKeys::F3,EKeys::F5,EKeys::F6,EKeys::F7
    };
    return Keys;
}
static TArray<FKey> Defaults(){
    TArray<FKey> Result;
    for(const auto& Action:Slots())Result.Add(Action.Command);
    return Result;
}
static FString Location(){
    const FString Saved=FPaths::ProjectSavedDir();
    if(Saved.IsEmpty())return FString();
    return FPaths::ConvertRelativePathToFull(FPaths::Combine(Saved,TEXT("WayfarerBindings.txt")));
}
static FString Pack(const TArray<FKey>& Values){
    FString Out=TEXT("K01-1");
    for(const auto& K:Values)Out+=TEXT("|")+K.GetFName().ToString();
    return Out;
}
struct FBindingTable {
    TArray<FKey> Active=Defaults();
    TMap<FString,FString> Glyphs;
    bool Loaded=false,Invalid=false;
    void Use(const TArray<FKey>& Values){
        Active=Values;Glyphs.Reset();
        for(int32 I=0;I<Active.Num();++I)
            if(Active[I]!=Slots()[I].Command)
                Glyphs.Add(Slots()[I].Command.GetFName().ToString(),Active[I].GetFName().ToString());
    }
    void Read(){
        if(Loaded)return;
        const FString Path=Location();
        if(Path.IsEmpty())return;
        Loaded=true;
        if(!IFileManager::Get().FileExists(*Path))return;
        Invalid=true;
        FString Raw;
        if(IFileManager::Get().FileSize(*Path)>128||!FFileHelper::LoadFileToString(Raw,*Path))return;
        TArray<FString> Fields;Raw.ParseIntoArray(Fields,TEXT("|"),false);
        if(Fields.Num()!=Slots().Num()+1||Fields[0]!=TEXT("K01-1"))return;
        TArray<FKey> Parsed;
        for(int32 I=1;I<Fields.Num();++I){
            const FKey* Match=Candidates().FindByPredicate([&](const FKey& K){return K.GetFName().ToString()==Fields[I];});
            if(!Match||Parsed.Contains(*Match))return;
            Parsed.Add(*Match);
        }
        Use(Parsed);Invalid=false;
    }
};
static FBindingTable& Local(){
    static FBindingTable Current;
    Current.Read();return Current;
}
bool InvalidLayout(){return Local().Invalid;}
FString Title(int32 Index){return Slots()[Index].Title;}
FString Bound(int32 Index){return Local().Active[Index].GetFName().ToString();}
FKey Logical(FKey Physical){
    if(!Candidates().Contains(Physical))return Physical;
    const int32 I=Local().Active.Find(Physical);
    return I==INDEX_NONE?EKeys::Invalid:Slots()[I].Command;
}
FString Cap(const FString& Key){
    if(auto* Label=Local().Glyphs.Find(Key))return *Label;
    return Key;
}
// Translate display hints only at the last paint boundary. Do not change
// command IDs, economic text, degrees C, C-02, cargo IDs or display units.
FString Display(const FString& Source){
    const auto& Map=Local().Glyphs;
    if(Map.IsEmpty()||Source.Len()<2)return Source;
    FString Out;int32 Head=0;
    for(int32 I=0;I<Source.Len();++I){
        TCHAR C=Source[I];if(C<'A'||C>'Z')continue;
        if(I&&!FChar::IsWhitespace(Source[I-1])&&Source[I-1]!=TEXT('·')&&Source[I-1]!=TEXT('按'))continue;
        int32 End=I+1;
        if(C==TEXT('F')&&End<Source.Len()&&Source[End]>=TEXT('1')&&Source[End]<=TEXT('3'))++End;
        if(End<Source.Len()&&!FChar::IsWhitespace(Source[End])&&Source[End]!=TEXT('/')&&Source[End]!=TEXT('，'))continue;
        if(End==Source.Len()&&I<2)continue;
        if(End==Source.Len()&&!Source.Left(I).EndsWith(TEXT("  "))&&!Source.Left(I).EndsWith(TEXT("· ")))continue;
        if(const FString* Mapped=Map.Find(Source.Mid(I,End-I))){
            Out+=Source.Mid(Head,I-Head);Out+=*Mapped;Head=End;I=End-1;
        }
    }
    if(!Head)return Source;
    Out+=Source.Mid(Head);return Out;
}
bool Set(int32 Index,FKey Wanted,FString& Message){
    auto& Table=Local();
    auto Values=Defaults();
    if(Index!=INDEX_NONE){
        if(!Slots().IsValidIndex(Index)||!Candidates().Contains(Wanted)){
            Message=TEXT("此键保留。请用字母或 F1–F3、F5–F7。");return false;
        }
        const int32 Other=Table.Active.Find(Wanted);
        if(Other!=INDEX_NONE&&Other!=Index){
            Message=Bound(Other)+TEXT(" 已用于「")+Title(Other)+TEXT("」。请换一个键。");return false;
        }
        Values=Table.Active;Values[Index]=Wanted;
    }
    const FString Path=Location();
    Message=TEXT("按键未保存，原设置仍生效。");
    if(Path.IsEmpty())return false;
    const FString Temp=Path+TEXT(".tmp");
    const FString Raw=Pack(Values);
    FString Check;
    auto& Files=IFileManager::Get();
    const FString Parent=FPaths::GetPath(Path);
    if(!Files.DirectoryExists(*Parent)&&!Files.MakeDirectory(*Parent,true))return false;
    if(Files.IsReadOnly(*Path)&&Files.FileExists(*Path))return false;
    if(!FFileHelper::SaveStringToFile(Raw,*Temp,FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM)||
       !FFileHelper::LoadFileToString(Check,*Temp)||Check!=Raw||!Files.Move(*Path,*Temp,true,false,false,true)){
        Files.Delete(*Temp,false,false,true);return false;
    }
    Check.Empty();
    if(!FFileHelper::LoadFileToString(Check,*Path)||Check!=Raw)return false;
    Table.Use(Values);Table.Invalid=false;
    Message=Index==INDEX_NONE?FString(TEXT("已恢复默认按键")):Title(Index)+TEXT("  ·  ")+Bound(Index)+TEXT("  已保存");
    return true;
}
}
