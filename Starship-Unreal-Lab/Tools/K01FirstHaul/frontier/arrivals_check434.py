"""Replay the three real receipt streams in alternative orders in memory.
This is a reconciliation test, not the creation of NPC ships on the co-op host.
The shared quay and the independent district do not share a wallet or clock.
"""
from itertools import permutations
from pathlib import Path
import ctypes as ct
import _ctypes
import json
import sqlite3
import sys
import tempfile
from native import HERE, compile_kernel

sys.path.insert(0,str(HERE.parents[2]/"Server"))
import joint_market

BRIDGE=r"""
#include "district.h"
#include "arrivals434.h"
#if defined(_WIN32)
#define EXPOSE extern "C" __declspec(dllexport)
#else
#define EXPOSE extern "C" __attribute__((visibility("default")))
#endif
EXPOSE int barge(int* data){
    using namespace ZGRegion;
    State s{};
    s.Qty[MineOre]=20; s.Held[HubOre]=8;
    s.Qty[MineFood]=8; s.Qty[FarmParts]=8; s.Qty[MineParts]=10;
    s.Moving[0]=dispatch(s,0);
    if(!sound(s)||s.Moving[0].Road!=Concentrate||s.Moving[0].Units!=4)return 1;
    data[0]=s.Qty[MineOre];data[1]=inbound(s,HubOre);data[2]=s.Qty[HubOre];
    auto previous=s;
    Activity a{};
    if(!advance(s,1,a))return 2;
    data[3]=s.Qty[HubOre];data[4]=a.Made[Hub];
    ZGIntake434::landings(previous,a,[&](int actor,int bin,int from,int n){
        if(actor==0&&bin==HubOre){data[5]=from;data[6]=n;}
    });
    return 0;
}
EXPOSE int mark(int prior,int upto,int before,int after,int* last){
    const auto receipt=ZGIntake434::compare(prior,upto,before,after,4,1,*last);
    return receipt.Received*(receipt.Filled?1:-1);
}
"""


def signed():
    # Same contract id deliberately used by different owners. Only a verified
    # receipt for that pilot clears its reservation.
    with tempfile.TemporaryDirectory() as tmp:
        db=sqlite3.connect(Path(tmp)/'shared.db')
        try:
            q=joint_market.Quay(db,lambda:120)
            port="haven"
            with db:
                q.change(port,"ore",-12)
                for pilot in ("self","peer"):
                    route=("mine_surface",port,None,4,None)
                    for stage in ("register","load","pay"):
                        q.freight(pilot,"BR-001",route,stage,"slip-"+pilot if stage=="pay" else None)
                assert q.row(port,"ore")[:2]==(0,8)
                assert not q.arrivals.page("self",port,dict(mine=True,before=0))["entries"]
                for pilot in ("peer","self","peer"):
                    assert q.landed(pilot,port,dict(receipt="slip-"+pilot,upto=4))==4
                assert q.row(port,"ore")[:2]==(8,0)
                records=q.arrivals.page("self",port,dict(mine=False,before=0))["entries"]
                assert len(records)==2 and records[1]["filled"] and not records[1]["mine"]
                assert records[0]["mine"] and not records[0]["filled"]
                return records
        finally:db.close()


def through_wharf(actors, units):
    """Check the order again through real shared storage, including a restart.
    The third carrier here drives a test pilot with cargo measured on the NPC
    route. No NPC logins or bridge to a personal save exist in production.
    """
    with tempfile.TemporaryDirectory() as tmp:
        store=Path(tmp)/"wharf.db"
        db=sqlite3.connect(store)
        port="haven"
        try:
            q=joint_market.Quay(db,lambda:120)
            with db:
                q.change(port,"ore",-12)
                for carrier in actors:
                    route=("mine_surface",port,None,units[carrier],None)
                    for mode in ("register","load","pay"):
                        q.freight(carrier,"BR-001",route,mode,"r-"+carrier if mode=="pay" else None)
                assert q.row(port,"ore")[:2]==(0,12)
                assert not q.arrivals.page("self",port,dict(before=0,mine=False))["entries"]
            for i,carrier in enumerate(actors):
                with db:
                    assert q.landed(carrier,port,dict(receipt="r-"+carrier,upto=units[carrier]))==4
                    assert q.row(port,"ore")[:2]==(4+4*i,8-4*i)
            db.close()
            db=sqlite3.connect(store)
            q=joint_market.Quay(db,lambda:120)
            with db:
                for carrier in actors:
                    assert q.landed(carrier,port,dict(receipt="r-"+carrier,upto=units[carrier]))==4
                assert q.row(port,"ore")[:2]==(12,0)
                def view(mine):
                    page=q.arrivals.page("self",port,dict(before=0,mine=mine))
                    assert not page["earlier"]
                    return list(reversed(page["entries"]))
                all_rows=view(False)
                assert [(r["before"],r["after"],r["filled"]) for r in all_rows]==[(0,4,True),(4,8,False),(8,12,False)]
                assert len(set(r["ticket"] for r in all_rows))==3
                own=view(True)
                assert own==[all_rows[actors.index("self")]] and own[0]["mine"]
                assert sum(r["mine"] for r in all_rows)==1
                assert own[0]["total"]==own[0]["qty"]==4
                return dict(stock=12,held=0,personal=own[0]["total"],first=own[0]["filled"],
                            personalTicket=own[0]["ticket"],rows=all_rows)
        finally:
            db.close()


def replay(api):
    records=signed()
    delta={("self" if t["mine"] else "peer"):t["qty"] for t in records}
    data=(ct.c_int*7)()
    assert api.barge(data)==0 and list(data)==[16,4,0,0,4,0,4], list(data)
    delta['shuttle']=data[6]
    cases=[]
    for actors in permutations(delta):
        bins=0
        acknowledgments={}
        last=ct.c_int(-1)
        history=[]
        for actor in (*actors,actors[1]):
            upto=delta[actor]
            prior=acknowledgments.get(actor,0)
            after=bins+max(0,upto-prior)
            movement=api.mark(prior,upto,bins,after,ct.byref(last))
            if movement:
                history.append(dict(source=actor,stock=[bins,after],units=abs(movement),first=movement>0))
                acknowledgments[actor]=upto
            bins=after
        own=[d["units"] for d in history if d["source"]=="self"]
        first=[d["source"] for d in history if d["first"]]
        assert len(history)==3 and bins==12 and first==[actors[0]] and own==[4]
        assert [h["stock"] for h in history]==[[0,4],[4,8],[8,12]]
        book=through_wharf(actors,delta)
        assert book["first"]==(actors[0]=="self")
        cases.append(dict(order=actors,replayed=actors[1],history=history,sharedReplay=book,
                          me=own,final=bins,wrongIfNet=bins-0))
    return dict(kind="offline-permutations",quay=records,
                district=dict(origin=[20,data[0]],enRoute=data[1],opening=data[2],
                              closing=data[3],production=data[4],accepted=data[6]),
                cases=cases)


def run():
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        src=tmp/"arrivals.cpp"
        src.write_text(BRIDGE.replace('#include "', '#include "' + HERE.as_posix()+'/'),encoding="utf8")
        api=ct.CDLL(str(compile_kernel(tmp,src)))
        try:return replay(api)
        finally:
            if sys.platform=='win32':_ctypes.FreeLibrary(api._handle)
            else:_ctypes.dlclose(api._handle)


if __name__=="__main__":
    print(json.dumps(run(),indent=2))
