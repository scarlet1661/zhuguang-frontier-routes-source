// ZG-DESK-104. A trip home the port has not been able to answer for: just loaded, or the line is down.
// One that it answers without a filing, for a ship turned back on the way, is not kept waiting: it never gets any.
bool Unheard104(){
    return Owner.IsValid()&&Owner->Game&&!FiledHome281()&&AwaitHome281(*Owner->Game)&&
        (!FreshQuay()||FPlatformTime::Seconds()>Link->HomeValid281||!S(Link->Home281,"phase").IsEmpty());
}
// Right of way at the port, asked for without a word about who flies.
// 2: the doorway is ours, or this trip needs no permit. 1: follow the ship ahead. 0: wait.
int32 Permit104(FString& Label){
    if(!FiledHome281()){
        if(!Unheard104())return 2;
        Label=HomeHold283();return 0;
    }
    if(!FreshQuay()||FPlatformTime::Seconds()>Link->HomeValid281){
        Label=TEXT("进港 · 等待重连");return 0;
    }
    const auto Phase=S(Link->Home281,"phase");
    if(Phase==TEXT("final"))return 2;
    if(Phase==TEXT("joining")){Label=TEXT("进港 · 跟随前船");return 1;}
    const int32 Ahead=I(Link->Home281,"queue");
    Label=Ahead>0?FString::Printf(TEXT("进港 · 前方 %d 艘"),Ahead):FString(TEXT("等待进港许可"));
    return 0;
}
// A grant lasts 1.6s. Allow four missed 120ms replies, then keep braking room.
// Grace after radio loss only protects a hull already across the threshold.
bool Renew369(){return FiledHome281()&&FPlatformTime::Seconds()+1.12>=Link->HomeValid281;}
// Ships before us, when the port has just said so.
int32 Queue104(){
    return FiledHome281()&&FreshQuay()&&FPlatformTime::Seconds()<=Link->HomeValid281?I(Link->Home281,"queue"):0;
}
// The port keeps the doorway for 15 s after the last word from the ship it has called in.
bool Reserved104(){return FiledHome281()&&FPlatformTime::Seconds()-Link->Final104<13.5;}
// No answer, and what the port had granted in the lane has run out over there.
bool Lapsed104(){
    const double Now=FPlatformTime::Seconds();
    return FiledHome281()&&(!FreshQuay()||Now>Link->HomeValid281)&&Now-Link->Held104>=13.5;
}
// Our own waiting point, metres in the port's axes. It stays ours until we have docked.
bool HomeRow104(FVector3f& Fix){
    const int32 Slot=FiledHome281()?HomeFix281():0;
    if(!Slot)return false;
    Fix=FVector3f(Slot%2?-56.f:56.f,0.f,-300.f-64.f*((Slot-1)/2));return true;
}
// The pad a departing ship still owns. False once the port has freed it.
bool OwnPad104(float& Offset){
    if(!Link||!Link->Sector||S(Link->Clearance,"phase")!=TEXT("docked"))return false;
    Offset=N(Link->Clearance,"offsetZ");return true;
}
bool ShelfRow104(FVector3f& Fix){
    if(!District273()||!Owner.IsValid()||!Owner->Game)return false;
    const auto& F=Owner->Game->Flight;
    const int32 Slot=ArrivalFix273(F.OriginPort,F.Destination);
    if(Slot<1||Slot>512)return false;
    Fix=FVector3f(Slot%2?-56.f:56.f,120.f,300.f+64.f*((Slot-1)/2));return true;
}
