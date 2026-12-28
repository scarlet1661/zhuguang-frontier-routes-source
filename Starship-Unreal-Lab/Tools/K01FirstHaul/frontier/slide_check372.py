"""T0065. Compare production 371/372 slide rules without altering the game clock."""
from native import *
from rock_table import source
import hashlib,json,_ctypes
CHECK=r"""
#include <cstring>
static bool same(const ZGStrata::Notes& a,const ZGStrata::Notes& b){
    return !std::memcmp(&a,&b,sizeof(a));
}
#ifdef _WIN32
extern "C" __declspec(dllexport)
#else
extern "C"
#endif
int trial(int* counts){
    using namespace ZGStrata;
    int fee=0;
    for(int i=0;i<4;i++)for(int j=0;j<4;j++)if(i!=j)
    for(int x=1;x<=7;x++)for(int y=1;y<=7;y++)
    for(int base: {0,77,111,119,479,9999})for(int sub: {0,1,299999,499999,750000,999999}){
        Notes b;
        const int face=ZGAssay::lease(base);
        Context c{base,Excavation,1,0,0,{i,face,x,201}};
        if(act(b,c,Stow,fee)!=Ok||fee)return 1;
        c.Pick={j,face,y,202};
        if(act(b,c,Stow,fee)!=Ok||fee)return 2;
        const Notes sealed=b;
        if(micro372(base%120+sub/1000000.)!=sub)return 3;
        c.Micro=sub;c.Lab=0;
        if(act(b,c,Prepare,fee)!=Fitted||fee||!same(b,sealed))return 4;
        c.Lab=1;
        if(act(b,c,Compare,fee)!=Unread||fee||!same(b,sealed))return 5;
        if(act(b,c,Prepare,fee)!=Ok||fee||b.Ready!=base+9||b.SlideUS!=sub)return 6;
        const auto pending=b;
        if(!same372(b,201,202,b.Revision,b.Ready,sub)||same372(b,201,202,sealed.Revision,b.Ready,sub)
            ||same372(b,201,203,b.Revision,b.Ready,sub)||same372(b,201,202,b.Revision,b.Ready+1,sub))return 7;
        for(int offset:{0,8000000,8999999,9000000,18000000}){
            Notes live=pending;
            Context p=c;
            p.At=base+(offset+sub)/1000000;p.Micro=(offset+sub)%1000000;
            if(remaining372(live,p.At,p.Micro)!=(offset==0?9:offset>=9000000?0:1))return 8;
            p.PlaceId=University;
            if(act(live,p,ReturnCore,fee)!=Sealed||fee||!same(live,pending))return 9;
            if(act(live,p,Prepare,fee)!=Busy||fee||!same(live,pending))return 10;
            if(act(live,p,Deposit,fee)!=Busy||fee||!same(live,pending))return 11;
            const int code=act(live,p,Compare,fee);
            if(offset<9000000){
                if(code!=Wait||fee||!same(live,pending))return 12;
                ++counts[1];
            }else{
                if(code!=Ok||fee||live.Ready||live.SlideUS||!live.Result||live.Result!=verdict(b.One,b.Two))return 13;
                if(live.Revision!=pending.Revision+1||live.One.Batch!=201||live.Two.Batch!=202)return 14;
                const auto after=live;
                if(act(live,p,Compare,fee)!=Sealed||fee||!same(live,after))return 15;
                if(act(live,p,Prepare,fee)!=Sealed||fee||!same(live,after))return 16;
                if(act(live,p,ReturnCore,fee)!=Sealed||fee||!same(live,after))return 17;
                if(act(live,p,Deposit,fee)!=Ok||fee!=1500||live.Grant!=1||live.Journal!=1)return 18;
                const auto closed=live;
                if(act(live,p,Deposit,fee)!=Material||fee||!same(live,closed))return 19;
                if(live.Entries[which(i,j)].Report!=after.Result||count(live))return 20;
                ++counts[2];
            }
        }
        if(sub){
            ZGPrev::Notes prev;
            prev.One={i,face,x,201};prev.Two={j,face,y,202};
            ZGPrev::Context cp{base,ZGPrev::Excavation,1,0,0,{}};
            if(ZGPrev::act(prev,cp,ZGPrev::Prepare,fee)!=ZGPrev::Ok)return 21;
            cp.At=base+9;
            if(ZGPrev::act(prev,cp,ZGPrev::Compare,fee)!=ZGPrev::Ok)return 22;
            ++counts[3];
        }
        ++counts[0];
    }
    return 0;
}
"""
def snippet(tag):
    path=HERE.parents[2]/'Automation/Evidence/K01FirstHaul'/f'crossing{tag}-play/selection/WayfarerEconomy.h'
    raw=path.read_bytes()
    h={371:'0110f24e1eff102e2de60c55fef6c9baed5bbe932e69cd79b27d09df0551e964',
       372:'4a4f8d79deba478b26c9757932e0c28866c9907e7065296d55145b6cc556f179'}
    assert hashlib.sha256(raw).hexdigest()==h[tag]
    return raw.decode('utf8').split('#define ZG_STRATA_1')[1].split('#endif')[0]
def main():
    assert __debug__
    before=snippet(371).replace('ZGStrata','ZGPrev')
    code='\n'.join(['#include <initializer_list>',source(),(HERE/'district.h').read_text('utf8'),before,snippet(372),CHECK])
    with tempfile.TemporaryDirectory(prefix='ZG-reader372-')as folder:
        p=Path(folder)/'test.cpp';p.write_text(code,'utf8')
        lib=ct.CDLL(str(compile_kernel(Path(folder),p)))
        try:
            values=(I*4)()
            rc=lib.trial(values)
            n=12*7*7*6*6
            assert rc==0 and list(values)==[n,3*n,2*n,n*5//6],(rc,list(values))
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(lib._handle)
            else:_ctypes.dlclose(lib._handle)
    return dict(series=values[0],earlyDenied=values[1],paidOnce=values[2],oldEarly=values[3],
                source=hashlib.sha256(code.encode()).hexdigest())
if __name__=='__main__':print(json.dumps(main()))