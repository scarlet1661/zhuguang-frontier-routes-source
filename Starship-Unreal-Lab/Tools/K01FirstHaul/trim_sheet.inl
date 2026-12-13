// Stations are numbered like the hold plates. Carry only physically present units.
// The two raised berths appear on their own decks when the ship actually has them.
Text(39,28,TEXT("配载"),37,Main,283);
Text(971,28,S.Docked?S.CurrentPort:S.Destination,34,Sub,584,true);
Text(41,94,FString::Printf(TEXT("%d / %d U"),S.Units,S.Capacity),50,Main,534);
const bool Moving=S.Remaining>0 || S.Transfer==TEXT("等待通道");
Text(972,94,Moving?S.Transfer:FString::Printf(TEXT("可用 %d U"),S.Free),35,Moving?Warn:Teal,405,true);
Line(36,135,990,135,Rule,2);
int N=0;
for(int I=0;I<S.BayCount;++I)N+=S.Bays[I].Installed?1:0;
const double Step=N>0?262./N:262.;
int Row=0;
for(int I=0;I<S.BayCount;++I){
    const auto& Bay=S.Bays[I];
    if(!Bay.Installed)continue;
    const double Y=146+Step*(Row+.5);
    const auto Hue=Bay.Moving?Warn:Bay.Units?Teal:Marks;
    Text(44,Y,FString::Printf(TEXT("%02d"),I+1),37,Hue,92);
    const int Slots=FMath::Max(1,Bay.Capacity);
    const double W=528./Slots;
    for(int C=0;C<Slots;++C){
        const double X=170+C*W;
        Box(X,Y-Step*.225,W-8,Step*.45,Bay.Moving?Rule:C<Bay.Units?Teal:Rule);
        if(Bay.Moving)Line(X,Y+Step*.22,X+W-8,Y-Step*.22,Warn,4);
    }
    Text(966,Y,Bay.Moving?FString(TEXT("转运中")):FString::Printf(TEXT("%d / %d"),Bay.Units,Bay.Capacity),36,Bay.Units?Main:Hue,231,true);
    ++Row;
}
Line(37,417,984,417,Rule,2);
if(S.Docked && !S.Ramp.IsEmpty()){
    Text(44,467,TEXT("舷梯"),34,Sub,312);Text(970,467,S.Ramp,38,Teal,487,true);
}else if(S.HasBerthPlot){
    Text(44,460,TEXT("横偏 / 高差"),32,Marks,406);
    Text(969,460,FString::Printf(TEXT("%+.1f / %+.1f m"),S.BerthDelta.X,S.BerthDelta.Y),33,Main,474,true);
}else Text(40,466,S.Mode,36,Teal,935);
