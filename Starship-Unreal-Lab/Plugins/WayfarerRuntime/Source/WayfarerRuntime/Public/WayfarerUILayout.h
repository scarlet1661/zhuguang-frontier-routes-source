#pragma once
#include "CoreMinimal.h"

class FWayfarerGameplay;
struct FWayfarerTradePanel;

// Values for layouts, independent of Slate, fonts, and navigation/transaction commands.
namespace WFUILayout
{
    enum class ETradePhase : uint8 { Browse, Quote, Unavailable, Retry, Receipt };
    struct FTradeRow
    {
        ETradePhase Phase=ETradePhase::Browse;
        bool Buying=false;
        bool CanConfirm=false;
        int32 Quantity=0;
        TOptional<int32> Total, Profit;
    };
    struct FLedgerRow
    {
        int32 EntryIndex=0;
        FString Kind, Caption;
        TOptional<int32> CashDelta, InputCost, Cost, Profit;
    };
    WAYFARERRUNTIME_API FTradeRow ReadTradeRow(const FWayfarerGameplay& Game,const FWayfarerTradePanel& Panel,const FString& Good);
    // Newest first. Snapshot only; indices refer to this economy's journal, not to a save schema.
    WAYFARERRUNTIME_API TArray<FLedgerRow> ReadLedgerRows(const FWayfarerGameplay& Game,int32 MaxEntries=20);
}
