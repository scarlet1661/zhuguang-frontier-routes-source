"""T0066. Price, disclosure, repeated sale and mine recovery on the compiled selection."""
import _ctypes
import ctypes as ct
import hashlib
import json
from pathlib import Path
import sys
import tempfile
from native import HERE, compile_kernel

TEST = r"""
namespace S=ZGStrata;
namespace A=ZGAtlas;
namespace R=ZGRegion;
static bool same(const S::Notes& a,const S::Notes& b){return !std::memcmp(&a,&b,sizeof(a));}
#ifdef _WIN32
extern "C" __declspec(dllexport)
#else
extern "C"
#endif
int trial(int* n){
    int fee=0;
    for(int i=0;i<4;++i)for(int j=0;j<4;++j)if(i!=j)
    for(int x=1;x<=7;++x)for(int y=1;y<=7;++y){
        S::Notes book;
        A::View atlas;
        atlas.North=i%2==0;
        const bool relevant=i%2==j%2;
        const int k=S::which(i,j),mask=(1<<i)|(1<<j);
        for(int f=0;f<6;++f){
            S::Context c{480*f+1,S::Excavation,1,1,575,{i,f,x,10*f+1}};
            if(S::act(book,c,S::Stow,fee)!=S::Ok||fee)return 1;
            const auto raw=FResearch391::Estimate(book,c.At,c.Money,false);
            const auto no=FResearch391::Estimate(book,c.At,c.Money,true);
            if(raw.Cash!=(f?0:1000)||raw.Grants||raw.Filed||raw.Reason!=(f?S::Pair:S::Ok)||
               no.Cash||no.Exclusive||no.Reason!=S::Unread)return 2;
            S::Notes one=book;
            c.PlaceId=S::University;
            if(S::act(one,c,S::Deposit,fee)!=raw.Reason||fee!=raw.Cash||one.Grant!=book.Grant)return 3;
            if(f&&!same(one,book))return 4;
            ++n[0];
            c.PlaceId=S::Excavation;c.Pick={j,f,y,10*f+2};
            if(S::act(book,c,S::Stow,fee)!=S::Ok||fee)return 5;
            const auto samples=FResearch391::Estimate(book,c.At,c.Money,false);
            if(samples.Cash!=(f?260:1300)||samples.Filed||samples.Grants)return 6;
            if(S::act(book,c,S::Prepare,fee)!=S::Ok||fee)return 7;
            c.At+=9;
            for(bool sell:{false,true}){
                const auto busy=FResearch391::Estimate(book,c.At,c.Money,sell);
                if(busy.Cash||busy.Reason!=S::Busy)return 8;
            }
            if(S::act(book,c,S::Compare,fee)!=S::Ok||fee||!book.Result)return 9;
            const auto kept=book;
            const auto local=A::cabin(atlas,book);
            if((local.Agree+local.Differ)!=(relevant?f+1:0)||
               (relevant&&(local.Last.Office||local.Last.Lead.Batch!=book.One.Batch)))return 10;
            if(atlas.News.Agree+atlas.News.Differ!=(relevant?f:0)||atlas.Bought||atlas.Shared!=f)return 11;
            ++n[1];
            auto prior=atlas;
            for(bool sell:{true,false}){
                const auto q=FResearch391::Estimate(book,c.At,c.Money,sell);
                const int expect=sell?820:f?460:1500;
                if(!same(kept,book)||q.Reason!=S::Ok||q.Cash!=expect||q.Grants!=int(!sell)||
                   q.Filed==sell||q.Exclusive!=sell||q.Bulletin!=(!sell&&relevant))return 12;
                const auto overflow=FResearch391::Estimate(book,c.At,2147483647-expect+1,sell);
                if(overflow.Cash||overflow.Reason!=S::Funds||overflow.Grants)return 13;
                auto paid=kept;
                int op=sell?S::Licence:S::Deposit;
                c.PlaceId=sell?S::University:S::Pit;
                if(S::act(paid,c,op,fee)!=S::Move||fee||!same(paid,kept))return 14;
                c.PlaceId=sell?S::Pit:S::University;
                if(S::act(paid,c,op,fee)!=S::Ok||fee!=expect||paid.Grant!=f+int(!sell)||
                   paid.Journal!=f+1||paid.Exclusive!=int(sell)||paid.Public!=f+int(!sell)||
                   paid.Entries[k].Pay!=fee||paid.Latest!=k||S::count(paid)||paid.Result)return 15;
                auto once=paid;
                auto seen=prior;
                for(bool retry:{false,true}){
                    A::record(seen,paid.Revision,paid.Entries[k]);
                    c.PlaceId=retry?S::Pit:S::University;
                    if(S::act(paid,c,retry?S::Licence:S::Deposit,fee)==S::Ok||fee||!same(once,paid))return 16;
                    ++n[4];
                }
                if(seen.Bought!=int(sell)||seen.Shared!=f+int(!sell)||
                   seen.PublicMask!=((f||!sell)?mask:0)||seen.PrivateMask!=(sell?mask:0))return 17;
                if(relevant&&(seen.Own.Last.Office!=op||seen.Own.Last.Lead.Batch!=kept.One.Batch))return 18;
                if(sell){
                    if(std::memcmp(&seen.News,&prior.News,sizeof(seen.News)))return 19;
                    if(f&&relevant)++n[5];
                }else if(relevant&&(seen.News.Last.Office!=op||seen.News.Last.Lead.Batch!=kept.One.Batch))return 20;
                auto indexed=seen;
                indexed.Index=1;
                for(int r:{i,j})for(bool lab:{false,true}){
                    auto clue=A::preview(indexed,r,f,x,lab);
                    if(clue.Price!=(sell?ZGAssay::face(r,f,x).Fee:0))return 21;
                    if((clue.Lo>=0)!=bool(lab&&(f||!sell))||A::preview(seen,r,f,x,lab).Lo!=-1)return 22;
                }
                if(!sell){
                    book=paid;atlas=seen;
                    c.PlaceId=S::Pit;c.Money=239;
                    if(S::act(paid,c,S::BackWorks,fee)!=S::Funds||fee||!same(once,paid))return 23;
                    c.Money=240;
                    if(S::act(paid,c,S::BackWorks,fee)!=S::Ok||fee!=-240||paid.Grant!=f||paid.Support!=4)return 24;
                    R::State region;
                    R::Activity shift;
                    if(S::recover(paid,region,shift))return 25;
                    shift.Made[R::Mine]=6;
                    region.Held[R::MineOre]=36;
                    if(S::recover(paid,region,shift)||paid.Support!=4||region.Qty[R::MineOre])return 26;
                    region.Held[R::MineOre]=0;
                    for(int l=0;l<5;++l){
                        shift.Made[R::Mine]=6;
                        if(S::recover(paid,region,shift)!=(l<4))return 27;
                    }
                    if(paid.Support||paid.Made!=4||region.Qty[R::MineOre]!=4)return 28;
                }
                ++n[sell?3:2];
            }
        }
    }
    return 0;
}
"""


