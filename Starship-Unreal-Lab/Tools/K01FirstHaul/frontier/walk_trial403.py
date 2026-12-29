"""T0017. Real movement input in an offscreen client from isolated pilot profiles.
The only scripted district traffic is other ships occupying earlier berths.
Hold the same server identity over a complete client shutdown. No teleport.
"""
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
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0017',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()

def arrival():
    r=certified(OUT/'profiles/co205-d6d3f8a'/SLOT,SEAT)
    data=json.loads(r['payload'])
    assert data['crew_view']['seated'] and data['flight']['dock']=='haven' and data['stage']=='available'
    return r

def restore(path):
    assert path.resolve()==path and path.stat().st_nlink==1
    data=load(path)
    assert blake3(data['payload'].encode()).hexdigest()==data['blake3']
    return json.loads(data['payload'])

class Walker(Visitor):
    def __init__(self,c,ticket,pier,port='haven'):
        super().__init__(c)
        self.port=port;self.pier=pier
        self.ticket=ticket
        self.last=0
        self.info=dict(dock=port,pier=pier,marks={},assisted=True,realPlayers=0,script=digest(Path(__file__)))
        c.deferred['walk.json']=self.info
        action=c.action
        check=c.check
        def guarded():
            if time.monotonic()-self.last>.55:
                try:gate(ticket)
                except BaseException:
                    if c.p.poll() is None:c.owned.stop()
                    raise
                self.last=time.monotonic()
            check()
        c.check=guarded
        def act(*args,**kw):
            result=action(*args,**kw)
            # Only keep purposeful photos and the numerical path tolerances.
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
            base.update({k:y for k,y in sc.items()if '403'in k or k in ('frontGate','backGate')})
            base.update(ship=s['data'].get('crew_view',{}).get('ship',''),labels=[x['text']for x in s['menu'] if x['on']][:20])
            self.info['marks'][name]=base
            print(name,' '.join(str(round(x))for x in s['at']),base.get('home403'),round(sc.get('gate403',0),2),s['busy'],flush=True)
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

    def begin(self,prev=None):
        c=self.c
        self.wait(lambda a:not a['cover'] and a['title'],'entry',80)
        self.pause(1.02);self.press('继续游戏')
        self.wait(lambda a:a['started'] and not a['cover'] and not a['title'],'continue',36)
        self.pause(1.59)
        if self.port=='haven':
            self.wait(lambda a:a.get('scene',{}).get('home403')==self.pier,'pier',18)
            if c.joint_port is not None:
                q=c.action('state','quay')['visiting']
                assert q['home']==self.pier and q['hasPiers']
        s=self.locate('resumed' if prev else 'aboard')
        if prev:
            assert not s['sit']
            gap=math.dist(s['at'],prev['at'])
            angle=abs((s['yaw']-prev['look'][1]+180)%360-180)
            self.info.update(reopened_error_cm=gap,reopened_yaw=angle)
            assert gap<3 and angle<.1,(prev,s['at'])
        return s

    def sending(self):
        assert self.port=='haven' and self.pier==1
        self.press('本港委托')
        if not any(x['text']=='接取委托' for x in self.buttons()):self.press('委托    2')
        self.press('接取委托')
        self.press('一键装货')
        s=self.locate('working')
        assert s['busy'] and s['stage']=='rendezvous' and s['pending']==12 and sum(s['slot'])==0 and s['cargo']=='装货入舱'
        self.press('航行')

    def leave(self):
        c=self.c
        c.key('E');self.wait(lambda a:not a['sit'],'stand');self.pause(1.28)
        self.steps([(102,-9),(4,27),(3,187)])
        self.locate('inside')
        self.steps([(3,434,-21),(530,430,-27),(546,889,-10)])
        s=self.locate('apron',self.port=='haven' and self.pier==1)
        if self.port=='haven' and self.pier==1:assert s['busy'] and s['scene']['guard403']==0
        self.steps([(-1890,882),(-2170,-1140),(-4450,-1140),(-5220,-1140)])
        self.see('lock',180,-4)

    def aboard(self):
        c=self.c
        self.steps([(-4510,-1140),(-2170,-1140),(-1900,885),(550,880),(531,430),(4,431,20),(3,120)])
        self.locate('returned')
        self.steps([(4,27),(140,3),(567,-53)])
        self.face(math.degrees(math.atan2(-c.latest['at'][1],676-c.latest['at'][0])),-26,.46)
        self.wait(lambda a:a['aim']=='seat','own seat',6);c.key('E')
        self.wait(lambda a:a['sit'],'seated',5);self.pause(1.22)
        s=self.locate('reboarded',True)
        assert s['sit'] and math.dist(s['at'][:2],[725,0])<3

    def outbound(self):
        self.leave()
        y=8800*(self.pier-1)
        self.steps([(-6130,-1140),(-9130,-1140,15),(-11960,-1140)])
        self.see('hall',110,0)
        self.c.key('V');self.c.key('C');self.pause(.43)
        s=self.locate('inhibited')
        assert not s['sit'] and not s['outside'] and not s['move']
        self.steps([(-12540,-20),(-12093,1100),(-12093,5480,8)])
        self.see('gallery',90,3)
        self.c.key('M');self.pause(.63);self.locate('map',True);self.c.key('M');self.pause(.43)
        self.walkto(-12093,11690+y,6)
        self.see('hub',45,-2)
        self.steps([(-9235,14604+y),(-8170,16188+y)])
        self.see('window',45,-4)
        self.pause(.61)

    def inward(self):
        y=8800*(self.pier-1)
        self.steps([(-9260,14540+y),(-12093,11706+y),(-12093,741,-14),(-12093,-1140)])
        self.locate('backhall')
        self.steps([(-9050,-1140,-11),(-6010,-1140,-18)])
        self.locate('backgate')
        self.aboard()

