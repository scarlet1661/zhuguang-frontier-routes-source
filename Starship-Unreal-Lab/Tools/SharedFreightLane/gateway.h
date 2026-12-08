#pragma once
#include "CoreMinimal.h"
#include "Misc/CommandLine.h"

inline FString FreightGatewayBase(int32 Port)
{
    FString Host=TEXT("127.0.0.1");
    FParse::Value(FCommandLine::Get(),TEXT("WayfarerGatewayHost="),Host);
    TArray<FString> Parts;
    if(Host.ParseIntoArray(Parts,TEXT("."),false)!=4)return {};
    for(const FString& Part:Parts)
        if(Part.IsEmpty()||Part.Len()>3||!Part.IsNumeric()||Part!=FString::FromInt(FCString::Atoi(*Part))||FCString::Atoi(*Part)<0||FCString::Atoi(*Part)>255)return {};
    const int A=FCString::Atoi(*Parts[0]),B=FCString::Atoi(*Parts[1]);
    if(!(A==127||A==10||(A==172&&B>=16&&B<=31)||(A==192&&B==168)))return {};
    return FString::Printf(TEXT("http://%s:%d/v1/"),*Host,Port);
}