def run(tag):
    assert __debug__ and tag.isdigit()
    root=HERE.parents[2]/'Automation/Evidence/K01FirstHaul'/f'crossing{tag}-play/selection'
    raw=(root/'WayfarerEconomy.h').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='4a4f8d79deba478b26c9757932e0c28866c9907e7065296d55145b6cc556f179'
    header=raw.decode('utf-8-sig')
    chunks=[header.split('#define ZG_'+name+'_1')[1].split('#endif')[0]
            for name in ('ASSAY','DISTRICT','STRATA','OBSERVATORY')]
    q=(HERE/'quote391.inl').read_text('utf8').strip()
    hud=(root/'WayfarerWorkbench298.inl').read_text('utf-8-sig')
    # Nested within a C++ class in the client. Ignore outer indentation only.
    assert '\n'.join(x.strip() for x in hud.splitlines()).count('\n'.join(x.strip() for x in q.splitlines()))==1
    code='\n'.join(['#include <initializer_list>','#include <cstring>',*chunks,q,TEST])
    with tempfile.TemporaryDirectory(prefix='ZG-offer391-') as temp:
        p=Path(temp)/'trial.cpp'
        p.write_text(code,'utf8')
        lib=ct.CDLL(str(compile_kernel(p.parent,p)))
        try:
            result=(ct.c_int*6)()
            rc=lib.trial(result)
            n=12*7*7*6
            assert rc==0 and list(result)==[n,n,n,n,n*4,4*7*7*5],(rc,list(result))
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(lib._handle)
            else:_ctypes.dlclose(lib._handle)
    return dict(zip(('single','hold','public','exclusive','resale_denied','old_news_preserved'),result),
                version=tag,source=hashlib.sha256(code.encode()).hexdigest())


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1])))