def test_client(v,name,profile,port,key,backup,fn,ticket):
    gate(ticket)
    c=CrewClient(v,name,profile,720,3,timeout=390,joint_port=port)
    slot=c.user/SLOT
    assert c.user.parent==OUT/'profiles' and c.user.resolve()==c.user and slot.resolve()==slot
    if backup is not None:
        assert not any(c.user.iterdir())
        assert initial_renderer(c.user)
        slot.parent.mkdir(parents=True,exist_ok=True)
        store(slot,backup)
    token=c.user/'lane-pilot.key'
    assert not token.exists()
    src=digest(slot)
    gate(ticket)
    with ExitStack() as st:
        if key:
            with token.open('x',encoding='ascii') as f:f.write(key)
            st.callback(token.unlink,missing_ok=True)
        st.enter_context(c)
        assert not c.settings['screenCaptured'] and not c.settings['osInput'] and c.settings['existing']
        try:walker=fn(c)
        except Exception:
            gate(ticket)
            print('Stopped',c.latest.get('at'),c.latest.get('message'),[b['text'] for b in c.latest.get('menu',[]) if b['on']][:12],flush=True)
            if c.lastFrame[1] and not c.exception and c.p.poll() is None:c.save_frame('fault',c.lastFrame)
            raise
        walker.info.update(sourceSave=src)
        gate(ticket)
    gate(ticket)
    result=load(c.target/'end.json')
    assert not result['exception'] and result['exit']==0 and not result['closeTimeout']
    assert result['requested']==result['ack']>0
    return walker,restore(slot)

def run(n,ticket,mode):
    gate(ticket)
    assert mode in ('h1','h2','h3') and n in ('403','404')
    pier=int(mode[1])
    v,signature=version(n)
    name='pierwalk'+n+'-'+mode+'-'+uuid.uuid4().hex[:6]
    print(name,flush=True)
    with TemporaryDirectory(dir=OUT,prefix='walk-')as td,ExitStack()as stack:
        base=Path(td).resolve()
        rev='test-'+v
        lane,invite=stack.enter_context(running(base/'world.db','127.0.0.1',rev,local=True))
        def resident(i):
            proxy,port,folder=stack.enter_context(district_pilot(base,rev,'ZG2-'+invite[4:],str(i)))
            return proxy,port,(folder/'lane-pilot.key').read_text('ascii')
        for j in range(1,pier):
            proxy,_,key=resident(j)
            enter(proxy,key,j)
        proxy,port,key=resident(pier)
        # Join while the other sessions are live (the lane expires idle peers in 4s).
        # A normal UE rejoin after shader loading must see that saved address.
        enter(proxy,key,pier)
        assert sorted(x[0] for x in lane.db.execute("SELECT pier FROM district_address"))==list(range(1,pier+1))
        if pier==1:port=key=None # exercise the standard local cargo contract
        def walk_out(c):
            t=Walker(c,ticket,pier)
            s=t.begin()
            assert s['sit'] and s['stage']=='available'
            if pier==1:t.sending()
            t.outbound()
            return t
        out,one=test_client(v,name,name,port,key,arrival(),walk_out,ticket)
        where=one['crew_view']
        assert where.get('pier',1)==pier and where['ship']=='legacy-kestrel-0001' and not where['seated'],where
        if pier==1:
            assert sum(out.info['marks']['window']['slot'])==12
        assert math.dist(where['at'],out.info['marks']['window']['at'])<4,where
        def walk_back(c):
            t=Walker(c,ticket,pier)
            t.begin(where);t.inward()
            return t
        back,two=test_client(v,name+'-back',name,port,key,None,walk_back,ticket)
        assert two['crew_view']['seated'] and two['crew_view']['ship']==where['ship']
        assert two['flight']['dock']=='haven' and two['crew_view'].get('pier',1)==pier
        assert two['credits']==one['credits']
        gate(ticket)
        store(OUT/'tests'/name/'link.json',dict(bay=pier,there=name,back=name+'-back',loaded=where['at'],returned=two['crew_view']['at'],
              owner=where['ship'],unchanged=one['credits']==two['credits'],authored=signature))
        print('verified',pier,back.info['reopened_error_cm'],flush=True)

if __name__=='__main__':run(*sys.argv[1:])
