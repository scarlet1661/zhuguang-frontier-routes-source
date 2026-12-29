"""T0025. Four independent copies of a private Haven flight. No time or pose injection.
Monitor offscreen GPU readbacks and the game's own stereo submix, never the desktop.
"""
import sys
import time
import uuid

from slot_trial333 import version, OUT, SLOT, load, digest
from rig import Cockpit, put
from native_movie import NativeMovie
from pilot import Pilot
from contextlib import closing
import sqlite3

MARK='views303-bf0307'
SAVE='5427b866d4af892c24c96a9c31ca7b386b1b4cfc34edd851a6f4ce421ddb94d3'


def gate(ticket):
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=3)) as d:
        assert d.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert d.execute("select id from tasks where state='W'").fetchall()==[('T0025',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()


class Watch(Pilot):
    def __init__(self,c,ticket):
        super().__init__(c)
        self.ticket=ticket
        self.next_check=0
        self.check()
        self.report={'game':c.settings['programme'],'steps':{},'assisted':True,'realPlayers':0}
        self.c.deferred['passage.json']=self.report
    def check(self):
        if time.monotonic() > self.next_check:
            gate(self.ticket)
            self.next_check=time.monotonic()+.55
        self.c.check()
    def pause(self,n):
        stop=time.monotonic()+n
        while time.monotonic()<stop:
            self.check()
            time.sleep(max(0,min(stop-time.monotonic(),.35)))
    def wait(self,pred,reason,seconds=8):
        until=time.monotonic()+seconds
        while time.monotonic()<until:
            self.check()
            if pred(self.c.latest):return self.c.latest
            time.sleep(.025)
        s=self.c.latest
        raise TimeoutError((reason,[s.get(k)for k in ('stage','dock','move','pending','busy','speed','sit','message')]))
    def read(self):
        self.check()
        s=self.c.action('state')
        self.c.deferred.pop('state-%03d.json'%self.c.ask,None)
        return s


def trial(n,ticket,view):
    gate(ticket)
    assert view in ('chair','side','hull','calm')
    v,stamp=version(n)
    tag=f'slip{n}-{view}-'+uuid.uuid4().hex[:6]
    print(tag,stamp,flush=True)
    src=OUT/'profiles'/MARK/SLOT
    assert src.resolve()==src and digest(src)==SAVE
    c=Cockpit(v,tag,tag,1080,3,timeout=180)
    assert not any(c.user.iterdir())
    dest=c.user/SLOT
    assert dest.resolve()==dest
    dest.parent.mkdir(parents=True)
    with dest.open('xb') as f:f.write(src.read_bytes())
    assert digest(dest)==SAVE
    cfg=c.user/'Saved/Config/Windows/GameUserSettings.ini'
    gate(ticket)
    with c:
        t=Watch(c,ticket)
        assert not c.settings['osInput'] and not c.settings['screenCaptured']
        assert c.settings['programme']==stamp and c.settings['existing']
        t.wait(lambda s:not s['cover'] and s['title'],'title',68)
        t.pause(.85)
        if view=='calm':
            t.press('设置')
            def reduced():
                return next(k['text'] for k in t.buttons() if k['text'].startswith('减少动态效果'))
            assert reduced().endswith('关')
            t.press('减少动态效果')
            t.report['setting']=reduced()
            assert t.report['setting'].endswith('开')
            t.press('返回')
        t.press('继续游戏')
        t.wait(lambda s:s['started'] and not s['cover'] and s['sit'],'sit',24)
        t.pause(1.32)
        s=t.read()
        assert s['dock']=='haven' and not s['busy'] and not s['outside'] and not s['paused']
        t.report.update(seed=MARK,seedSha=SAVE,view=view,movieHz=30,hullStart=s['yaw'])
        print('clear',s['stage'],s['to'],s['yaw'],s['pitch'],flush=True)
        c.key('C')
        t.wait(lambda a:a['qPhase']=='orbital_depart','out of port',85)
        if view=='side':
            t.face(57.,-2.,.78)
            t.wait(lambda a:abs(a['yaw']-57.)<1.1,'quarter glass',3)
        elif view=='hull':
            c.key('V')
            t.wait(lambda a:a['outside'],'chase view',3)
        put(c.vm,36,40)
        t.wait(lambda a:a['qPhase']=='orbital_depart'and a['qClock']>2.9,'start buffer',7)
        gate(ticket)
        c.encoder=NativeMovie(c.target,30)
        c.live=True
        try:
            t.wait(lambda a:a['qPhase']=='charge','charge',9)
            q=t.wait(lambda a:a['qPhase']=='cruise','cruise',5)
            print('cruise',q['qDuration'],q['yaw'],q['to'],q['outside'],flush=True)
            assert q['to']=='relay' and 15<=q['qDuration']<=25
            if view=='calm':
                # Compare head-on at identical coordinates until high speed, then
                # check that both changes of view are silent across the same leg.
                t.wait(lambda a:a['qClock']>=11.7,'high',16)
                c.key('V')
                t.wait(lambda a:a['outside'],'chase')
                t.pause(1.75)
                c.key('V')
                t.wait(lambda a:not a['outside'],'cockpit')
                t.face(-44.,-7.,.93)
                t.pause(1.08)
                t.face(0.,-8.,.93)
            t.wait(lambda a:a['qPhase']=='exit','exit',30)
            t.wait(lambda a:a['qPhase']=='orbital_arrive','relock',6)
            t.pause(1.32)
            a=t.read()
            print('arrive',a['sound'],a['qEdge'],flush=True)
            assert a['credits']==s['credits'] and a['slot']==s['slot']
            assert a['sound'][5:9]==[1,1,1,1]
            assert a['outside']==(view=='hull')
        finally:
            c.live=False
            put(c.vm,36,0)
    gate(ticket)
    assert digest(src)==SAVE
    if view=='calm':assert 'ReducedMotion=True' in cfg.read_text(encoding='utf-8-sig')
    info=load(c.target/'capture.json')
    print('recorded',tag,info['duration'],info['peak'],info['clockError95ms'],flush=True)


if __name__=='__main__':
    for lane in sys.argv[3:]:
        trial(sys.argv[1],sys.argv[2],lane)
