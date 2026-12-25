// The render thread rebuilds each affected proxy when a ship steps down.
// Retire whole hulls in small groups. Never defer an incoming ship, motion,
// permission lights or a landing gear stroke. Retain the finer geometry
// until its own turn, so the renderer never sees a split hull.
struct FRetire301 {
    uint64 Frame=0;
    int32 Retired=0;
    bool Take(){
        if(Frame!=GFrameCounter){Frame=GFrameCounter;Retired=0;}
        if(Retired>=2)return false;
        ++Retired;
        return true;
    }
};
static FRetire301 Retire301;
