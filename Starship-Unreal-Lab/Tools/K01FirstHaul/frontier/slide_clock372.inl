// A plate keeps its original pair and the active simulation deadline.
// Older saves have only Ready, in whole seconds. A missing fraction is zero.
constexpr int Micros372=1000000;
inline int micro372(double elapsed){
    if(!(elapsed>=0.)||elapsed>=ZGAssay::Period)return 0;
    const int us=int((elapsed-int(elapsed))*Micros372+.5);
    return us<Micros372?us:Micros372-1;
}
inline int remaining372(const Notes& s,int at,int us){
    if(!s.Ready||at>s.Ready)return 0;
    const int left=s.Ready-at+int(us<s.SlideUS);
    return left<TestSeconds?left:TestSeconds;
}
inline bool same372(const Notes& s,int first,int control,int revision,int due,int subsecond){
    return s.Revision==revision&&s.One.Batch==first&&s.Two.Batch==control&&
           s.Ready==due&&s.SlideUS==subsecond&&count(s)==2&&!s.Result;
}