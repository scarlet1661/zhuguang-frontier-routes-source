"""Observe measured reverse clearance in the local 402 twin. No ordinary flight or live profile."""
from pathlib import Path
import sys,time,uuid,sqlite3,math,re,json
from contextlib import closing
from watch_trial389 import Roster, Cockpit, SLOT, OUT, enabled, flat, version, load, digest, certified, envelope
PROOF='0d92a38863a0342b894e1282e862b2260c412072787127ceb9a76a0a04e928ab'
SOURCE='field204-ac66d0/submission.json'

def live(ticket):
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=3)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE id=? AND active=1 AND phase='running'",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0023',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()


def simple(value):
    return ''.join(value.split())


class Screen(Roster):
    def check(self):
        if time.monotonic()>self.next_check:
            live(self.ticket)
            self.next_check=time.monotonic()+.45
        self.c.check()

    def wait(self,pred,reason,seconds=8):
        super().wait(pred,reason,seconds)
        return self.c.latest

    def mark(self,name,photo=True):
        return self.read()

    def seat(self):
        self.wait(lambda s:s['title'] and not s['cover'],'title',45)
        self.pause(.84)
        self.press('继续游戏')
        self.wait(lambda s:s['started'] and not s['cover'],'start',32)
        self.pause(1.86)
        at=self.read()
        if not at['sit']:
            if at['at'][0]<120:self.walk(137,3)
            for _ in range(4):
                a,b,_=self.read()['at']
                dist=math.hypot(574-a,-54-b)
                if dist<24:break
                self.face(math.degrees(math.atan2(-54-b,574-a)),-6)
                self.go("W",dist/400)
                self.pause(.32)
            self.sit()
        assert self.read()['sit']
        s=self.read()
        if any(x in ''.join(enabled(s)) for x in ['交易','委托','航图']):self.press('航行')
        self.pause(.55)

    def query(self):
        self.check()
        s=self.c.action('state','stern401')
        self.c.deferred.pop('state-%03d.json'%self.c.ask,None)
        return s['stern401']

    def pose(self,key,delay=.81,photo=True):
        self.check()
        self.c.action('stern401',key)
        self.pause(delay)
        sample=self.query()
        self.report['steps'][key]=sample
        if photo:self.photo(key)
        print(key,sample['lcd'][:93].replace('\n',' / '),flush=True)
        return sample

    def measure(self,mode):
        self.seat()
        self.report['start']=self.query()
        pilot=self.read()
        assert pilot['data']['economy']['market']['last_port']=='outer_hub' and pilot['data']['destination']=='haven' and not pilot['dock']
        verdict=[]
        def expect(b,why):
            if not b:verdict.append(why)
        rows={
            'door':(56,0,0,('左 7.3 m','右 7.4 m','船尾 57.0 m','门框')),
            'port':(7,-1.32,0,('左 0.5 m','右 3.1 m','船尾 8.0 m')),
            'mid':(7,0,0,('左 1.8 m','右 1.8 m','船尾 8.0 m')),
            'starboard':(7,1.32,0,('左 3.1 m','右 0.5 m','船尾 8.0 m')),
            'yaw':(7,.52,10,('左 0.8 m','右 3.0 m','船尾 7.2 m')),
            'touch':(.15,0,0,('船尾 1.2 m','左 1.8 m','右 1.8 m')),
            'over':(7,2.1,0,('右 超 0.3 m','左 3.9 m')),
        }
        for k,(x,y,a,tokens) in rows.items():
            r=self.pose(k,2.2 if k=='door' else .82)
            label=r['lcd']
            expect(r.get('lens') and r['manual'] and r['seated'] and '后视 ·' in label and '保持' in label,k+' live')
            expect(abs(x-r.get('stop',-99))<.005 and abs(y-r['y'])<.005 and abs(a-r['yaw'])<.01,k+' pose')
            expect(all(t in label for t in tokens) and (k=='door' or '泊线'in label),k+' distance')
        lost=self.pose('loss',.46)
        expect(not lost.get('lens') and '后视失效' in lost['lcd'],'loss')
        restored=self.pose('recover',.74,False)
        expect(restored.get('lens') and '后视 ·' in restored['lcd'],'restore')
        moving=self.pose('drift',.75)
        self.pause(.48)
        later=self.query()
        self.report['moving']=later
        expect('接近 1.5 m/s' in moving['lcd'] and '接近 1.5 m/s' in later['lcd'] and moving['stop']-later['stop']>.48,'rate')
        # A 25% strafe at 30 degrees projects +/-1.5 m/s along the room.
        # At 0 degrees that same input is entirely transverse.
        def verify_axis(row,end,side):
            return abs((end['y']-row['y']) + side*math.sqrt(3.)*(end['stop']-row['stop']))<.015
        expect(verify_axis(moving,later,1) and abs(moving['yaw']-30)<.1,'drift-axis')
        away=self.pose('away',.73,False)
        self.pause(.47)
        leave=self.query()
        self.report['retreat']=leave
        expect('远离 1.5 m/s' in away['lcd'] and '远离 1.5 m/s' in leave['lcd'] and leave['stop']-away['stop']>.42,'retreat')
        expect(verify_axis(away,leave,1) and abs(away['yaw']-30)<.1,'retreat-axis')
        slide=self.pose('slide',.76,False)
        self.pause(.45)
        lateral=self.query()
        self.report['lateral']=lateral
        expect('保持' in slide['lcd'] and '保持' in lateral['lcd'] and lateral['y']-slide['y']>.9 and abs(lateral['stop']-slide['stop'])<.005,'sideways')
        normal=self.pose('out',.68)
        expect('后视' not in normal['lcd'] and '尾线' not in normal['lcd'] and len(normal['lcd'])>3,'out')
        self.report.update(checks=29,fail=verdict)
        assert not verdict,verdict

