"""T0067. Replay the 301 study with shipping production and verified-statement measurement."""
from native import HERE, compile_kernel
import ctypes as ct
import _ctypes
import hashlib
import json
from pathlib import Path
import tempfile
import sys


CPP = r"""
namespace S=ZGStrata;
namespace Z=ZGReclaim392;
namespace R=ZGRegion;

static bool sponsor(S::Notes& b,int& wallet,Z::Run& run){
    int delta=0;
    S::Context c{1,S::Excavation,1,1,wallet,{0,0,1,1}};
    if(S::act(b,c,S::Stow,delta)!=S::Ok)return false;
    c.PlaceId=S::University;
    if(S::act(b,c,S::Deposit,delta)!=S::Ok||delta!=1000||b.Grant)return false;
    c.PlaceId=S::Excavation;c.Pick={1,0,3,2};
    if(S::act(b,c,S::Stow,delta)!=S::Ok)return false;
    c.Pick={3,0,6,3};
    if(S::act(b,c,S::Stow,delta)!=S::Ok||S::act(b,c,S::Prepare,delta)!=S::Ok)return false;
    c.At+=9;
    if(S::act(b,c,S::Compare,delta)!=S::Ok||b.Result!=2)return false;
    c.PlaceId=S::University;
    if(S::act(b,c,S::Deposit,delta)!=S::Ok||delta!=580||b.Grant!=1)return false;
    c.PlaceId=S::Pit;c.Money=239;
    if(S::act(b,c,S::BackWorks,delta)!=S::Funds||delta||!b.Grant)return false;
    c.Money=wallet;
    if(S::act(b,c,S::BackWorks,delta)!=S::Ok||delta!=-240||!run.sign(0,delta,1))return false;
    wallet+=delta;
    if(S::act(b,c,S::BackWorks,delta)!=S::Busy||delta||run.sign(0,-240,2))return false;
    return run.matches(b,1)&&wallet==915;
}
#ifdef _WIN32
extern "C" __declspec(dllexport)
#else
extern "C"
#endif
int trial(int* out){
    S::Notes b;
    Z::Run run;
    int wallet=1155;
    if(!sponsor(b,wallet,run))return 1;
    const S::Notes paid=b;
    const Z::Run started=run;
    for(int i=0;i<8;++i){
        R::State x;R::Activity a;
        x.Shift=i;
        x.Qty[R::HubOre]=64;
        x.Qty[R::MineParts]=(i==0||i==6)?0:2;
        x.Qty[R::MineFood]=(i==3||i==6)?0:4;
        x.Qty[R::MineOre]=i==1?30:(i%3==0?6:0);
        const int why=Z::inlet(x);
        if(!R::advance(x,i+1,a))return 2;
        const int before=x.Qty[R::MineOre],base=a.Made[R::Mine],room=R::space(x,R::MineOre);
        const bool extra=S::recover(b,x,a);
        const int landed=x.Qty[R::MineOre]-before;
        if(landed!=int(extra)||!run.observe(i+1,why,base,room,landed,b.Support)||!run.matches(b,1))return 3;
        // Re-reading a shift must not consume a second opportunity.
        if(run.observe(i+1,why,base,room,landed,b.Support))return 4;
        for(int v:{i,base,landed,x.Qty[R::MineOre],b.Support,b.Made,extra?0:run.Why,wallet})*out++=v;
    }
    if(run.Added!=4||run.On[0]!=3||run.On[1]!=5||run.On[2]!=6||run.On[3]!=8)return 5;
    R::State end;R::Activity done;done.Made[R::Mine]=6;
    if(S::recover(b,end,done)||run.sign(8,-240,1))return 6;
    if(!run.sign(9,-240,2)||run.Added||run.Skipped||run.On[0]||run.Paid!=2)return 7;
    int total=0,blocked=0,freed=0;
    for(int parts:{0,1,2,4})for(int food:{0,1,4})
    for(int stock:{0,28,29,30,31,36})for(int held:{0,1,4,6})for(int hub:{0,64}){
        if(stock+held>36)continue;
        auto notes=paid;auto r=started;
        R::State s;R::Activity a;
        s.Qty[R::HubOre]=hub;s.Qty[R::MineParts]=parts;s.Qty[R::MineFood]=food;
        s.Qty[R::MineOre]=stock;s.Held[R::MineOre]=held;
        const int mask=Z::inlet(s);
        const int shortage=(parts<2?1:0)|(food<1?2:0)|(stock+held>30?4:0);
        if(mask!=shortage||!R::advance(s,1,a))return 8;
        const int space=R::space(s,R::MineOre),qty=s.Qty[R::MineOre],base=a.Made[R::Mine];
        const int ok=int(!shortage&&qty+held<36);
        if(int(S::recover(notes,s,a))!=ok||!r.observe(1,mask,base,space,s.Qty[R::MineOre]-qty,notes.Support))return 9;
        if(!r.matches(notes,1)||r.Why!=(ok?0:shortage?shortage:4))return 10;
        if(!ok)++blocked;
        if(ok&&stock+held==30)++freed;
        ++total;
    }
    if(!freed||!blocked||blocked==total)return 11;
    *out++=total;*out++=blocked;*out++=freed;
    return 0;
}
"""


def run(tag):
    assert __debug__ and tag.isdigit()
    root=HERE.parents[2]/'Automation/Evidence/K01FirstHaul'
    ref=root/'tests/audit301-20261226/contracts.json'
    assert hashlib.sha256(ref.read_bytes()).hexdigest()=='d4519b4b1ac4b0dc1a0d7a78f57533c916378ea8c0f0b397416ad50a2989b874'
    old=json.loads(ref.read_text('utf-8-sig'))['lab']
    folder=root/f'crossing{tag}-play/selection'
    raw=(folder/'WayfarerEconomy.h').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='4a4f8d79deba478b26c9757932e0c28866c9907e7065296d55145b6cc556f179'
    parts=[raw.decode('utf-8-sig').split('#define ZG_'+n+'_1')[1].split('#endif')[0]
           for n in ('ASSAY','DISTRICT','STRATA')]
    logic=(HERE/'reclaim392.h').read_text('utf8').strip()
    for file in ('WayfarerEconomy.cpp','WayfarerClientHUD.cpp'):
        assert (folder/file).read_text('utf-8-sig').count(logic)==1
    code='\n'.join(['#include <initializer_list>',*parts,logic,CPP])
    with tempfile.TemporaryDirectory(prefix='ZG-reclaim392-') as tmp:
        path=Path(tmp)/'trial.cpp'
        path.write_text(code,'utf8')
        lib=ct.CDLL(str(compile_kernel(path.parent,path)))
        try:
            table=(ct.c_int*67)()
            rc=lib.trial(table)
            assert not rc,(rc,list(table))
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(lib._handle)
            else:_ctypes.dlclose(lib._handle)
    keys=('step','produced','extra','stockAfter','opportunitiesLeft','added')
    rows=[dict(zip(keys,table[i:i+6])) for i in range(0,64,8)]
    assert rows==old
    assert table[6:64:8]==[1,4,0,2,0,0,3,0] and table[7:64:8]==[915]*8
    for i,row in enumerate(rows):
        row.update(cause=table[8*i+6],wallet=table[8*i+7])
    return dict(source=hashlib.sha256(code.encode()).hexdigest(),prior301=True,
                rows=rows,shiftCases=table[64],delayed=table[65],outboundFreedRoom=table[66])


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1])))
