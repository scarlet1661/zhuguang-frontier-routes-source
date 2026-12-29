"""T0020. One UE client, three local protocol fixtures. No camera, clock or position overrides."""
from contextlib import ExitStack,closing
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib, json, math, os, sqlite3, sys, time, uuid
from through_trial import CrewClient, Desk, M, SLOT, load, store, OUT
from district_host import running
from room_entry import district_pilot,initial_renderer
from private_room import surrogate
from traffic_support import Contact,Shelf
from watch_trial389 import version,certified,digest
from haven_pass import Visitor

SEED="818a5de98b0009c2ccd6d476b7f21b4d1e3f83fe31077652e6bbca85cdaea189"

def gate(ticket):
    if not __debug__:raise RuntimeError("Assertions required")
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE active=1 AND phase='running' AND id=?",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0020',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()


class Survey(Visitor):
    def __init__(self,c,ticket):
        super().__init__(c)
        self.port=M
        self.info={'marks':{},'approach':{},'profile':SEED,'assisted':True,'ue':1,'otherProtocolPilots':3,'realPlayers':0}
        c.deferred['ridge.json']=self.info
        action=c.action
        check=c.check
        self.gateAt=0.
        def guarded():
            if time.monotonic()>self.gateAt:
                try:gate(ticket)
                except BaseException:
                    if c.p.poll() is None:c.owned.stop()
                    raise
                self.gateAt=time.monotonic()+.55
            check()
        c.check=guarded
        def act(*args,**kw):
            result=action(*args,**kw)
            c.deferred.pop('state-%03d.json'%c.ask,None)
            return result
        c.action=act

    def locate(self,name='',photo=False):
        c=self.c
        s=c.action('state')
        assert s['dock']==self.port and not s['move'] and not s['outside'],(s['dock'],s['at'])
        sc=s['scene']
        assert sc['local']==self.port and sc['valid']
        if name:
            fields=['at','time','yaw','pitch','frame','aim','slot','busy','phase','credits','sit','stage','serial','cartVisible','carrying']
            base={k:s[k]for k in fields}
            base.update(xyz=s['xyz'])
            base.update(ship=s['data'].get('crew_view',{}).get('ship',''),labels=[x['text']for x in s['menu'] if x['on']][:20])
            self.info['marks'][name]=base
            print(name,' '.join(str(round(x))for x in s['at']),round(s['yaw'],1),round(s['pitch'],1),flush=True)
            if photo:self.photo(name)
        return s

    def see(self,k,yaw,pitch=-5):
        self.face(yaw,pitch,.46);self.pause(.43)
        self.locate(k,True)

    def walkto(self,x,y,tilt=-4):
        for j in range(2):
            before=self.c.latest['at'][:]
            if self.gait(x,y,tilt):return
            if math.dist(before,self.c.latest['at'])<4. and j:break
        raise AssertionError(('walk blocked',x,y,self.c.latest['at']))

    def steps(self,path):
        for item in path:self.walkto(*item)


    def walk(self,shelf):
        c=self.c
        c.key('E');self.wait(lambda a:not a['sit'],'stand',6);self.pause(1.32)
        self.steps([(102,-9),(4,27),(3,187)])
        self.locate('inside')
        self.steps([(3,434,-21),(531,430,-27),(546,889,-10)])
        self.locate('exit')
        shelf.tick()
        self.steps([(246,902),(247,1200)])
        self.see('path',0,-6)
        self.steps([(2360,1200),(4556,1200)])
        shelf.tick()
        self.see('desk',0,-3)
        assert self.info['marks']['desk']['aim']=='surface_service'
        self.steps([(2360,1200)])
        self.see('return',-151,1)
        self.steps([(247,1198),(246,900),(534,884)])
        self.locate('loop')
        self.steps([(531,430),(4,431,20),(3,120),(4,27),(140,3),(567,-53)])
        self.face(math.degrees(math.atan2(-c.latest['at'][1],676-c.latest['at'][0])),-26,.46)
        self.wait(lambda a:a['aim']=='seat','seat',5)
        c.key('E');self.wait(lambda a:a['sit'],'sit',6);self.pause(1.21)
        z=self.locate('reboarded')
        assert z['sit'] and math.dist(z['at'][:2],[725,0])<3
        marks=self.info['marks']
        assert math.dist(marks['exit']['at'],marks['loop']['at'])<53
        assert all(abs(marks[k]['at'][2]+74.4)<3 for k in ('path','exit','desk','return','loop'))

