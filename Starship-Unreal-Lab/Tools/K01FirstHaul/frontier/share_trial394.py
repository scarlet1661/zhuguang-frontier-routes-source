"""T0075: one offscreen Unreal ship plus three separate protocol pilots.
Initial quay capital and elapsed production shifts are the only seeded inputs.
Purchases, contributions and output use the normal market and settlement paths.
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
        assert sql.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0075',)]
    assert not (OUT.parents[1]/'stop-shipping').exists()


def run(version,ticket,mode):
    gate(ticket)
    assert mode=="all" and version.startswith('crossing') and int(version[8:])>=394
    label='share'+version[8:]+'-'+uuid.uuid4().hex[:6]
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
    authority=[]
    @contextmanager
    def host(*a,**kw):
        with current(*a,**kw) as pair:
            authority.append(pair[0])
            yield pair
    with TemporaryDirectory(dir=OUT,prefix='share-394-')as td,ExitStack()as stack:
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
            if int(version[8:])>=395:
                if name in ("receipt","repeat"):
                    assert "旧账" not in body and "投入时预计" in body
                    rows=board['relief']['statements'][0]['lines']
                    assert all("#%04d"%row['number'] in body for row in rows)
                    assert "代售1U×84CR/U" in body and "代售3U×83CR/U" in body
                    assert "+333" in body
                if name=="haul":
                    assert all(k in buttons for k in ["共建","分货单","港口现货","船长挂单","货管席","合营","随单供货"])
            return board
        try:
            first=t.open()
            # Only our target exists when setting the isolated opening balance.
            with lane.lock,lane.db:
                rows=list(lane.db.execute("SELECT pilot FROM quay_accounts"))
                assert len(rows)==1 and rows[0][0].endswith('@'+H)
                assert lane.db.execute("UPDATE quay_accounts SET balance=1600 WHERE balance=600").rowcount==1
            t.read(lambda b:b["ore"]["pilot_balance"]==1600)
            t.click("港口现货",exact=True)
            t.click("矿料持有")
            for _ in range(7):t.click("+",exact=True)
            t.click("买入   8 U")
            transfer=t.read(lambda b:b["ore"]["buying"]==8)
            cash=1600-first["ore"]["ask"]*8
            assert transfer['ore']['pilot_balance']==cash
            advance(17)
            t.read(lambda b:b['ore']['held']==8)
            for slot in (2,3,4):join(slot)
            contribute(4,4);contribute(2,2);fly(2);fly(3);contribute(2,2);contribute(3,4)
            t.read(lambda b:b['depot']['online'])
            t.click("共建",exact=True)
            advance(40*120)
            t.read(lambda b:b.get('relief',{}).get('stock',{}).get('units')==8)
            quote=image("stock","预计自留8U","可能代售4U","上料8U")
            assert quote["ore"]["pilot_hold_free"]==0
            t.click("−",exact=True)
            image("reduce","预计自留6U","可能代售3U","上料6U")
            t.click("+",exact=True)
            t.click("上料   8 U")
            t.read(lambda b:b["ore"]["held"]==0 and b['relief'].get('mine',{}).get('units')==8)
            advance(120)
            done=t.read(lambda b:b.get('relief',{}).get('mine',{}).get('phase')=='done')
            bill,=done['relief']['statements']
            assert (bill['kept'],bill['sold'],bill['earned'])==(8,4,12)
            assert done["parts"]["held"]==8 and done["parts"]['pilot_balance']==cash+bill['paid']
            assert bill['estimate']==quote["relief"]["stockEstimates"][-1]
            assert sum(m.get('paid',0) for m in bill['lines'])==bill['paid']
            t.click("分货单",exact=True)
            labels=['代售入账','分得备件','投入时预计','自留8U','代售4U']
            labels.extend('%d CR/U'%r['bid'] for r in bill['lines'] if r['sold'])
            image("receipt",*labels)
            assert len(set(r["bid"] for r in bill['lines'] if r['sold']))>1
            t.click("返回共建",exact=True)
            advance(25*120)
            offers=t.read(lambda b:any(r['port']==M and r['short']>=8 for r in b.get('relief',{}).get('calls',[])))
            # The world reply can arrive one Slate refresh before its actions.
            # Only a call tab selects a site. The route button also names it.
            if len(offers['relief']['calls'])>1:
                t.click("石脊矿港   缺 ")
            t.click("接运备件委托   8 U",exact=True)
            t.click("接取委托")
            t.wait(lambda f:f['stage']=='loading','job',18)
            t.read(lambda b:b.get('relief',{}).get('haul',{}).get("units")==8)
            t.click("石脊矿港补班")
            haul=image("haul","目的港空位8U","预计自留8U","可能代售0U","留给工厂")
            assert haul['parts']['pilot_hold_free']==0 and haul['relief']['haulEstimate']['free']==8
            assert haul['relief']['statements']==[bill]
            t.click("留给工厂")
            final=t.read(lambda b:b.get('relief',{}).get('mine',{}).get('phase')=='due')
            t.click("分货单",exact=True)
            verify=image("repeat",*labels)
            assert final['relief']['statements']==verify['relief']['statements']==[bill]
            assert verify['parts']['pilot_balance']==cash+bill['paid']
            with lane.lock:
                sales=list(lane.db.execute("SELECT units,proceeds FROM quay_sales WHERE source=-2 ORDER BY rowid"))
                assert sales==[(m['sold'],m['paid'])for m in bill['lines'] if m['sold']]
            gate(ticket)
            store(target/"final.json",dict(inputs=inputs,bill=bill,openCR=1600,buy8=1600-cash,
                  before=cash,after=verify['parts']['pilot_balance'],sales=sales,returnVisit=verify['relief']['mine']['phase']))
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
