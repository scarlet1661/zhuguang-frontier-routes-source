"""Derive the long charter view by observing an independent verified replay.
Live saves, the last sixteen paid slips and the incremental validator stay unchanged.
"""
def install(change,read,unit):
    shared='#include "WayfarerEconomy.h"'
    hdr=shared+'\n'+unit('history363.h')
    shift='if(!ZGRegion::advance(x,requested,a)||!Partner::tick(E,x,a))return false;'
    watch='''if(trail363&&Has(E,"charter")){
        const auto book363=Partner::read(E);
        const auto journal363=M(E,"charter");
        const int why363=book363.Active&&!book363.Mode&&!book363.Stop&&book363.Run<book363.Plan.Runs
            ?int(ZGCharter::quote(x,book363).ReasonCode):0;
        trail363->shift(S(journal363,"target"),book363,requested,line363,I(journal363,"issued"),I(journal363,"rate"),why363);
    }'''
    act='if(I(D,"state_schema")<32||!Partner::apply(Replay,Entry,int(Balance)))return false;'
    link='''const int prior363=trail363?Partner::read(Replay).Net:0;
            '''+act+'''
            if(trail363){
                const auto after363=Partner::read(Replay);
                trail363->order(S(Entry,"target"),after363.Plan.Lane,I(Entry,"op"),I(Entry,"delta"),
                    after363.Net-prior363,I(Entry,"at"),row+1);
            }'''
    tail='    return Agrees;\n}\n}\n'
    opts=',ZGHistory363::Archive* trail363,int line363'
    change("Economy.cpp",(shared,hdr),
        ('static bool shift(const Map& E,int requested){','static bool shift(const Map& E,int requested,ZGHistory363::Archive* trail363=nullptr,int line363=0){'),
        (shift,shift+'\n    '+watch),
        ('static bool replay(const Map& E,const Map& item){','static bool replay(const Map& E,const Map& item'+opts+'){'),
        ('if(!shift(E,x))return false;', 'if(!shift(E,x,trail363,line363))return false;'),
        ('if(!District::replay(Replay,Entry))','if(!District::replay(Replay,Entry,trail363,row+1))'),
        ('bool Valid(const Map& D)\n{','static bool Reconcile363(const Map& D,ZGHistory363::Archive* trail363)\n{'),
        ('auto Memo=Has(E,"district")','auto Memo=!trail363&&Has(E,"district")'),
        (act,link),(tail,'    return Agrees;\n}\n'+unit('history_read363.inl')+'}\n'))
    change("ClientHUD.cpp",(shared,hdr))
    marker='void Company298(TSharedRef<SVerticalBox> Mid,TSharedRef<SVerticalBox> Right){'
    n='auto& p=CharterDraft;\n    auto tabs=SNew(SHorizontalBox);\n    for(int k=0;k<3;++k){'
    label='k==0?TEXT("跑线"):k==1?TEXT("仓储"):TEXT("航次账")'
    after='Mid->AddSlot().AutoHeight()[tabs];\n    auto choice='
    change('Workbench298.inl',
        (marker,unit('history_panel363.inl')+marker),
        (n,n.replace('k<3','k<(b.Serial?4:3)')),
        (label,label.replace(':TEXT("航次账")',':k==2?TEXT("航次账"):TEXT("分船账")')),
        (after,after.replace('    auto choice=', '    if(CharterPage==3&&b.Serial){StatementPage363(Mid,Right,d,b,journal);return;}\n    auto choice=')))