def run(n,ticket,operation):
    assert operation in ('protocol','survey','walk408','protocol408')
    gate(ticket)
    ver,pin=version(n)
    src=OUT/'tests/passage273-61d1cb/approach-fixture.json'
    data=json.loads(certified(src,SEED)['payload'])
    assert data['stage']=='available' and not data['flight']['dock']
    assert data['flight']['stellar_transfer']['path']['source']['arrival_fix']==3
    name="ridge"+n+"-"+uuid.uuid4().hex[:6]
    print(name,pin,flush=True)
    with TemporaryDirectory(dir=OUT,prefix="ridge-") as td, ExitStack() as stack:
        root=Path(td).resolve()
        rev='test-'+ver
        lane,invite=stack.enter_context(running(root/"authority.db","127.0.0.1",rev,local=True))
        def resident(slot):
            proxy,port,profile=stack.enter_context(district_pilot(root,rev,"ZG2-"+invite[4:],str(slot)))
            return proxy,port,(profile/"lane-pilot.key").read_text("ascii")
        traffic=[]
        for slot in (1,2,3):
            proxy,_,k=resident(slot)
            q=Contact()
            q.g=proxy;q.seq={};q.session={}
            q.connect(k)
            q.pose(k)
            q.ship(k,"accept");q.ship(k,"load")
            traffic.append((q,k))
        shelf=Shelf(traffic)
        proxy4,port,fourth=resident(4)
        ident=hashlib.sha256(lane.actor(surrogate(fourth,lane.world)).encode("ascii")).hexdigest()
        pilot=Contact();pilot.g=proxy4;pilot.seq={};pilot.session={}
        pilot.connect(fourth);pilot.pose(fourth)
        pilot.act(fourth,"test-rejoin-empty","ballast_clear",serial=1)
        assert pilot.pose(fourth,"",(0,0,-30))["clearance"]["approachSlot"]==3
        pilot.pose(fourth,"",(0,0,-100),transfer=True)
        def clearance():
            with lane.lock:
                assert ident in lane.sessions
                return lane.berths.current(ident) or {}
        gate(ticket)
        old=operation.endswith('408')
        parent=SEED
        if old:
            # Recover only the authority side at the berth already assigned on the previous run.
            assert n=='408'
            prior='ridge408-ab31fd'
            src=OUT/'profiles'/prior/SLOT
            parent='57467633b3af5d303c942565d3e44b54c4a6bc1cb1ba0f129669115d7bca3891'
            anchor=json.loads(certified(src,parent)['payload'])
            assert anchor['flight']['dock']==M and anchor['flight']['quay_one'] and anchor['crew_view']['seated']
            shelf.tick()
            assert pilot.sample(fourth,-56,120,364)['queue']==1
            peer,token0=traffic[0]
            assert peer.sample(token0,-98,120,300)['phase']=='approach'
            shelf.release=True
            assert pilot.sample(fourth,-56,120,364)['berth']=='01'
            assert pilot.sample(fourth,0,120,364)['locked']
            assert pilot.sample(fourth,0,30,42)['descent']
            assert pilot.sample(fourth,0,0,42,M)['phase']=='docked'
        if operation.startswith('protocol'):
            shelf.tick()
            print('fourth',clearance()['phase'],clearance().get('approachSlot'))
            return
        c=CrewClient(ver,name,name,720,5,timeout=335,joint_port=port)
        assert not any(c.user.iterdir()) and c.user.parent==OUT/'profiles'
        target=c.user/SLOT
        assert target.resolve()==target and initial_renderer(c.user)
        gate(ticket)
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as f:f.write(src.read_bytes())
        assert digest(target)==parent
        token=c.user/'lane-pilot.key'
        with token.open('x',encoding='ascii') as f:f.write(fourth)
        stack.callback(token.unlink,missing_ok=True)
        gate(ticket)
        t=Survey(stack.enter_context(c),ticket)
        assert not c.settings['screenCaptured'] and not c.settings['osInput'] and c.settings['existing']
        t.info.update(profile=parent,game=pin,script=digest(Path(__file__)))
        def mark(k):
            now=clearance()
            rec=c.latest
            t.info['approach'][k]={u:rec[u] for u in ('time','yaw','pitch','at','frame','dock','xyz','stage','sit','slot')}
            t.info['approach'][k].update(berth=now.get('berth'),phase=now.get('phase'))
            print(k,rec['xyz'],now.get('phase'),flush=True)
            t.photo(k)
        try:
            t.wait(lambda a:not a['cover'] and a['title'],'entry',80)
            t.pause(1.02);t.press('继续游戏')
            t.wait(lambda a:a['started'] and not a['cover'] and a['sit'],'helm',36)
            t.pause(1.)
            arm=c.action('state','quay')
            if old:
                assert arm['dock']==M and clearance()['berth']=='01'
            else:
                assert not arm['dock'] and clearance()['approachSlot']==3
                if not arm['move']:c.key('C')
                last='';end=time.monotonic()+172;tick=0.
                while time.monotonic()<end:
                    now=time.monotonic()
                    if now>=tick:
                        shelf.tick();tick=now+1.5
                    cur=clearance()
                    phase=cur.get('phase')
                    if phase!=last:
                        print(phase,c.latest['xyz'],flush=True)
                        last=phase
                    if phase=='approach' and cur.get('queue') and not shelf.release:shelf.yield_lane(t,clearance)
                    shelf.look(t,lane,ident)
                    p=c.latest['xyz']
                    if phase=='assigned':
                        assert cur['berth']=='01' and cur['offsetZ']==42
                        if p[2]<=-3900. and 'high' not in t.info['approach']:mark('high')
                        if cur.get('descent') and 'vertical' not in t.info['approach']:
                            assert math.dist([p[0],p[2]],[4200.,-4158.])<.65
                            mark('vertical')
                    if phase=='docked' and c.latest['dock']==M:break
                    c.check();t.pause(.044)
            t.pause(1.4)
            z=t.locate('parked')
            assert z['credits']==0 and not any(z['slot']) and z['sit']
            assert clearance()['phase']=='docked' and clearance()['berth']=='01'
            assert shelf.release and (old or shelf.observed)
            mark('parked')
            assert list(t.info['approach'])==(['parked'] if old else ['high','vertical','parked'])
            t.walk(shelf)
            assert clearance()['phase']=='docked'
            t.info.update(checked=True)
        except Exception:
            gate(ticket)
            if c.p.poll() is None and not c.exception and c.lastFrame[1]:
                print('stop',c.latest.get('message'),c.latest.get('at'),c.latest.get('xyz'),flush=True)
                c.save_frame('fault',c.lastFrame)
            raise
        gate(ticket)
    gate(ticket)
    end=load(c.target/'end.json')
    assert end['exit']==0 and not end['exception'] and not end['closeTimeout']
    assert end['requested']==end['ack']>0
    print('verified',name,end['ack'],end['closeSeconds'])

if __name__=='__main__':run(*sys.argv[1:])
