"""One Qiming district, real production and one real UE observer. The district
clock advances at shift boundaries, not during movement. At the end only, put
the remaining space on hold to exercise the full interlock in this disposable DB.
"""
from unittest.mock import patch
from contextlib import contextmanager
import district_trial as dt
from mill_trial import exercise
from contextlib import ExitStack,closing
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,math,sqlite3,sys,time,uuid,re
from through_trial import CrewClient,OUT,SLOT,store,load
from piers_trial import enter,district_pilot,running
from watch_trial389 import version,certified,blake3,envelope,digest
from haven_pass import Visitor
from room_entry import initial_renderer

SEAT='5f642e75c86c5460770cefd40904b4e419dd71d94b08dd023cdf15cff67df313'
LAB=Path(__file__).resolve().parents[3]
def gate(ticket):
    if not __debug__:raise RuntimeError('Assertions required')
    path=LAB/'Automation/HarborDesk/desk.sqlite3'
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=2))as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE active=1 AND phase='running' AND id=?",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0018',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()

def arrival():
    r=certified(OUT/'profiles/co205-d6d3f8a'/SLOT,SEAT)
    data=json.loads(r['payload'])
    assert data['crew_view']['seated'] and data['flight']['dock']=='haven' and data['stage']=='available'
    return r


def run(n,ticket,mode):
    gate(ticket)
    assert mode in ('seat','walk')
    v,signature=version(n)
    new=int(n)>=406
    name='press'+n+'-'+mode+'-'+uuid.uuid4().hex[:6]
    print(name,flush=True)
    host=dt.running;lanes=[]
    @contextmanager
    def watch(*a,**kw):
        with host(*a,**kw) as pair:
            lanes.append(pair[0])
            yield pair
    with TemporaryDirectory(dir=OUT,prefix='press-check-')as td, ExitStack()as stack:
        tmp=Path(td).resolve()
        with patch.object(dt,'running',watch):
            port,key,*crew=dt.pilots(stack,tmp,'test-'+v)
        lane,=lanes
        srv=LAB/'Server'
        assert lane.db.execute('PRAGMA database_list').fetchone()[2]==str(tmp/'authority.db')
        assert all(Path(sys.modules[k].__file__).resolve()==srv/(k+'.py')for k in ['relief','freight_lane'])
        c=CrewClient(v,name,name,720,3,timeout=265,joint_port=port)
        assert not any(c.user.iterdir()) and initial_renderer(c.user)
        slot=c.user/SLOT
        slot.parent.mkdir(parents=True,exist_ok=True)
        store(slot,arrival())
        token=c.user/'lane-pilot.key'
        with token.open('x',encoding='ascii') as f:f.write(key)
        stack.callback(token.unlink,missing_ok=True)
        gate(ticket)
        stack.enter_context(c)
        assert not c.settings['screenCaptured'] and not c.settings['osInput'] and c.settings['existing']
        t=Visitor(c)
        t.port='haven'
        check=c.check;act=c.action;last=0.
        def guard():
            nonlocal last
            if time.monotonic()-last>.52:
                try:gate(ticket)
                except BaseException:
                    if c.p.poll() is None:c.owned.stop()
                    raise
                last=time.monotonic()
            check()
        c.check=guard
        def action(*a,**kw):
            reply=act(*a,**kw)
            c.deferred.pop('state-%03d.json'%c.ask,None)
            return reply
        c.action=action
        proof=dict(ordinary=signature,version=n,run=name,view=mode,server={p.name:digest(p)for p in srv.glob('*.py')},
                   script=digest(Path(__file__)),source=SEAT,views={},log=[],photos={},assisted=True,
                   isolated=True,otherProtocolPilots=3,realPlayers=0,clock='step transport/shift only')
        c.deferred['press.json']=proof
        def photo(tag):
            z=c.action('state','mill')
            proof['photos'][tag]={k:z[k] for k in ('sit','dock','at','yaw','pitch','frame','mill')}
            t.photo(tag)
        def move_to_deck():
            nonlocal fixed,yaw,pitch,deck
            c.key('E');t.wait(lambda a:not a['sit'],'stand',6);t.pause(1.32)
            for x,y,k in [(102,-9,-4),(4,27,-4),(3,187,-4),(3,434,-21),(530,430,-27),(546,889,-10),
                            (1630,871,-4),(1780,-1084,-4),(2610,-1104,-3)]:
                if not t.gait(x,y,k):assert t.gait(x,y,k),(x,y,c.latest['at'])
            yaw,pitch=-76.,10.
            t.face(yaw,pitch,.61);t.pause(.63)
            fixed=c.action('state')['at']
            deck=True
            proof['floor']=fixed
        deck=False
        def frame():
            z=c.action("state","mill")
            assert z["sit"]!=deck and z["dock"]=='haven' and not z["cover"] and not z['outside']
            assert math.dist(z["at"],fixed)<.6 and abs(z["yaw"]-yaw)<.6 and abs(z["pitch"]-pitch)<.6
            a=z['mill']
            if new:
                proof['log'].append([z['frame']]+[a[k]for k in ('shift406','runs406','clock406','beltX','beltZ406','ramZ','cover406','rackGate406','pans406','onBed406','shelf406')])
                assert abs(a['beltX']-a['trolleyX'])<.02 and abs(a['lift406']-a['cartZ406'])<.02
                assert abs(a['lift406']-a['beltZ406'])<.02
            return a
        def stop(a):
            assert not a['moving']
            t.pause(.66)
            b=frame()
            assert all(b[k]==a[k] for k in ('beltX','ramZ','trolleyX','rebuilt','moving','stock'))
            if new:assert all(b[k]==a[k]for k in ('clock406','lift406','cover406','rackGate406','runs406'))
        def wait(pred,seconds):
            end=time.monotonic()+seconds
            while True:
                a=frame()
                if pred(a):return a
                if time.monotonic()>end:raise AssertionError(a)
                t.pause(.16)
        def verify_cycle(stage,a,total,kept):
            assert a['moving'] and a['used406']*3==total*2 and a['made406']==total and a['private406']==kept,a
            triggers=[(1.47,'feed'),(3.53,'press'),(5.46,'parts'),(7.78,'travel'),(9.32,'rack'),(10.58,'gate'),(13.30,'back')]
            for tick,label in triggers:
                b=wait(lambda x:x['clock406']>=tick,9)
                assert b['runs406']==a['runs406'] and b['made406']==total
                if label=='feed':assert b['pans406']==total//3*2 and 0<b['lift406']<316
                if label=='press':assert b['cover406']>200
                if label in ('parts','travel','rack'):
                    assert b['onBed406']==total and b['pans406']==0 and b['shelf406']+total-kept==b['stock']
                if label=='travel':assert -500<b['beltX']<-100
                if label=='gate':assert b['rackGate406']>195
                if label=='back':assert b['onBed406']==0 and b['shelf406']==b['stock']
                if stage=='produced' and label!='back':photo(label)
            b=wait(lambda x:not x['moving'],12)
            assert b['runs406']==a['runs406'] and b['clock406']==0 and b['trolleyX']==0
            assert b['shelf406']==a['stock']
            stop(b)
        def capture(tag,stage,tools,people,pans=0,due=0,short=0):
            gate(ticket)
            expected=dict(mounted=True,live=True,stage=stage,benches=tools,pilots=people,car=False,held=False,visible=True,charges=pans,due=due,short=short)
            with lane.lock:
                epoch,=lane.db.execute('SELECT turn FROM quay_clock').fetchone()
                if new and tools==6 and people>=3:expected['shift406']=epoch
            a=wait(lambda x:expected.items()<=x.items(),13)
            proof['views'][tag]=a
            print(tag,epoch,a['stage'],a['stock'],a.get('runs406'),flush=True)
            if tag in ('dry','unloaded','stopped','full'):
                t.pause(.46)
                photo(tag)
            if tag=='running' and mode=='walk' and not new:
                t.pause(.72);photo('old-seat')
            if mode=='walk' and tag==('dry' if new else 'running'):
                move_to_deck()
                frame();photo('floor-dry' if new else 'floor-loaded')
            if tag=='running':
                if not new:
                    t.pause(.75);photo('oldrun')
                else:assert not a['moving'] and a['pans406']==4
            if tag=='produced' and new:
                assert a['runs406']==1
                verify_cycle(tag,a,18,6)
            elif tag=='stopped' and new:
                assert a['runs406']==2
                verify_cycle(tag,a,6,6)
                photo('rest')
            elif tag in ('dry','full','stopped')or (tag=='unloaded' and new):
                stop(a)
        try:
            t.wait(lambda a:not a['cover'] and a['title'],'entry',78)
            t.pause(1.12);t.press('继续游戏')
            t.wait(lambda a:a['started'] and not a['cover'] and a['sit'],'start',32)
            t.pause(1.64)
            yaw,pitch=-47.,.5
            t.face(yaw,pitch,.61);t.pause(.55)
            fixed=c.action('state')['at']
            proof['eye']=fixed
            proof['result']=exercise(capture,*crew)
            with lane.lock:
                ledger=lane.db.execute("SELECT a.turn,count(*),sum(a.kept),sum(a.sold) FROM relief_allocation a JOIN relief_lot l ON l.no=a.lot WHERE l.port='haven' GROUP BY a.turn ORDER BY a.turn").fetchall()
                post=[list(row)for row in ledger]
                assert [r[1:]for r in post]==[[6,6,0],[2,6,0]],post
                proof['batches']=post
                gate(ticket)
                # Isolated full-rack fixture. No actual purchase, pose or payment.
                q=lane.quay
                qty,res,cap,*_=q.row('haven','parts')
                proof['fixture']={'before':qty,'roomPutOnHold':cap-res-qty,'capacity':cap}
                q.change('haven','parts',0,cap-res-qty)
                assert q.relief.racks('haven')['blocked']
            capture('full','full',6,3,0,0,17)
            if new:assert min(proof['views']['full'][k]for k in ['cover406','rackGate406'])>205
            assert proof['views']['stopped']['stock']-proof['views']['unloaded']['stock']==12
        except Exception:
            gate(ticket)
            if c.p.poll() is None and not c.exception:
                print('at',c.latest.get('at'),flush=True)
                photo('fault')
            raise
        gate(ticket)
    end=load(c.target/'end.json')
    assert end['exit']==0 and not end['exception'] and not end['closeTimeout'] and end['requested']==end['ack']
    print('press ok',mode,post,end['ack'])

if __name__=='__main__':run(*sys.argv[1:])
