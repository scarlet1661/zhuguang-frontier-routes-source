    // Display only. Never edit Session::journal, LastMessage or the retry state.
    // Persisted rows are appended by Commit, notices by RefreshStructure.
    // Pair within the SAME refresh only. A second trip can have identical pay.
    struct FPortLogRow { FString Time, Note; };
    TArray<FPortLogRow> PortLog;
    WFData::Value PortArchive;
    bool LogAwaitingLock=false;
    static FString PortEvent(const FString& Source){
        static const TPair<const TCHAR*,const TCHAR*> Names[]={
            {TEXT("委托已接取，可一键装货。"),TEXT("接取委托")},
            {TEXT("正在装货，待搬运车返回后即可启航。"),TEXT("开始装货")},
            {TEXT("货物已装载并固定。"),TEXT("货物已固定")},
            {TEXT("交付完成 · 搬运车已归位"),TEXT("卸货完毕，搬运车已归位")},
            {TEXT("正在移交货物，请等待搬运完成。"),TEXT("开始交接")},
            {TEXT("正在航行，到站自动停靠。"),TEXT("启航")},
            {TEXT("已停靠，可一键卸货结算。"),TEXT("停靠完成")},
            {TEXT("已着陆，可一键卸货结算。"),TEXT("着陆")},
            {TEXT("已抵达，正在自动对位。"),TEXT("进入泊位")},
            {TEXT("已离开起降区，继续自动航行。"),TEXT("离开起降区")},
            {TEXT("导航已接管；当前位置已保留，可随时手动接回。"),TEXT("导航接管")},
            {TEXT("已切回手动驾驶；按 C 可让导航重新接管。"),TEXT("切回手动驾驶")},
            {TEXT("已制动，冷链继续运行；按 C 继续航程。"),TEXT("制动，冷链运行中")},
            {TEXT("本站订单已刷新。"),TEXT("更新本港委托")},
            {TEXT("进度已保存；上一份备份保留在独立备份文件中。"),TEXT("保存进度")}
        };
        for(const auto& Pair:Names)if(Source==Pair.Key)return FString(Pair.Value);
        FString Delta=Source;
        if(Delta.RemoveFromStart(TEXT("结算已保存 · "))&&Delta.RemoveFromEnd(TEXT("；正在卸货，请稍候。")))
            return TEXT("运费入账  ")+Delta;
        Delta=Source;
        if(Delta.RemoveFromStart(TEXT("交付完成 · "))&&Delta.EndsWith(TEXT(" CR")))
            return TEXT("运费入账  ")+Delta;
        return Source;
    }
    void RecordPortEvent(const FString& Note,bool Timed=true){
        if(Note.IsEmpty())return;
        PortLog.Add(FPortLogRow{Timed?FDateTime::Now().ToString(TEXT("%H:%M")):FString(),Note});
        if(PortLog.Num()>140)PortLog.RemoveAt(0);
    }
    void RefreshPortLog(const FWayfarerGameplay& G,TArray<FString>& Seen){
        auto JournalData=Get(G.Session.Data(),"journal");
        const bool Carrying=G.Cargo.Busy()&&!G.Cargo.TransferOutbound();
        auto Append=[&](const FString& Text,bool Timed){
            const auto Note=PortEvent(Text);
            if(Timed)Seen.Add(Note);
            RecordPortEvent(Note,Timed);
        };
        if(PortArchive!=JournalData&&JournalData->Type==EJson::Array){
            const auto& Rows=JournalData->AsArray();
            const bool Live=PortArchive.IsValid();
            int32 Old=0;
            if(Live){
                // Only the last forty messages survive rotation. Match the
                // longest retained suffix by index, never by distinct text.
                const auto& Before=PortArchive->AsArray();
                for(Old=FMath::Min(Rows.Num(),Before.Num());Old>0;--Old){
                    int32 I0=0;
                    for(;I0<Old&&Before[Before.Num()-Old+I0]->AsString()==Rows[I0]->AsString();++I0){}
                    if(I0==Old)break;
                }
            }
            int32 Hold=-1;
            if(Carrying)for(int32 J0=Rows.Num()-1;J0>=Old;--J0)
                if(Rows[J0]->AsString()==TEXT("货物已装载并固定。")){Hold=J0;break;}
            for(int32 J0=Old;J0<Rows.Num();++J0){
                if(J0==Hold){LogAwaitingLock=true;continue;}
                Append(Rows[J0]->AsString(),Live);
            }
            PortArchive=JournalData;
        }
        if(LogAwaitingLock&&!G.Cargo.Busy()){
            if(!G.Cargo.TransferOutbound()&&I(G.Session.Data(),"loaded")>0)Append(TEXT("货物已装载并固定。"),true);
            LogAwaitingLock=false;
        }
    }