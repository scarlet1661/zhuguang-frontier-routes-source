"""Two independent jobs at the same quay. No player input, real profile or desktop.
Two UE sessions use their normal Slate actions. Only the middle flight is sampled
from the previous signed test checkpoint. No clock scaling or simulated rack posts.
"""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
import json,re,shutil,sys,threading,time,uuid
from joint_play import Cockpit, Desk, FreightLane, OUT, QuayTrial, ThreadingHTTPServer, load, store
from rig import read_u
from rack_play import at_berth, check, Market, SLOT, M


class CrewClient(Cockpit):
    """Record exit phase transitions on the observer alone. Never change the quit deadline."""
    def shutdown(self):
        if not self.pid or self.p.poll() is not None:
            return super().shutdown()
        from quit_probe import capture
        marks=[]
        counters=[]
        record=capture(self.p)
        start=time.perf_counter()
        pending={}
        def graphics():
            for field,byte in (('lastFrame',88),('onClose',92)):
                tagged=read_u(self.vm,byte)
                if tagged:pending[field]=tagged-1
        graphics()
        finish=threading.Event()
        def sample():
            while not finish.is_set() and not self.stop.is_set():
                value=read_u(self.vm,32)
                graphics()
                if not marks or value!=marks[-1][1]:
                    marks.append([round(time.perf_counter()-start,3),value])
                elapsed=time.perf_counter()-start
                if not counters or elapsed-counters[-1]['t']>=.95:
                    row=record(elapsed)
                    if row is not None:counters.append(row)
                finish.wait(.05)
        probe=threading.Thread(target=sample,daemon=True)
        probe.start()
        try:super().shutdown()
        finally:
            finish.set()
            probe.join()
            if pending:store(self.target/'quit-graphics.json',pending)
            store(self.target/'quit-stages.json',marks)
            store(self.target/'quit-cost.json',counters)


def return_goods(p,server,stone,photo,refresh,other,revision):
    # One unit of sorted ore stays with the partner. The other is a player offer.
    refresh()
    ready=p.board(other,M)
    assert ready['ore']['held']==2
    offered=p.act(other,'buyer-choice','offer',port=M,good='ore',units=1,revision=ready['ore']['revision'])
    assert offered['total']==43,offered
    stone.click('船长挂单')
    stone.read(lambda b:b['ore']['held']==1 and len(b["offers"])==1)
    photo(stone,'offered-ore')
    stone.click('买入',exact=True)
    traded=stone.read(lambda b:b['ore']['held']==2)
    assert traded['ore']['costs']==[37,80] and traded['ore']['pilot_balance']==520
    stone.press('委托    2')
    stone.click('查看新订单')
    stone.wait(lambda v:v['stage']=='available','next',10)
    state=photo(stone,'next-ore',False)
    print('selected',state['buttons'],flush=True)
    if any(k.startswith('石脊矿料外运') for k in state['buttons']):stone.click('石脊矿料外运')
    stone.click('接取委托')
    stone.wait(lambda v:v['stage']=='loading','booked',12)
    v=stone.read(lambda b:'supply' in b)
    assert v['supply']['job']=='BR-002' and v['supply']['price']==49 and v['supply']['limit']==2,v
    photo(stone,'optional')
    stone.click('随单供货')
    stone.click('+',exact=True)
    terms=photo(stone,'quote')
    assert {'10 U','2 U','12 U','80 CR','+18 CR'}<=set(terms['words']),terms
    assert not terms['busy'] and terms['balance']==520 and not sum(terms['slot'])
    stone.c.key("Enter");stone.pause(.7)
    assert not stone.read()['supply']['units']
    server.lose="supply"
    stone.click("确认供货")
    signed=stone.read(lambda b:b['supply']['units']==2 and ('supply',True) in server.seen)
    assert signed['ore']['held']==0 and signed['ore']['pilot_balance']==520
    assert signed['ore']['available']==24 and not signed['supply']['paid']
    assert server.seen.count(('supply',False))==1
    locked=photo(stone,'signed')
    assert locked['credits']==1540 and not any(k.startswith('确认供货') for k in locked['buttons'])
    stone.click("返回委托")
    agreed=photo(stone,'back-to-load')
    assert '一键装货' in agreed['buttons']
    if revision>=244:
        assert {'供货 2 U · 货栈另收','98 CR','货位 01','货位 02'}<=set(agreed['words'])
        assert '已供货' in locked['words'] and '供货单价' not in terms['words']
    else:
        assert '我供货' in agreed['words']
    stone.click("一键装货")
    stone.wait(lambda v:v['busy'],'load dispatch',12)
    stone.wait(lambda v:not v['busy'] and sum(v['slot'])==12,'twelve',85)
    ready=photo(stone,'outbound')
    assert ready['slot'][:2]==[8,4] and ready['credits']==1540,ready
    with server.lane.lock:
        cargo=server.lane.db.execute("""SELECT c.job,c.phase,c.units,s.units,s.price,s.basis,s.paid
           FROM quay_cargo c JOIN quay_supply s USING(pilot,job) WHERE s.units>0""").fetchall()
        assert cargo==[('BR-002','aboard',12,2,49,80,0)],cargo
        assert server.lane.quay.row('haven','ore')[1]==12
        store(stone.c.target/'supply.json',dict(cargo=cargo,confirmed=signed['supply'],actions=server.seen))


