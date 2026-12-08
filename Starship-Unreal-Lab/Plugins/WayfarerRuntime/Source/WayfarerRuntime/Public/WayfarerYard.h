#pragma once
#include "WayfarerData.h"

namespace WFYard
{
enum class EPart { Issued,Cabinet,Port,MissingOwn,PortEmpty };
struct FSide
{
    bool Starboard;
    double Capacity;
    bool Breached;
    bool Patched;
};
struct FInspection
{
    bool Available=false;
    int32 Cabinet=0,PortStock=0;
    bool Issued=false;
    TArray<FSide> Damage;
    bool HasOwnPart() const { return Issued||Cabinet>0; }
    EPart PartForQuote(bool FromPort) const
    {
        if(FromPort)return PortStock>0?EPart::Port:EPart::PortEmpty;
        if(Issued)return EPart::Issued;
        return Cabinet>0?EPart::Cabinet:EPart::MissingOwn;
    }
};
WAYFARERRUNTIME_API FInspection Inspect(const WFData::Map& Campaign);
constexpr int32 LabourPerSide=80;
// Session-only, single-side quote identity. Inspection itself never reserves or saves.
struct FPreview
{
    FGuid Id;
    bool Starboard=false,FromPort=false;
    WFData::Map Basis;
};
WAYFARERRUNTIME_API FPreview Preview(const WFData::Map& Campaign,bool Starboard,bool FromPort);
WAYFARERRUNTIME_API bool Current(const WFData::Map& Campaign,const FPreview& Quote);
WAYFARERRUNTIME_API WFData::Map Quote(const WFData::Map& Campaign,const FPreview& Preview);
}