def run(n,ticket,mode):
    live(ticket)
    v,game=version(n)
    assert v=='crossing402' and mode=='poses'
    tag=f'astern{n}-'+uuid.uuid4().hex[:6]
    print(tag,flush=True)
    source=OUT/'tests'/SOURCE
    # A synthetic arrival needs a distinct real port of origin. A docked
    # haven save overwrites Flight.OriginPort from its market at the next tick.
    raw=certified(source,PROOF)
    v0=json.loads(raw['payload'])
    assert v0['stage']=='available' and v0['economy']['market']['last_port']=='outer_hub'
    assert not v0['loaded'] and 'crew'not in v0['economy']
    v0.update(destination='haven',secured=True,life=True,power=True,
              flight=dict(dock='',pos=[0,0,-56],yaw=0,pitch=0,scene_context='haven'))
    payload=json.dumps(envelope(raw,v0),ensure_ascii=False).encode('utf8')
    c=Cockpit(v,tag,tag,720,6,timeout=144)
    c.stern_pose401=True
    assert c.user.parent==OUT/'profiles' and not any(c.user.iterdir())
    slot=c.user/SLOT
    assert slot.resolve()==slot
    live(ticket)
    slot.parent.mkdir(parents=True)
    with slot.open('xb') as dest:dest.write(payload)
    assert slot.read_bytes()==payload and slot.stat().st_nlink==1
    stamp=digest(slot)
    live(ticket)
    with c:
        t=Screen(c,ticket)
        c.deferred['astern.json']=c.deferred.pop('roster.json')
        t.report.update(size=[1280,720],seed=stamp,source=PROOF,script=digest(Path(__file__)))
        assert not c.settings['osInput'] and not c.settings['screenCaptured']
        assert c.settings['programme']==game and c.settings['existing']
        assert '-FirstHaulStern401'in c.settings['args'] and '-WayfarerSharedLane'not in c.settings['args']
        try:t.measure(mode)
        except Exception:
            live(ticket)
            s=t.read()
            t.report['last']=dict(words=s['words'],menu=s['menu'])
            print('at',enabled(s)[-11:],s['words'][-10:],flush=True)
            if c.lastFrame[1] and not t.report['steps']:t.photo('failure')
            raise
        t.pause(.55)
    live(ticket)
    done=load(c.target/'end.json')
    assert done['exit']==0 and not done['closeTimeout'] and done['ack']==done['requested']>0
    assert done['lastLayout'][:2]==[1280,720] and not done['exception']

if __name__=='__main__':
    run(*sys.argv[1:])