def full_port(p,server,stone,photo,supply=False,revision=242):
    # At this point the original delivery and both watch fees have settled.
    # A second certified leg is driven through the service, not another game.
    other=uuid.uuid4().hex
    p.connect(other);p.pose(other)
    for verb in ('accept','load'):p.ship(other,verb)
    p.pose(other,"",(0,0,-30));p.pose(other,"",(0,0,-100),transfer=True)
    z=p.drop(other,180,120)['clearance']['offsetZ']
    assert z==42
    p.drop(other,z,30)
    def refresh(**fields):return p.drop(other,z,0,M,**fields)
    refresh()
    receipt=p.ship(other,'deliver')
    refresh(landed=dict(receipt=receipt['receiptId'],upto=8))
    server.ahead=240
    refresh()
    b=p.board(other,M)
    assert b['works']['unit']==37 and b['ore']['available']==34
    p.act(other,'shared-mill','sponsor',port=M,shift=2,revision=b['works']['revision'])
    stone.press('靠港');stone.press('联营货栈');stone.click('合营',exact=True)
    stone.read(lambda b:b['works'].get('call'))
    stone.click('合伙开工')
    stone.read(lambda b:b['works'].get('phase')=='running')
    server.ahead=360
    refresh()
    b=p.board(other,M)
    assert b["ore"]['held']==2
    if supply:return return_goods(p,server,stone,photo,refresh,other,revision)
    p.act(other,'sell-two','sell',port=M,good='ore',revision=b['ore']['revision'],units=2)
    server.ahead=364
    stone.read(lambda b:b['ore']['held']==1 and b['ore']['available']==36)
    full=photo(stone,'capacity')
    assert '0 / 3 U' in full['words'] and '去挂单' in full['buttons']
    before=full['balance']
    stone.c.key("Enter")
    stone.pause(.34)
    after=stone.c.action("state","quay")
    assert after["quay"]["ore"]["pilot_balance"]==before==563
    assert any(b.get("text")=="挂单   1 U" and b["on"] for b in after["menu"])
    assert not after["quay"]["works"].get("share")
    for price,net,saving,file in ((47,'+10 CR','0 CR','same-cost'),(41,'+4 CR','6 CR','undercut')):
        stone.click(str(price)+' CR',exact=True)
        r=photo(stone,file)
        w=r['words']
        assert w[w.index('买方省')+1]==saving and w[w.index('预计盈亏')+1]==net,w
        assert '待腾仓' not in w and '产出矿料' not in w
    stone.click('挂单   1 U')
    stone.read(lambda b:b['ore']['listed']==1)
    refresh()
    lot=p.board(other,M)['offers'][0]
    assert lot['price']==41
    p.act(other,'take-discount','claim',port=M,number=lot['number'])
    sold=stone.read(lambda b:b.get('sale',{}).get('net')==4)
    assert sold['ore']['pilot_balance']==604
    print('seller kept 4, buyer saved 6',flush=True)


