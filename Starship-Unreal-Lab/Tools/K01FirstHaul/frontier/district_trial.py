"""One isolated UE pilot watches a cross-port public project complete.
Three other identities use the published district gateway. Only their travel
and the market clock are stepped. No fabricated inventory or completed work."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys
import uuid

from through_trial import CrewClient, Desk, Market, M, SLOT, load, store, OUT
from district_host import running
from room_entry import district_pilot

H="haven"


def verify_appearance(directory):
    """Model area only, excluding title, counts and reading bars at 720p.
    A valid replicated JSON snapshot cannot excuse a missing Slate draw call."""
    from PIL import Image
    import numpy as np
    def read(name):
        with Image.open(directory/(name+'.png')) as im:
            assert im.size==(1280,720)
            return np.asarray(im.convert('RGB').crop((237,175,791,422)),dtype=np.int16)
    empty,own,split,online=map(read,('empty','own','together','open'))
    def changed(old,new):
        return int((np.max(np.abs(new-old),axis=-1)>48).sum())
    total=int((empty[:,:,0]>117).sum())
    ownL=changed(empty[:,:272],own[:,:272])
    ownR=changed(empty[:,283:],own[:,283:])
    splitL=changed(own[:,:272],split[:,:272])
    splitR=changed(own[:,283:],split[:,283:])
    opening=changed(split,online)
    result=dict(structure=total,firstLeft=ownL,firstRight=ownR,secondLeft=splitL,
                secondRight=splitR,opened=opening)
    print("depot pixels",result,flush=True)
    assert total>3100 and ownL>1000 and ownL>ownR*2,result
    assert min(splitL,splitR)>520 and opening>1900,result
    return result


def exercise_shifts(t,c,crew,advance,capture,initial,version):
    dispatch=version>=277
    # This pilot bought real ore before it ran out. A second, independent
    # captain at Stone brings an ordinary bill into the same public call.
    def arriving(b):
        return next((x for x in b.get('relief',{}).get('calls',[]) if x['port']==H),{})
    def expect(pred):return t.read(lambda b:pred(arriving(b)))
    t.click('港口现货',exact=True)
    t.click('矿料持有')
    for _ in range(3):t.click('+',exact=True)
    t.click('买入   4 U')
    order=t.read(lambda b:b['ore']['buying']==4)
    balance=initial["parts"]["pilot_balance"]-initial["ore"]["ask"]*4
    assert order["parts"]["pilot_balance"]==balance
    advance(9)
    t.read(lambda b:b['ore']['held']==4)
    t.click('共建',exact=True)
    advance(40*120)
    dry=expect(lambda x:x.get('short')==48)
    assert dry['relief']['stock']['units']==4
    capture("dry","启明港补班","上料")
    t.click('−',exact=True)
    t.click('上料   2 U')
    expect(lambda x:x.get('ready')==2)
    t.click('上料   2 U')
    held=expect(lambda x:x.get('ready')==4)
    assert held['ore']['held']==0 and arriving(held)['share']['units']==4
    rider,k,z=crew[2]
    rider.drop(k,z,0,M,2)
    rider.ship(k,"accept","mine_ore","BR-002")
    plan=rider.board(k,M)["relief"]["haul"]
    assert plan["units"]==12 and plan["port"]==H
    reply=rider.act(k,"help-home","relief_haul",port=M,job=plan["job"],units=plan["units"],batch=plan["batch"])
    assert reply['count']==12
    rider.ship(k,"load","mine_ore","BR-002")
    rider.drop(k,z,120,"",2)
    rider.drop(k,z,126,"",2,transfer=True)
    rider.pose(k,"",(0,0,-130),serial=2)
    enroute=expect(lambda x:x.get("due")==12 and (not dispatch or x.get("flying")==12))
    assert arriving(enroute)["short"]==32 and arriving(enroute)["ready"]==4
    capture("both","在途","架上")
    rider.pose(k,serial=2)
    receipt=rider.ship(k,"deliver","mine_ore","BR-002")
    assert receipt['net']==1827
    for upto in (4,8,12):
        post=dict(receipt=receipt["receiptId"],upto=upto)
        assert rider.pose(k,serial=2,landed=post)["landed"]==upto
    landed=expect(lambda x:x.get("ready")==16 and not x["due"])
    assert arriving(landed)["crew"]==2 and not landed["parts"]["held"]
    capture("fed","已送达" if version>=278 else "送料","2人")
    advance(120)
    spinning=expect(lambda x:x.get("made")==6)
    assert arriving(spinning)["ready"]==4 and spinning["parts"]["held"]==6
    advance(120)
    paid=expect(lambda x:x.get("made")==8)
    assert not arriving(paid)["ready"] and arriving(paid)["share"]["kept"]==6
    assert paid["parts"]["held"]==6 and paid["parts"]["pilot_balance"]==balance
    rider.pose(k,serial=2,landed=post)
    mine=rider.board(k,H)
    assert arriving(mine)["share"]["kept"]==6 and mine["parts"]["held"]==6
    assert rider.ship(k,"deliver","mine_ore","BR-002")["receiptId"]==receipt["receiptId"]
    assert (arriving(paid)["toPilots"],arriving(paid)["toPort"])==(12,12)
    capture("finished","船长入库","港口入库","分到")
    results=dict(pilotPaid=balance,shipmentCR=receipt['net'],depot=initial["depot"]["pilots"])
    for name,b in (("dry",dry),("reserved",enroute),("received",landed),("working",spinning),("done",paid)):
        results[name]=arriving(b)
    results["returnPilot"]=arriving(mine)['share']
    # The work fed Haven; time rolls on. Stone is now the one calling.
    # Use the actual order picker and the in-game binding, not a pre-signed bill.
    advance(20*120)
    def ridge(b):return next((r for r in b.get("relief",{}).get("calls",[]) if r["port"]==M),{})
    need=t.read(lambda b:ridge(b).get("short")==18 and not arriving(b))
    capture("reverse","石脊矿港补班","接运备件")
    t.click("接运备件委托")
    t.click("接取委托")
    t.wait(lambda s:s["stage"]=="loading","signed",15)
    offer=t.read(lambda b:b.get("relief",{}).get("haul",{}).get("units")==8)
    snap=c.action("state","quay")
    t.photo("waybill")
    assert sum(snap["slot"])==0 and not snap["busy"]
    assert "待装8U" in "".join(snap["words"]).replace(" ",""),snap["words"]
    if version>=279:
        assert offer["relief"]["haul"]["good"]=="parts"
        label="石脊矿港补班 · 可留 8 U · 预计分 8 U 矿料" if version>=287 else "石脊矿港补班 · 预计分 8 U 矿料"
        t.click(label,exact=True)
    else:
        t.click("石脊矿港缺这批货")
    capture("reserve","留给工厂")
    t.click("留给工厂")
    booked=t.read(lambda b:ridge(b).get("due")==8)
    assert ridge(booked)["short"]==10 and ridge(booked)["ready"]==0
    assert booked["parts"]["pilot_balance"]==balance
    assert ridge(booked)["share"]["phase"]=="due" and not ridge(booked)["share"]["used"]
    if dispatch:
        assert ridge(booked)["awaiting"]==8 and not ridge(booked)["flying"]
        capture("promised","已留位","待装","查看待装货物",
                "留位至签单后第10班末" if version>=396 else "留位剩余")
        if version>=278:
            words="".join(c.action("state","quay")["words"]).replace(" ","")
            assert "最早一班剩余" not in words and "缺料保留" not in words
        t.click("查看待装货物")
    else:
        capture("promised","在途","留位")
        t.click("委托2",exact=True)
    t.click("一键装货")
    t.wait(lambda s:s["busy"],"lift",15)
    t.wait(lambda s:not s["busy"] and sum(s["slot"])==8,"seated",80)
    loaded=c.action("state","quay")
    t.photo("aboard")
    assert loaded["slot"][0]==8 and not loaded["credits"]
    assert "待装" not in "".join(loaded["words"]) and "在舱" in loaded["words"],loaded["words"]
    if dispatch:
        assert "个人余额" in loaded["words"]
        t.click("联营货栈",exact=True)
        t.click("共建",exact=True)
        manifest=t.read(lambda b:ridge(b).get("share",{}).get("dispatch")=="apron")
        assert ridge(manifest)["awaiting"]==8 and not ridge(manifest)["flying"]
        capture("loaded-at-dock","已装船","已留位")
    results.update(reverse=ridge(need),newBill=offer["relief"]["haul"],
                   posted=ridge(booked),slotBooked=snap["slot"],slotLoaded=loaded["slot"])
    store(c.target/"relief.json",results)
    print("district shifts",results['done'],flush=True)
    return results

def pilots(stack,root,rev):
    """One authority, a seat and up to three other pilots on real district gateways."""
    lane,invite=stack.enter_context(running(root/"authority.db","127.0.0.1",rev,local=True))
    with lane.lock:
        epoch=lane.db.execute("SELECT epoch FROM quay_clock").fetchone()[0]
        now=[epoch+12]
        lane.quay.clock=lambda:now[0]
    def advance(n):
        with lane.lock:now[0]+=n
    def resident(slot):
        ctx=district_pilot(root,rev,'ZG2-'+invite[4:],str(slot))
        visitor,port,profile=stack.enter_context(ctx)
        return visitor,port,(profile/"lane-pilot.key").read_text("ascii")
    _,port,first=resident(1)
    crew={}
    def join(slot):
        proxy,_,key=resident(slot)
        q=Market()
        q.g=proxy;q.seq={};q.session={}
        q.connect(key)
        q.pose(key)
        crew[slot]=[q,key,None]
    def pulse():
        for q,k,z in crew.values():
            if z is None:q.pose(k)
            else:q.drop(k,z,0,M)
    def contribute(slot,n):
        q,k,z=crew[slot]
        where,item=(H,"parts") if z is None else (M,"ore")
        pulse()
        state=q.board(k,where)
        assert n<=state["depot"]["space"]
        bought=q.deal(k,"buy-"+where,units=n,good=item,port=where,rev=state[item]["revision"])
        advance(2*n+1)
        pulse()
        state=q.board(k,where)
        assert state[item]["held"]==n and not state[item]["buying"]
        done=q.act(k,"give-"+where,"build_depot",port=where,good=item,units=n,revision=state["depot"]["revision"])
        assert done["net"]==n*state["depot"]["price"]-bought["total"]
    def fly(slot):
        q,k,_=crew[slot]
        for phase in ("accept","load"):q.ship(k,phase)
        q.pose(k,"",(0,0,-30))
        q.pose(k,"",(0,0,-100),transfer=True)
        pad=q.drop(k,180,120)["clearance"]
        assert pad["phase"]=="assigned"
        z=pad["offsetZ"]
        q.drop(k,z,30)
        assert q.drop(k,z,0,M)["clearance"]["phase"]=="docked"
        ack=q.ship(k,"deliver")
        assert q.drop(k,z,0,M,landed={"receipt":ack["receiptId"],"upto":8})["landed"]==8
        crew[slot][2]=z
    return port,first,crew,advance,join,pulse,contribute,fly


def seated(stack,version,run,port,first):
    c=CrewClient(version,run,run,720,3,timeout=225,joint_port=port)
    assert not any(c.user.iterdir())
    target=c.user/SLOT
    assert target.resolve()==target
    target.parent.mkdir(parents=True)
    sample=load(OUT/'profiles/co205-d6d3f8a'/SLOT)
    assert json.loads(sample["payload"])["flight"]["dock"]==H
    store(target,sample)
    token=c.user/"lane-pilot.key"
    token.write_text(first,"ascii")
    stack.callback(token.unlink,missing_ok=True)
    t=Desk(stack.enter_context(c))
    stack.callback(c.deferred.clear)
    return t,c


def run(version):
    assert version.startswith("crossing") and int(version[8:])>=271
    run="district"+version[8:]+"-"+uuid.uuid4().hex[:6]
    print(run,flush=True)
    with TemporaryDirectory(dir=OUT,prefix="residents-") as td, ExitStack() as stack:
        root=Path(td).resolve()
        rev="test-"+version
        port,first,crew,advance,join,pulse,contribute,fly=pilots(stack,root,rev)
        t,c=seated(stack,version,run,port,first)
        photos={}
        def capture(name,*expected):
            t.pause(.46)
            frame=c.action("state","quay")
            b=frame["quay"]
            words=frame.get("words",[])
            buttons=[x["text"] for x in frame["menu"] if x["on"]]
            photos[name]=dict(status=b["depot"],cash=b["parts"]["pilot_balance"],
                              stock=b["parts"]["held"],capacity=b["parts"]["capacity"],
                              buttons=buttons,words=words)
            store(c.target/"works.json",photos)
            print(name,b["depot"]["revision"],b["depot"]["pilots"],b["parts"]["pilot_balance"],flush=True)
            t.photo(name)
            body=" ".join(words+buttons).replace(" ","")
            for value in expected:assert value.replace(" ","") in body,(value,words,buttons)
            return b
        b=t.open()
        assert b["depot"]["budget"]==972 and b["parts"]["capacity"]==96
        price=b["parts"]["ask"]
        t.click("共建",exact=True)
        capture("empty","两港周转库","选购备件")
        t.click("选购备件")
        capture("order","买入")
        t.click("买入   ")
        b=t.read(lambda b:b['parts']['buying']==4)
        assert b["parts"]["pilot_balance"]==600-4*price
        t.click("共建",exact=True)
        capture("inbound","正入仓")
        advance(9)
        t.read(lambda b:b["parts"]["held"]==4)
        for _ in range(3):t.click("+",exact=True)
        capture("ready","交付4U","368")
        t.click("交付")
        done=t.read(lambda b:b["depot"]["mine"]==4)
        assert done["parts"]["held"]==0 and done["depot"]["paid"]==368
        assert done["parts"]["pilot_balance"]==600-4*price+368
        capture("own","个人份额已满")
        if int(version[8:])>=275:
            assert not any(x.startswith(('选购','设航至','交付','查看挂单')) for x in photos['own']['buttons'])
        # No tab changes or re-opening after our handoff.
        for slot in (2,3,4):join(slot)
        contribute(2,2)
        fly(2)
        fly(3)
        assert crew[2][2]!=crew[3][2]
        contribute(2,2)
        t.read(lambda b:b["depot"]["ore"]==2 and b["depot"]["present"]==4)
        stage=capture("together","6/6","2/6","2人共建")
        assert stage["depot"]["budget"]==280 and stage["parts"]["capacity"]==96
        contribute(3,4)
        t.read(lambda b:b["depot"]["online"] and b["depot"]["present"]==4)
        result=capture("open","3人共建","已投用","108")
        pulse()
        outsider,key,_=crew[4]
        beneficiary=outsider.board(key)
        miner,other,_=crew[3]
        other_side=miner.board(other,M)
        assert not beneficiary["depot"]["mine"] and beneficiary["parts"]["capacity"]==108
        assert result["depot"]["budget"]==0 and result["depot"]["paid"]==368
        assert result["parts"]["pilot_balance"]==600-4*price+368 and other_side["ore"]["capacity"]==48
        image=verify_appearance(c.target)
        if int(version[8:])>=275:exercise_shifts(t,c,crew,advance,capture,result,int(version[8:]))
        store(c.target/"checked.json",dict(uePilots=1,otherProtocolPilots=3,stagedTravel=True,image=image,
            steppedQuayClock=True,liveRefresh=True,receipts=[4,2,2,4],myCR=result["parts"]["pilot_balance"],
            participants=result["depot"]["pilots"],bystanderCapacity=beneficiary["parts"]["capacity"],
            secondPort=other_side["ore"]["capacity"]))
    end=load(OUT/'tests'/run/'end.json')
    assert not end['closeTimeout'] and not end['exception'] and end['exit']==0,end
    print("closed",end['gameExitSeconds'])

if __name__=="__main__":run(sys.argv[1])
