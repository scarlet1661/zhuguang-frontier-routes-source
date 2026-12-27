"""304 workstand: identify the mounted assembly, compare from the same camera,
then test reach with normal player movement. No new game action for the doors.
"""
from pathlib import Path
import sys,math,uuid
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pilot import Pilot,Cockpit
from isolate import OUT,load,store,digest

class Walk(Pilot):
    def state(self,comparison=0,sight=0):
        s=self.c.action('state','bench304',comparison=comparison,sight=sight)
        self.c.deferred.pop('state-%03d.json'%self.c.ask,None)
        return s
    def mark(self,name,photo=False):
        return self.state()
    def save(self,label,photo=False):
        s=self.state()
        record={k:s[k] for k in ('at','yaw','pitch','aim','time','message','dock','sit','bench304')}
        self.record[label]=record
        self.c.deferred['station.json']=self.record
        p=s['bench304']
        print(label,'aim',s['aim'] or '-',p.get('fitted'),p.get('eye'),p['emergency'],flush=True)
        if photo:self.photo(label)
        assert s['dock']=='haven' and not s['sit']
        assert p['stock']==p['workstand']==1 and p['triangles']==49024 and p['materials']==11,p
        assert p['aligned'] and p['passable'] and not p['locked'],p
        assert p['plain']!=p['fitted'] and p['plain']==label.endswith('-old'),p
        return record

    def compare(self,code,title,expected):
        # Change only the mesh. One view target for both passes.
        self.state(comparison=1,sight=code)
        self.pause(1.4)
        a=self.save(title+'-old',True)['bench304']
        self.state(comparison=2)
        self.pause(1.4)
        b=self.save(title+'-new',True)['bench304']
        assert not a['actualPawn'] and not b['actualPawn'] and not a['emergency']
        for key in ('eye','ray','fov','emergency'):assert a[key]==b[key],(key,a,b)
        assert math.dist(a['eye'],expected)<.05 and abs(a['fov']-76)<.05,a

    def sight(self,name,point,photo=False):
        obs=self.state()['bench304']
        assert obs['actualPawn'] and obs['fitted']
        dx,dy,dz=[a-b for a,b in zip(point,obs['eye'])]
        self.face(math.degrees(math.atan2(dy,dx)),math.degrees(math.atan2(dz,math.hypot(dx,dy))),.45)
        self.pause(.34)
        r=self.save(name,photo)
        b=r['bench304']
        distance=math.dist(b['eye'],point)
        raypoint=[x+distance*k for x,k in zip(b['eye'],b['ray'])]
        r.update(want=point,aimErrorCm=math.dist(raypoint,point))
        assert r['aimErrorCm']<2. and b['actualPawn'],r
        return r

def run(version='crossing304'):
    assert __debug__ and version=='crossing304'
    fit=load(OUT/'tests/bench304-fit/measured.json')
    assert digest(Path(__file__).with_name('bench100.inl'))==fit['sha256']['frontier/bench100.inl']
    aim=fit['aim']
    token='bench304-'+uuid.uuid4().hex[:6]
    print(token,flush=True)
    with Cockpit(version,token,token,1080,4,timeout=210) as c:
        t=Walk(c)
        t.fresh()
        t.walk(-220,6,-9)
        t.walk(-611,14,-6)
        t.face(164,-9,.75)
        t.pause(.94)
        start=t.save('arrival',True)['bench304']
        assert start['actualPawn'] and not start['emergency']
        t.compare(1,'front',[-756.9,2.4,166.1])
        t.compare(2,'side',[-846.,118.,166.1])
        t.compare(3,'low',[-790.,30.,100.])
        t.state(sight=4)
        t.pause(.55)
        assert t.state()['bench304']['actualPawn']
        t.walk(-772,1,-10)
        t.face(180,-12,.38)
        t.pause(.53)
        t.save('standing',True)
        assert t.sight('too-far',aim['isolator dial'])['aim']!='power'
        t.walk(-845,43,-10)
        t.pause(.42)
        for key in ('driver grip','tong insulator 1','mallet head','key 1 forging','hopper 2',
                    'work light lens','service plate','locker door 1'):
            r=t.sight(key.replace(' ','-'),aim[key],key=='driver grip')
            assert not r['aim'] and not r['bench304']['emergency'],r
        for direction in ([0,11,0],[0,-11,0],[0,0,11],[0,0,-11]):
            sample=[x+k for x,k in zip(aim['isolator dial'],direction)]
            assert not t.sight('offset-'+str(direction),sample)['aim']
        on=t.sight('dial',aim['isolator dial'],True)
        assert on['aim']=='power' and not on['bench304']['emergency'],on
        for flag,label in [(True,'emergency'),(False,'restored')]:
            c.key('E')
            t.pause(.89)
            r=t.save(label,flag)
            assert r['bench304']['emergency']==flag and r['aim']=='power',r
        t.face(0,-13)
        t.walk(-617,14,-9)
        t.save('returned')
        home=c.target
        for key in list(c.deferred):
            if key.startswith('state-'):del c.deferred[key]
    end=load(home/'end.json')
    assert not end['exit'] and end['normalWindowChecks'] and not end['exception'] and not end['closeTimeout']
    assert not c.settings['screenCaptured'] and not c.settings['osInput']
    store(home/'validated.json',dict(version=version,programme=c.settings['programme'],fixture=c.settings['exe'],
          matched=['front','side','low'],heightCm=[166.1,166.1,100],low='survey camera only',
          controls='stock E at dial on and off, silent tools, bin, plate and cabinet. No cabinet animation.',
          source=digest(home/'station.json'),fit=digest(OUT/'tests/bench304-fit/measured.json'),
          photos={x.stem:digest(x) for x in home.glob('*.png')},windows=end['normalWindowChecks']))
    print('verified',token,flush=True)

if __name__=='__main__':run(*sys.argv[1:])