def trial(version,mode='both',*,retract=False):
    camera=mode=="camera"
    if camera:
        assert int(version[8:])>=269
        from inspection_trial import inspect_hold,complete_hold
        mode='both'
    supply=mode=='supplier'
    if supply:assert int(version[8:])>=243
    rail=supply or mode=='rail'
    manifest_label="搭档船" if int(version[8:])>=243 else "在船"
    if rail:
        assert int(version[8:])>=242
        mode='receive'
    trading=mode=='reprice'
    if trading:
        assert int(version[8:])>=238
        mode='away'
    assert re.fullmatch('crossing[0-9]+',version) and mode in ('both','receive','pending','take','relief','away')
    if mode=='away':assert int(version[8:])>=237
    run="crew"+version[8:]+"-"+uuid.uuid4().hex[:6]
    print(run,mode,flush=True)
    brief=int(version[8:])>=223
    hire='两港装卸' if brief else '委托两港装卸'
    join='接班' if brief else '装卸   +'
    take=mode in ('take','relief')
    assert not take or brief
    # 'relief' exercises a captain taking back a loaded job at destination only.
    full=mode=='both' or (mode=='take' and int(version[8:])>=224)
    condensed=int(version[8:])>=224
    focused=int(version[8:])>=225
    with TemporaryDirectory(dir=OUT,prefix="crew-trial-") as home,ExitStack() as stack:
        s=stack.enter_context(ThreadingHTTPServer(("127.0.0.1",0),QuayTrial))
        s.ahead=0
        s.lane=FreightLane(Path(home)/"pier.db",joint=True,clock=lambda:14400+s.ahead)
        s.lose="release" if take else "clear"
        s.seen=[]
        stack.callback(s.lane.db.close)
        server=threading.Thread(target=s.serve_forever,daemon=True)
        server.start()
        stack.callback(server.join,5)
        stack.callback(s.shutdown)
        first,second=uuid.uuid4().hex,uuid.uuid4().hex
        def client(tag,key,destination=False):
            c=CrewClient(version,run+tag,run+tag,720,3,timeout=355 if tag=="b" else 245 if supply else 182,joint_port=s.server_port)
            assert not any(c.user.iterdir())
            target=c.user/SLOT
            target.parent.mkdir(parents=True)
            assert target.resolve()==target
            if destination:
                store(target,at_berth(True))
            else:
                start=OUT/'profiles/co205-d6d3f8a'/SLOT
                raw=load(start);d=json.loads(raw["payload"])
                assert start.resolve()==start and d["credits"]==0 and d["serial"]==1 and d["crew_view"]["seated"]
                assert d["flight"]["dock"]=="haven" and not d["loaded"] and not d.get("lane_order")
                shutil.copyfile(start,target)
            k=c.user/'lane-pilot.key'
            k.write_text(key,'ascii')
            stack.callback(k.unlink,missing_ok=True)
            return c

        def active(b):
            return b.get("crew",{}).get("active",{})

        seen={}
        def photo(t,label,save=True):
            t.pause(.39)
            a=t.c.action("state","quay")
            b=a.get("quay",{})
            entry=seen[label]=dict(stage=a["stage"],time=a["time"],credits=a["credits"],dock=a["dock"],
                slot=a["slot"],busy=a["busy"],left=a["pending"],fork=a["tool"],message=a["message"],
                balance=b.get("parts",{}).get("pilot_balance"),crew=b.get("crew"),
                words=a.get("words",[]),buttons=[v["text"]for v in a["menu"]if v["on"]])
            if save:t.photo(label)
            print(label,entry['dock'],entry['credits'],entry['balance'],entry['left'],active(b).get('phase'),flush=True)
            store(two.c.target/'desk.json',dict(photos=seen,ack=s.seen))
            return entry

        # Keep the worker at their own desk while the captain changes phase.
        two=Desk(stack.enter_context(client("b",second)))
        two.open()
        p=Market()
        p.g=s.lane;p.seq={};p.session={}
        if full:
            with client("a",first) as a:
                one=Desk(a)
                one.open()
                assert a.settings['programme']==two.c.settings['programme']
                one.press("委托    2");one.click("石脊矿场");one.press("接取委托")
                one.wait(lambda v:v["stage"]=="loading","freight",10)
                one.click("货管席")
                one.read(lambda b:b["crew"].get("job")=="BR-001")
                offer=photo(one,"fees")
                if condensed:
                    assert {"只装船    预付 40 CR","两港装卸    预付 80 CR"}<=set(offer["buttons"])
                    assert "装船后" in offer['words'] and "8 / 24 U" in offer['words']
                one.click(hire)
                post=one.read(lambda b:active(b).get("phase")=="open")
                assert post["parts"]["pilot_balance"]==520 and active(post)["through"]
                two.click("货管席")
                two.read(lambda b:len(b["crew"]["jobs"])==1)
                photo(two,"offer")
                two.click(join)
                one.wait(lambda v:v["busy"],'loading',16)
                pay=two.read(lambda b:active(b).get("phase")=="working")
                assert pay["parts"]["pilot_balance"]==640
                one.wait(lambda v:v["carrying"],'pallet on forks',30)
                two.read(lambda b:active(b).get("carrying")==8)
                if camera:
                    inspect_hold(one,two,photo,threshold=int(version[8:])>=270)
                else:
                    photo(two,"aboard")
                if focused and not camera:
                    two.click('交还船长',exact=True)
                    loading=photo(two,'hold-choice',False)
                    assert '交还 · 放弃 40 CR' in loading['buttons']
                    assert '暂停搬运车' not in loading['buttons'] and '继续装货' not in loading['buttons']
                    two.c.key('Escape');two.pause(.34)
                    again=photo(two,'restored-control',False)
                    assert '交还船长' in again['buttons'] and '交还 · 放弃 40 CR' not in again['buttons']
                    assert again['balance']==640
                one.wait(lambda v:not v["busy"] and sum(v["slot"])==8,"loaded",73)
                wait=two.read(lambda b:active(b).get("sailing"))
                assert not active(wait)['cleared']
                if camera:
                    complete_hold(one,two,photo)
                    return
                photo(one,"assigned")
                photo(two,"loaded",False)
        else:
            # Replay the original booking commands only if the loading leg
            # already passed. Reconnect the same synthetic identities below.
            p.connect(first);p.pose(first)
            p.ship(first,"accept")
            p.pose(first,stage="loading",work=dict(boat="BR-001",bins=[0]*5,step=0))
            p.act(first,"relay-post","through",job="BR-001")
            two.click("货管席");two.read(lambda b:len(b["crew"]["jobs"])==1)
            two.click(join);two.read(lambda b:active(b).get("phase")=="called")
            if mode=='away':
                # The captain stays online but leaves the controls. The helper
                # must not need to wait for an expired session to give it back.
                p.pose(first,stage="loading",work=dict(boat="BR-001",bins=[0]*5,step=0,busy=True))
                two.read(lambda b:active(b).get("mayWithdraw") and active(b).get("online"))
                pending=photo(two,"before-load")
                assert "退出岗位" in pending["buttons"] and pending["balance"]==600
                two.click("退出岗位",exact=True)
                two.read(lambda b:not active(b) and b["crew"].get("available"))
                p.pose(first,stage="loading",work=dict(boat="BR-001",bins=[0]*5,step=0))
                assert p.board(first)["parts"]["pilot_balance"]==600
                p.act(first,"relay-next","through",job="BR-001")
                two.read(lambda b:len(b["crew"]["jobs"])==1)
                two.click(join);two.read(lambda b:active(b).get("phase")=="called")
            p.ship(first,"load")
            if mode!='away':
                p.pose(first,stage="ready",work=dict(boat="BR-001",bins=[8,0,0,0,0],step=6))
        # Only the transition between the two tested ports is replayed.
        p.connect(first)
        p.pose(first,"",(0,0,-30),stage="rendezvous")
        p.pose(first,"",(0,0,-100),transfer=True,stage="rendezvous",
               work=dict(boat="BR-001",step=2 if mode=='away' else 6,bins=[8,0,0,0,0],capacity=24,limits=[8,8,0,8,0]))
        two.read(lambda b:active(b).get('leg')=='route')
        before=photo(two,"inflight",mode!='away')
        if mode=='away':
            assert active(dict(crew=before["crew"]))["sailing"] and "暂停搬运车" not in before["buttons"]
            p.connect(first) # Reconnect a blank session, without a work heartbeat.
            two.read(lambda b:active(b).get('sailing') and not active(b).get('online'))
            empty=photo(two,'offline')
            assert "预先放行" in empty["buttons"] and empty["balance"]==640
            if int(version[8:])>=238:
                assert {manifest_label,"8 U","离线"}<=set(empty["words"]),empty["words"]
        if mode in ('pending','away'):
            two.click("预先放行" if brief else "放行卸货")
            two.read(lambda b:active(b).get('cleared') and ("clear",True) in s.seen)
            if mode=='away':
                signed=photo(two,"early")
                if int(version[8:])>=238:
                    assert {manifest_label,"到港卸货","已授权"}<=set(signed["words"]),signed["words"]
                    assert "卸货中" not in signed["words"] and "预先放行" not in signed["buttons"]
                else:
                    assert "已放行" in signed["words"] and "预先放行" not in signed["buttons"]
                p.pose(first,"",(0,0,-100),transfer=True,stage="rendezvous",
                       work=dict(boat="BR-001",step=6,bins=[8,0,0,0,0]))
        if rail:
            work=dict(boat="BR-001",step=6,bins=[8,0,0,0,0],capacity=24,limits=[8,8,0,8,0])
            def cruise():p.pose(first,"",(0,0,-100),transfer=True,stage="rendezvous",work=dict(work,transit="cruise"))
            cruise()
            two.read(lambda b:active(b).get('motion',{}).get('stage')=='cruise')
            two.click("预先放行")
            two.read(lambda b:active(b).get('cleared') and ("clear",True) in s.seen)
            cruise()
            stamp=photo(two,"pre-cleared")
            assert "改为到港确认" in stamp['buttons'] and "量子巡航" in stamp['words'],stamp
            two.click("改为到港确认")
            two.read(lambda b:active(b).get("sailing") and not active(b).get('cleared'))
            assert s.seen.count(('defer',False))==1
            p.drop(first,180,120,stage="rendezvous",work=work)
            p.drop(first,0,30,stage="rendezvous",work=work)
            two.read(lambda b:active(b).get('motion',{}).get('metres')==30)
            descent=photo(two,"descent")
            assert {'02 号泊位','距坪面 30 m'}<=set(descent["words"]),descent
            assert '预先放行' in descent['buttons'] and '改为到港确认' not in descent['buttons']
            if int(version[8:])>=243:
                assert {'到港卸货','待确认',manifest_label}<=set(descent['words']),descent
                assert '0 / 8' not in descent['words']
                before_enter=list(s.seen)
                two.c.key("Enter")
                two.pause(.85)
                two.read(lambda b:not active(b).get("cleared"))
                assert before_enter==s.seen,("a deferred clearance changed",s.seen)
        else:
            p.drop(first,180,120)
            p.drop(first,0,30)
        p.drop(first,0,0,M)
        with s.lane.lock:assert s.lane.db.execute("SELECT phase FROM lane_voyages").fetchall()==[("docked",)]
        with client("m",first,True) as m:
            t=Desk(m)
            t.wait(lambda v:not v['cover'] and v['title'],'entry',64)
            t.pause(.94);t.press("继续游戏")
            t.wait(lambda v:v["started"] and not v["cover"] and v["sit"],'seat',25)
            t.wait(lambda v:v['credits']==1540 and v['stage']=='settled','pay',18)
            two.read(lambda b:active(b).get("unloading"))
            if mode not in ('pending','away'):
                a=photo(t,"held")
                b=photo(two,"authorize")
                assert b["balance"]==640 and not sum(b["slot"]) and b["credits"]==0
                assert a["left"]==8 and a["slot"][0]==8 and "接手卸货" in a["buttons"],a
                again=photo(t,"still",False)
                assert again["fork"]==a["fork"] and again["left"]==8
                if condensed:
                    two.click('交还船长',exact=True)
                    relinquish=photo(two,'yield')
                    assert "交还 · 放弃 40 CR" in relinquish['buttons'] and relinquish['balance']==640
                    if focused:
                        assert '取消' in relinquish['buttons'] and '放行卸货' not in relinquish['buttons']
                        assert '预先放行' not in relinquish['buttons'] and '入库后收' not in relinquish['words']
                    two.click('取消',exact=True)
                    two.read(lambda b:active(b).get('unloading') and not active(b).get('cleared'))
                    if focused:
                        rollback=photo(two,'change-mind',False)
                        assert '放行卸货' in rollback['buttons'] and '交还船长' in rollback['buttons']
                        assert '入库后收' in rollback['words'] and '交还 · 放弃 40 CR' not in rollback['buttons']
                if brief:
                    assert '卸货中' not in ''.join(a['words'])
                    t.click('接手卸货')
                    confirm=photo(t,'take')
                    assert any('退回 40 CR' in k for k in confirm['buttons']) and confirm["left"]==8
                    assert not any(k=='release' for k,_ in s.seen)
                    if take:
                        t.click('接手 · 退回')
                    else:
                        t.click('取消',exact=True)
                        t.wait(lambda v:any(q["text"]=="接手卸货" and q['on'] for q in v["menu"]),"back",4)
                if not take:
                    two.click("放行卸货")
                    two.read(lambda b:active(b).get("cleared") and ("clear",True) in s.seen)
            t.wait(lambda v:v["busy"] and v['carrying'],'outbound',50)
            if not take:
                two.read(lambda b:active(b).get('carrying')==8 and sum(active(b).get('bins',[]))==0)
                mid=photo(two,'unloading')
                if int(version[8:])>=238:
                    assert not any(x.startswith('货位 ') for x in mid['words']),mid['words']
            t.wait(lambda v:not v["busy"] and v["pending"]==0 and not any(v["slot"]),'return',98)
            amount=40 if take else 80
            retry="release" if take else "clear"
            settled=two.read(lambda b:b["crew"].get("paid")==amount)
            assert (retry,False) in s.seen and (retry,True) in s.seen
            assert settled["parts"]["pilot_balance"]==600+amount and "active" not in settled["crew"]
            end=photo(two,"fees-paid")
            if condensed:
                assert any(v==("+"+str(amount)+" CR") for v in end["words"])
            assert end["credits"]==0 and not sum(end["slot"])
            final=photo(t,"rack-done")
            assert final["credits"]==1540 and final["left"]==0
            if mode=='away':
                t.press('靠港');t.press('联营货栈');t.click('货管席')
                t.read(lambda b:b['crew'].get('paid')==-80)
                origin=photo(t,"local-paid")
                assert origin["balance"]==600 and origin["crew"]["paidAt"]=="haven"
                if int(version[8:])>=238:
                    assert {'启明港','上次货管费','520 CR'}<=set(origin['words']),origin['words']
                    assert origin['crew']['originBalance']==520
                else:
                    assert any('启明港' in word and '货管费' in word for word in origin['words'])
            check(s.lane)
            with s.lane.lock:
                payments=s.lane.db.execute("SELECT w.phase,r.state,w.fee FROM dock_handoff r JOIN dock_watch w USING(no) ORDER BY w.no").fetchall()
                accounts=s.lane.db.execute("SELECT balance FROM quay_accounts WHERE pilot LIKE '%@haven' ORDER BY balance").fetchall()
                store(two.c.target/'settlement.json',dict(payments=payments,origin=accounts))
                expected=[("cancelled","returned",40)] if mode=="away" or retract else []
                expected.append(("done","returned" if take else "paid",40))
                assert payments==expected,(payments,expected)
                assert accounts==[(600-amount,),(600+amount,)],accounts
            if rail:
                full_port(p,s,t,photo,supply,int(version[8:]))
            if trading:
                # The previous rack has already closed. Advance the private
                # market only for the two subsequent quote decisions.
                from trade_window import project
                project(p,lambda dt:setattr(s,'ahead',dt),t,two,photo,v=int(version[8:]))
        if supply:
            # The real captain has left, just as after a disconnect.
            # Verify the remaining leg at protocol speed, not with a second flight.
            p.connect(first)
            p.drop(first,0,0,M,2)
            p.drop(first,0,120,"",2)
            p.drop(first,0,126,"",2,transfer=True)
            p.pose(first,"",(0,0,-130),serial=2)
            p.pose(first,serial=2)
            bill=p.ship(first,"deliver","mine_ore","BR-002")
            assert (bill['net'],bill['units'])==(1827,12)
            marks=[]
            for count in (4,8,8,12,12):
                p.pose(first,serial=2,landed=dict(receipt=bill['receiptId'],upto=count))
                view=p.board(first)
                r=view["supply"]
                assert r["paid"]==(count==12)
                assert view['parts']['pilot_balance']==520
                marks.append((count,r['paid'],r.get('balance')))
            assert r['balance']==618
            store(two.c.target/'replayed-return.json',dict(marks=marks,freight=bill['net']))
        store(two.c.target/'checked.json',dict(actions=s.seen,phase='supplier' if supply else 'rail' if rail else mode,middle='position replay',ack_lost=retry,fee=amount))
    for tag in ("b","m","a") if full else ("b","m"):
        e=load(OUT/"tests"/(run+tag)/"end.json")
        assert e['exit']==0 and not e.get('exception')
    print(run,'one captain, one operator, warehouse 8, freight 1540, fee',amount,'once',flush=True)

if __name__=='__main__':trial(*sys.argv[1:])
