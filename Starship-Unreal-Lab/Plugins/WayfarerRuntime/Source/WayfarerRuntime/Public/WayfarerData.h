#pragma once
#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include <initializer_list>
#include <utility>

// Portable campaign data. No actors, real-time clocks or file access here.
namespace WFData
{
using Map=TSharedPtr<FJsonObject>;
using Value=TSharedPtr<FJsonValue>;
using List=TArray<Value>;
struct V
{
    Value Data;
    V(const char* X):Data(MakeShared<FJsonValueString>(UTF8_TO_TCHAR(X))){}
    V(const FString& X):Data(MakeShared<FJsonValueString>(X)){}
    V(double X):Data(MakeShared<FJsonValueNumber>(X)){}
    V(int32 X):V(double(X)){}
    V(bool X):Data(MakeShared<FJsonValueBoolean>(X)){}
    V(const Map& X):Data(MakeShared<FJsonValueObject>(X)){}
    V(const List& X):Data(MakeShared<FJsonValueArray>(X)){}
    V(const Value& X):Data(X){}
};
inline FString Key(const char* X){return UTF8_TO_TCHAR(X);}
inline Map Make(std::initializer_list<std::pair<const char*,V>> Items={}){auto R=MakeShared<FJsonObject>();for(const auto& P:Items)R->SetField(Key(P.first),P.second.Data);return R;}
inline List Array(std::initializer_list<V> Items={}){List R;for(const auto& X:Items)R.Add(X.Data);return R;}
inline Value Get(const Map& D,const char* K){if(D){auto P=D->TryGetField(Key(K));if(P)return P;}return MakeShared<FJsonValueNull>();}
inline bool Has(const Map& D,const char* K){return D&&D->HasField(Key(K));}
inline bool Type(const Map& D,const char* K,EJson T){return Get(D,K)->Type==T;}
inline Map M(const Map& D,const char* K){auto X=Get(D,K);return X->Type==EJson::Object?X->AsObject():Make();}
inline List A(const Map& D,const char* K){auto X=Get(D,K);return X->Type==EJson::Array?X->AsArray():List();}
inline FString S(const Map& D,const char* K){FString X;Get(D,K)->TryGetString(X);return X;}
inline double N(const Map& D,const char* K){double X=0;Get(D,K)->TryGetNumber(X);return X;}
inline int32 I(const Map& D,const char* K){return int32(FMath::Clamp(N(D,K),double(MIN_int32),double(MAX_int32)));}
inline bool B(const Map& D,const char* K){bool X=false;Get(D,K)->TryGetBool(X);return X;}
inline void Set(const Map& D,const char* K,V X){D->SetField(Key(K),X.Data);}
inline void Add(const Map& D,const char* K,V X){auto L=A(D,K);L.Add(X.Data);Set(D,K,L);}
inline bool In(const FString& X,std::initializer_list<const char*> Items){for(auto Y:Items)if(X==Key(Y))return true;return false;}
inline bool Contains(const List& L,const FString& X){for(auto V:L)if(V->Type==EJson::String&&V->AsString()==X)return true;return false;}
inline bool Number(const Value& X){double N=0;return X&&X->Type==EJson::Number&&X->TryGetNumber(N)&&FMath::IsFinite(N);}
inline bool Integer(const Value& X){return Number(X)&&X->AsNumber()==FMath::FloorToDouble(X->AsNumber())&&FMath::Abs(X->AsNumber())<=MAX_int32;}
inline double Move(double X,double Target,double Delta){return X<Target?FMath::Min(X+Delta,Target):FMath::Max(X-Delta,Target);}
inline FString Json(const Map& D){FString Out;FJsonSerializer::Serialize(D.ToSharedRef(),TJsonWriterFactory<TCHAR,TCondensedJsonPrintPolicy<TCHAR>>::Create(&Out));return Out;}
inline Map Parse(const FString& Text){Map D;if(!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),D))return nullptr;return D;}
inline Map Clone(const Map& D){return Parse(Json(D));}
inline bool Equal(const Value& X,const Value& Y,double Tolerance=0)
{
    if(!X||!Y)return X==Y;if(X->Type!=Y->Type)return false;
    switch(X->Type){
    case EJson::Null:return true;
    case EJson::Boolean:return X->AsBool()==Y->AsBool();
    case EJson::String:return X->AsString()==Y->AsString();
    case EJson::Number:return Number(X)&&Number(Y)&&FMath::Abs(X->AsNumber()-Y->AsNumber())<=Tolerance;
    case EJson::Array:{const auto& L=X->AsArray();const auto& R=Y->AsArray();if(L.Num()!=R.Num())return false;for(int32 I=0;I<L.Num();I++)if(!Equal(L[I],R[I],Tolerance))return false;return true;}
    case EJson::Object:{auto L=X->AsObject(),R=Y->AsObject();if(L->Values.Num()!=R->Values.Num())return false;for(const auto& P:L->Values){auto Found=R->Values.Find(P.Key);if(!Found||!Equal(P.Value,*Found,Tolerance))return false;}return true;}
    default:return false;}
}
inline void Journal(const Map& D,const FString& Message){auto L=A(D,"journal");L.Add(V(Message).Data);if(L.Num()>40)L.RemoveAt(0);Set(D,"journal",L);}
inline Map Reject(const char* Message){return Make({{"ok",false},{"message",Message}});}
}
