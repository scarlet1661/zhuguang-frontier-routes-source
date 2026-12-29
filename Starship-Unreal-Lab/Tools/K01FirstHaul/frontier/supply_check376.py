"""T0036. Replay the accepted schedules against the actual selected food and traffic rules."""
import _ctypes, ctypes as c, hashlib, json, tempfile, sys
from pathlib import Path
from native import compile_kernel,State,Activity,ROADS
HERE=Path(__file__).resolve().parent
OUT=HERE.parents[2]/'Automation/Evidence/K01FirstHaul'
ORIGINAL=OUT/'tests/audit301-20261226/choices.json'
TARGET=(16,24,26,8,16,10,8,18)
def digest(raw):return hashlib.sha256(raw.encode()).hexdigest()
def part(src,start,end):
    pos=src.index(start)
    return src[pos:src.index(end,pos)]
def run(tag):
    assert __debug__ and tag.startswith('crossing') and tag[8:].isdigit()
    receipt=json.loads(ORIGINAL.read_bytes())
    folder=OUT/(tag+'-play')
    src=(folder/'selection/WayfarerEconomy.cpp').read_text('utf-8-sig')
    live=json.loads((folder/'inputs.json').read_bytes())
    assert digest(src)==live['inputs']['WayfarerRuntime/Private/WayfarerEconomy.cpp'] and not live['observer']
    rules=part(src,'#ifndef ZG_DISTRICT_1','#endif')+'#endif\n'
    assert digest(rules)==receipt['sha256']['ZG_DISTRICT_1']
    assert rules in (HERE/'district.h').read_text('utf8')
    # Exact non-Slate functions used by DistrictWord. Keep no binary after this test.
    text=rules+(HERE/'district_bridge.cpp').read_text('utf8').replace('#include "district.h"','')
    text+=part(src,'constexpr int Ahead=','constexpr int Lot[')
    text+=part(src,'static bool full(State x,int bin)','static bool heard(')
    text+=part(src,'static int spared(const State&','// Why the port')
    text+="""
DISTRICT_EXPORT int call_risk(State *s,int away){return spared(*s,Produce,4,away?4:0,away!=0);}
DISTRICT_EXPORT int tight(State *s,int bin){return full(*s,bin);}
"""
    with tempfile.TemporaryDirectory(prefix='food-') as td:
        source=Path(td)/'copy.cpp';source.write_text(text,encoding='utf8')
        api=c.CDLL(str(compile_kernel(Path(td),source)))
        try:
            def replay(off,late):
                x=State(TARGET);a=Activity()
                flow=[0]*3;miss=[0]*3;sent=got=ship=trips=transit=0
                detail=[];proof=hashlib.sha256()
                for t in range(1,3001):
                    food=x.qty[2];farm=x.qty[4]
                    assert api.region_step(t,c.byref(x),c.byref(a))
                    for i in range(3):
                        flow[i]+=int(a.eaten[i]<a.need[i]);miss[i]+=a.need[i]-a.eaten[i]
                    moved=tuple((z.road,z.units) for z in x.moving)
                    local=sum(un for road,un in moved if road==3)
                    ship+=local
                    assert food+sum(z.units for z in a.landed if z.road==3)-a.eaten[0]==x.qty[2]
                    assert farm+a.made[1]-a.eaten[1]-sum(un for road,un in moved if road in (2,3))==x.qty[4]
                    at=x.qty[2];take=int(bool(off and t%8==off%8 and api.region_room(2,c.byref(x))>=4 and x.qty[4]>=10))*4
                    risk=0
                    if take:
                        risk=api.call_risk(c.byref(x),1)
                        x.qty[4]-=take;sent+=take;trips+=1
                    post=transit if late else take
                    loss=api.call_risk(c.byref(x),0) if post else 0
                    x.qty[2]+=post;got+=post;transit=take if late else 0
                    assert got+transit==sent
                    assert all(z>=0 for z in x.qty)
                    proof.update(bytes(x)+bytes(a))
                    if t<=48:detail.append(dict(turn=t,before=at,after=x.qty[2],ships=moved,take=take,post=post,
                            foodIn=local,need=a.need[0],given=a.eaten[0],warningAtLoad=risk,warningAtSale=loss))
                stats=dict(offset=off,moves=trips,hubBelow=flow[0],farmBelow=flow[1],mineBelow=flow[2],
                      hubMissing=miss[0],farmMissing=miss[1],mineMissing=miss[2])
                if not late:assert stats==receipt['food'][off],stats
                assert sent==375*4*bool(off) and trips==375*bool(off)
                final=got
                if transit: # Last trip arrived outside the measured period. Do not count its meal.
                    assert api.region_step(3001,c.byref(x),c.byref(a))
                    assert api.region_room(2,c.byref(x))>=transit
                    anchor=x.qty[2]
                    x.qty[2]+=transit
                    final+=x.qty[2]-anchor
                assert final==sent
                return dict(**stats,departed=sent,posted=got,inFlight=transit,settled=final,ships=ship,trace=proof.hexdigest()),detail
            def verify(mode,u,v,turn):
                table=[replay(i,mode)for i in range(9)]
                m,n=table[u][1],table[v][1]
                split=next(p for p,q in zip(m,n)if p['ships']!=q['ships'])
                assert split['turn']==turn and split['foodIn']==0 and n[turn-1]['foodIn']==6
                assert m[turn-2]['warningAtSale']==6,(m[turn-2],n[turn-2])
                assert m[turn+2]['given']<m[turn+2]['need']==n[turn+2]['given']
                return {'summary':[row[0] for row in table],'fork':{u:m[turn-3:turn+3],v:n[turn-3:turn+3]}}
            s=State();s.qty[1]=93
            assert api.tight(c.byref(s),1)==0
            s.qty[1]=94
            assert api.tight(c.byref(s),1)==1
            s.shift=7
            assert api.tight(c.byref(s),1)==0
            report=dict(build=tag,source=live['gameSourceHash'],rules=digest(rules),audit=verify(False,2,3,35),
                        nextShift=verify(True,7,8,25),workshop=True)
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(api._handle)
            else:_ctypes.dlclose(api._handle)
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':run(*sys.argv[1:])
