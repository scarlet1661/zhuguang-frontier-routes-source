"""One isolated UE client stays on the old confirmation while four local
protocol pilots build, claim a real gap and hand a place back. Only the
district clock is accelerated. No direct writes to production tables.
"""
from contextlib import ExitStack,closing,contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import hashlib,json,sqlite3,sys,time,uuid
import district_trial as dt
from district_trial import H,M,load,store,OUT
from commons_trial import spawn,seat

LAB=Path(__file__).resolve().parents[3]


def gate(ticket):
    with closing(sqlite3.connect((LAB/'Automation/HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True)) as sql:
        assert sql.execute("SELECT id FROM dispatch WHERE active=1 AND phase='running' AND id=?",(ticket,)).fetchone()
        assert sql.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0076',)]
    assert not (OUT.parents[1]/'stop-shipping').exists()


def run(version,ticket,mode):
    gate(ticket)
    assert mode=="all" and version.startswith('crossing') and int(version[8:])>=396
    label='standby'+version[8:]+'-'+uuid.uuid4().hex[:6]
    print(label,flush=True)
    target=OUT/'tests'/label
    shots={}
    ordinary=load(OUT/(version+'-play')/'inputs.json')
    obs=load(OUT/(version+'-fixture')/'inputs.json')
    assert ordinary['inputs']==obs['playerInputs'] and len(ordinary['inputs'])==488
    assert ordinary['gameSourceHash']==obs['gameSourceHash']==load(OUT/'ue59'/(version+'-staged.json'))['source']
    server=LAB/'Server'
    import relief
    assert Path(relief.__file__).resolve()==server/'relief.py'
    inputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in server.glob("*.py")}
    current=dt.running
    authority=[];invites=[]
    @contextmanager
    def host(*a,**kw):
        with current(*a,**kw) as pair:
            authority.append(pair[0]);invites.append(pair[1])
            yield pair
    with TemporaryDirectory(dir=OUT,prefix='standby-396-')as td,ExitStack()as stack:
        with patch.object(dt,'running',host):
            port,key,crew,advance,join,pulse,contribute,fly=dt.pilots(stack,Path(td).resolve(),'test-'+version)
        lane,=authority
        t=spawn(stack,version,label,(port,key,seat(None)))
        c=t.c
        original=c.action
        def watch(*a,**kw):
            gate(ticket)
            return original(*a,**kw)
        c.action=watch
        def image(name,*expected):
            t.pause(.6)
            state=c.action('state','quay')
            words=state.get("words",[])
            buttons=[b["text"] for b in state["menu"] if b['on']]
            body=''.join(words+buttons).replace(' ','')
            board=state['quay']
            shots[name]=dict(words=words,menu=buttons,dock=state["dock"],
                 balance=board["ore"]["pilot_balance"],ore=board["ore"]["held"],
                 parts=board["parts"]["held"],free=board["parts"]["pilot_hold_free"],
                 relief=board.get('relief',{}))
            t.photo(name)
            store(target/'shots.json',shots)
            print(name,shots[name]['balance'],shots[name]['ore'],shots[name]['parts'],flush=True)
            for s in expected:assert s.replace(' ','') in body,(s,body[:460])
            return board
        def ridge(b):
            return next((v for v in b.get("relief",{}).get("calls",[])if v["port"]==M),{})
        def freight(b):
            return b.get("relief",{}).get("freight",{})
        def book(q,k):
            gate(ticket)
            q.pose(k)
            q.ship(k,"accept")
            plan=q.board(k,H)["relief"]["haul"]
            assert (plan["units"],plan["port"])==(8,M)
            return q.act(k,"standby-01","relief_haul",**{n:plan[n]for n in ("job","units","batch")})
        try:
            t.open()
            for i in (2,3,4):join(i)
            contribute(4,4);contribute(2,2);fly(2);fly(3);contribute(2,2);contribute(3,4)
            t.read(lambda b:b["depot"]["online"])
            advance(62*120)
            t.read(lambda b:ridge(b).get("short")==9)
            t.click("共建",exact=True)
            t.click("石脊矿港   缺 ")
            t.click("接运备件委托   8 U",exact=True)
            t.click("接取委托")
            t.wait(lambda s:s["stage"]=="loading","loading",18)
            t.read(lambda b:b.get("relief",{}).get("haul",{}).get("units")==8)
            t.click("石脊矿港补班 · 可留")
            offer=image("offer","缺料保留24班","本班后留位","10班","留给工厂")
            assert offer["relief"]["lossTurns"]==24
            t.click("留给工厂")
            first=t.read(lambda b:freight(b).get("booked")==8)
            lot=freight(first)["lot"]
            assert ridge(first)["short"]==1
            advance(10*120)
            t.read(lambda b:freight(b).get("left")==1)
            t.click("让出补班")
            finalHold=image("protect","留位至签单后第10班末","确认让出","不让出")
            assert ridge(finalHold)["due"]==8 and "release" in finalHold["relief"]
            advance(120)
            t.read(lambda b:freight(b).get("phase")=="late")
            late=image("late","留位已过","石脊矿港照常收货","最多补8U","返回运单")
            assert ridge(late)["due"]==0 and "release" not in late["relief"]
            extra=Path(td)/"another-profile"
            extra.mkdir()
            visitor,_,profile=stack.enter_context(dt.district_pilot(extra,"test-"+version,"ZG2-"+invites[0][4:],"1"))
            other=(profile/"lane-pilot.key").read_text("ascii")
            nextPilot=dt.Market()
            nextPilot.g=visitor;nextPilot.seq={};nextPilot.session={};nextPilot.connect(other)
            second=book(*crew[4][:2])
            third=book(nextPilot,other)
            assert len({lot,second['lot'],third['lot']})==3
            t.read(lambda b:freight(b).get("possible")==4 and ridge(b).get("due")==16)
            partial=image("partial","最多补4U","入库时再核","运费照旧","返回运单")
            assert ridge(partial)["short"]==4
            for name in ("late","partial"):
                assert not any(label.startswith(("让出补班","确认让出","留给工厂","接运备件委托")) for label in shots[name]["menu"])
            t.click("返回运单",exact=True)
            ticketPage=image("ticket","留位已过","最多补4U","一键装货")
            assert freight(ticketPage)["job"]==freight(first)["job"]
            give=nextPilot.board(other,H)["relief"]["release"]
            released=nextPilot.act(other,"return-last","relief_release",**give)
            assert released["lot"]==third["lot"]
            t.read(lambda b:freight(b).get("possible")==8 and ridge(b).get("due")==8)
            back=image("returned","留位已过","最多补8U","一键装货")
            assert freight(back)["booked"]==0 and ridge(back)["short"]==12
            gate(ticket)
            store(target/"final.json",dict(inputs=inputs,lot=lot,second=second['lot'],third=third['lot'],
                    confirmed=freight(back),backup=ridge(back)["due"],available=ridge(back)["short"]))
        except Exception:
            if not (target/'button-failed.png').exists():
                gate(ticket)
                t.photo('failure')
            raise
    gate(ticket)
    assert inputs=={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in server.glob("*.py")}
    print("complete",label,flush=True)

if __name__=='__main__':
    run('crossing'+sys.argv[1],*sys.argv[2:])
