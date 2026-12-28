"""T0064. Rehearse bore, delayed pickup, stow and ledger on production rule copies."""
from native import *
from rock_table import source
import hashlib,json,_ctypes,sys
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
    using Gate=FCollect371;
    int fee=99;
    for(int i=0;i<4;++i)for(int j=0;j<4;++j)if(i!=j)
    for(int k=0;k<4;++k)if(k!=i&&k!=j)
    for(int t=1;t<=7;++t)for(int m=1;m<=7;++m)for(int ageN=0;ageN<12;++ageN){
        Notes b;
        const int prev=ageN*480,now=prev+480;
        Context c{prev,Excavation,1,0,0,{i,ageN,t,1}};
        if(act(b,c,Stow,fee)!=Ok||fee)return 1;
        c.Pick={j,ageN,m,2};
        if(act(b,c,Stow,fee)!=Ok||fee)return 2;
        c.PlaceId=University;
        if(act(b,c,Deposit,fee)!=Ok||count(b)||fee!=1300)return 3;
        const int wallet=fee;
        const int rev=b.Revision;
        // The paired archive relation here is i/j. k has no archive entry.
        c={now,Excavation,0,0,wallet,{k,ageN,t,3}};
        if(act(b,c,Stow,fee)!=Ok||count(b)!=1||fee||b.Revision!=rev+1)return 4;
        ZGAssay::Lot lot;
        lot.Number=5;
        ZGAssay::Card tray{};
        auto check=[&](Core candidate,int expected,int axis){
            Notes before=b;
            auto exact=Gate::Test(b,candidate,now,wallet,false);
            if(exact!=expected||!same(b,before))return false;
            Context stow{now,Excavation,0,0,wallet,candidate};
            fee=42;
            if(act(b,stow,Stow,fee)!=exact||fee||wallet!=1300)return false;
            if(expected!=Ok){
                if(!same(b,before))return false;
            }else{
                if(count(b)!=2||b.Two.Batch!=candidate.Batch||b.Two.Line!=candidate.Line||
                        b.Two.Face!=candidate.Face||b.Two.Rock!=candidate.Rock||b.Revision!=before.Revision+1||
                        b.Result||b.Ready||b.Journal!=before.Journal||b.One.Batch!=3)return false;
            }
            ++counts[axis];return true;
        };
        auto match=Gate::Candidate(lot,tray,k,m,now,8);
        if(match.Face!=ageN+1||match.Line!=m||match.Batch!=9||!check(match,Different,0))return 5;
        tray={4,t,ageN,prev,prev+10,false,false};
        auto old=Gate::Candidate(lot,tray,i,m,now,5);
        if(old.Face!=ageN||old.Line!=t||old.Batch!=4||!check(old,NewFace,1))return 6;
        tray.Read=true;
        if(!check(Gate::Candidate(lot,tray,j,m,now,5),NewFace,4))return 7;
        lot.Phase=ZGAssay::Sample;lot.Line=m;lot.Rock=i;lot.Lease=ageN;
        if(!check(Gate::Candidate(lot,tray,i,t,now,8),NewFace,5))return 8;
        tray.Spent=true;
        auto good=Gate::Candidate(lot,tray,j,m,now,8);
        if(good.Face!=ageN+1||Gate::Test(b,good,now,wallet,true)!=Gate::Used)return 9;
        if(!check(good,Ok,2))return 10;
        if(!check(match,Full,3)||!check(old,Full,6))return 11;
        if(b.One.Rock!=k||b.Two.Rock!=j||b.Journal!=1||b.Latest!=which(i,j))return 12;
        ++counts[7];
    }
    return 0;
}
"""
def main():
    assert __debug__
    original=source()
    headers=[original]+[(HERE/n).read_text('utf8')for n in ('district.h','strata.h','sample_rule371.inl')]
    code='\n'.join(headers)+'\n'+CHECK
    with tempfile.TemporaryDirectory(prefix='ZG-sample371-')as folder:
        p=Path(folder)/'test.cpp';p.write_text(code,'utf8')
        lib=ct.CDLL(str(compile_kernel(Path(folder),p)))
        try:
            values=(I*8)()
            rc=lib.trial(values)
            assert not rc and list(values)==[24*7*7*12]*8,(rc,list(values))
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(lib._handle)
            else:_ctypes.dlclose(lib._handle)
    return dict(trials=values[7],checks=sum(values[:7]),sameRock=values[0],oldLayer=values[1],accepted=values[2],
        full=values[3],cardRead=values[4],active=values[5],repeat=values[6],source=hashlib.sha256(code.encode()).hexdigest())
if __name__=='__main__':print(json.dumps(main()))
