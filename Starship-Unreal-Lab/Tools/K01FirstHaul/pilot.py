"""Player-view acceptance. No coordinate overrides, game clock manipulation or save editing."""
from journey import *
from harvest import open_save,enabled
import math
class Pilot(Trip):
    def face(self,yaw,pitch=-6.,sec=None):
        s=self.c.action("state")
        x=(yaw-s['yaw']+180)%360-180
        y=pitch-s['pitch']
        self.turn(x/2.2,y/2.2,sec or min(1.53,.28+abs(x)*.0072))
    def walk(self,x,y,tilt=-6):
        before=self.c.action("state")
        a,b,h=before['at']
        dist=math.hypot(x-a,y-b)
        self.face(math.degrees(math.atan2(y-b,x-a)),tilt)
        self.go('W',dist/400)
        self.pause(.19)
        s=self.c.action("state")
        err=math.hypot(s['at'][0]-x,s['at'][1]-y)
        if err>32:
            self.mark('short-'+str(self.c.ask))
            raise RuntimeError((x,y,s['at']))
    def sit(self):
        c=self.c;s=c.action('state')
        self.face(math.degrees(math.atan2(-s['at'][1],676-s['at'][0])),-26,.46)
        self.pause(.43)
        self.wait(lambda a:a['aim']=='seat','aim')
        self.mark('chair-'+str(c.ask))
        c.key('E')
        self.wait(lambda a:a['sit'],'sit')
        self.pause(1.18)
        self.seat_pitch=self.c.action("state")["pitch"]
        self.mark('seat' if 'seat' not in self.record else 'reseat-'+str(len(self.record)))
    def tour(self):
        self.face(48,-23,.78);self.pause(.86);self.mark('table')
        self.face(-72,-9,1.49);self.pause(.82);self.mark('galley')
        self.face(-125,-18,.79);self.pause(.72);self.mark("cooktop")
        self.walk(-220,6,-9)
        self.face(-179,-21,.39)
        self.pause(.45);self.mark("inbound-lift")
        self.walk(-411,5,-20)
        self.face(-246,-17,.76)
        self.pause(.48);self.mark('empty-bay')
        self.face(0,-7,.91);self.pause(.4)
        self.mark('empty-hold')
        self.walk(-23,9,-5)
        self.face(49,-14,.81);self.pause(.78);self.mark('meal')
        self.walk(137,3)
        self.pause(.42)
        self.mark('fore')
        self.walk(574,-54)
        self.sit()
    def to_lift(self,block):
        self.press('航行',.44)
        c=self.c;c.key('E')
        self.wait(lambda s:not s['sit'],'stand');self.pause(.2)
        self.walk(-375 if block else -613,32 if block else 15,-6)
    def observe(self,block=False):
        c=self.c;self.to_lift(block)
        if block:
            self.wait(lambda s:s['waiting'],'stop before pedestrian',41)
            self.pause(.65)
            s=self.mark('blocked')
            self.pause(1.14)
            p=self.mark('blocked-again')
            assert p['waiting'] and p['pending']==s['pending'] and s['cart']==p['cart']
            self.walk(-615,17,-14)
            self.wait(lambda s:not s['waiting'],'cleared',9)
        self.face(0,-18,1.12)
        self.pause(.32)
        self.mark('by-the-lift')
        if not block:
            self.wait(lambda s:0<s['pending']<12,'first cradle',24)
            self.pause(.45)
            self.face(-41,-23,.58)
            self.pause(.88)
            self.mark('bay-one')
            self.face(-68,-35,.79);self.pause(.89)
            self.mark('anchor')
            self.face(-143,-9,1.14);self.pause(.87)
            self.mark('aft')
            self.face(164,-9,.73);self.pause(.77)
            self.mark('service')
            self.face(54,-24,1.36);self.pause(1.1)
            self.mark('empty-tray')
            self.face(0,-32,1.01)
            self.pause(.9)
            self.mark('shaft')
            self.face(0,-18,.84)
        self.wait(lambda s:s['pending']==4 and s['cartVisible'] and s['carrying'] if not block else s['pending']<=4,'inboard arrival',42)
        self.mark('load-two')
        self.wait(lambda a:a['pending']==0,'two on board',32)
        self.pause(.38)
        self.face(32,-20,.53)
        s=self.mark('bay-two')
        for i,levels in ((0,2),(1,1)):
            poses={(round(x,2),round(y,2),round(z,2)) for n,u,x,y,z in s['cases'] if n==i and u==1}
            assert len(poses)==4*levels and len({z for x,y,z in poses})==levels,poses
            assert all((-x,-y,z) in poses for x,y,z in poses),poses
        self.pause(.84)
        self.face(0,-13,.45)
        self.mark('through-hold')
        self.walk(-241,30)
        self.walk(575,-52)
        self.sit()
        self.wait(lambda a:not a['busy'],'cradle locked',21)
        self.press('作业')
        s=self.mark("loaded-hold")
        assert s['slot']==self.volume
    def regular(self):
        c=self.c
        self.fresh()
        self.tour()
        self.face(-31,-2,.78)
        self.pause(.65)
        self.mark("window-side")
        self.face(0,self.seat_pitch,.85)
        self.pause(.58)
        self.press("本港委托")
        self.pause(.75)
        a=self.mark("jobs")
        assert a['data']['order_key']=='relief'
        self.pause(4.1)
        self.press("接取委托")
        a=self.mark("accepted")
        assert a['stage']=='loading' and a['data']['order_key']=='relief'
        self.pause(1.55)
        self.press("一键装货")
        s=self.mark('load-start')
        assert s['pending']==12 and s['credits']==0
        self.wait(lambda r:r['carrying'] and abs(r['rackAngle'])>87 and
                  17.4<r['cart'][0]<17.6,'rack forks lift',12)
        self.pause(.27)
        self.mark('rack-collect')
        self.pause(.61)
        self.observe()
        self.pause(1.45)
        self.press('启航')
        self.fly('relay',underway=True)
        self.pause(1.77)
        self.press('交付并卸货')
        self.pause(.4)
        paid=self.mark("paid")
        assert paid['slot']==self.volume and paid['pending']==12
        self.bill(paid)
        if any(w['on'] and w['text']=='预览下一趟' for w in paid['menu']):
            self.pause(1.27)
            self.press('预览下一趟',.36)
            review=self.mark('return-board')
            assert review['busy'] and review['credits']==paid['credits'] and review['data']['serial']==paid['data']['serial']
            assert not any(w['on'] and w['text'].startswith(('接取委托','一键装货','查看新订单','核对委托')) for w in review['menu'])
            self.bill(review)
            self.pause(3.23)
        else:self.pause(2.8)
        self.press('航行')
        self.c.key("V");self.pause(1.36)
        self.mark('outer-return')
        self.wait(lambda s:s['phase']==3 and s['pending']>sum(s['slot']),'first outbound',21)
        self.pause(3.6)
        self.mark('out-truck')
        # Keep the whole side in view until the loaded carrier clears the deck.
        self.wait(lambda s:s['carrying'] and s['cart'][0]>8.2 and s['lift']<-1.56,
                  'wheels off platform',8)
        self.mark('clear-ramp')
        c.key('V')
        self.pause(.82)
        self.press("作业")
        self.wait(lambda r:r['carrying'] and abs(r['rackAngle'])>87 and
                  17.4<r['cart'][0]<17.6,'warehouse forks receive',20)
        self.pause(.26)
        self.mark('rack-receive')
        self.wait(lambda s:s['pending']==4,'first in warehouse',23)
        self.pause(.84)
        if int(c.version.removeprefix('crossing'))>=174:
            received=self.mark('transferring')
            assert received['data']['economy']['dispatch']['ticket']['posted']==0
        else:self.mark('in-warehouse')
        self.pause(1.44)
        self.press('航行')
        c.key('E')
        self.wait(lambda s:not s['sit'],'leave chair')
        self.pause(.4)
        self.walk(-611,23,-6)
        self.face(0,-17,1.29)
        self.mark('outgoing-hold')
        self.wait(lambda s:s['pending']==4 and sum(s['slot'])==0,'last box in transfer',27)
        self.pause(1.34)
        self.mark('empty-return')
        self.walk(-216,20)
        self.walk(572,-54)
        self.sit()
        self.press('作业')
        self.mark('unload-progress')
        self.wait(lambda a:not a['busy'],'empty cart',28)
        self.pause(.8)
        s=self.mark("finished")
        self.bill(s)
        assert s['stock']==self.volume and not sum(s['slot']) and s['credits']==1130
        self.pause(2.5)
        a=self.refresh()
        assert any('接取委托' in w['text'] and w['on'] for w in a['menu'])
        self.pause(3.5)
class FlightJournal(Pilot):
    """Look between the two instruments during cruise only. Keep the entire approach in view."""
    def photo(self,name):
        super().photo(name)
        if not name.startswith('launch'):return
        looks={'launch18':(-32,-18,.90),'launch20':(0,-21,.88),
               'launch24':(28,-17,.88),'launch29':(0,self.seat_pitch,.95)}
        if name in looks:
            assert self.c.latest['qPhase']=='cruise'
            self.face(*looks[name])

if __name__=='__main__':
    v,n=sys.argv[1:3]
    perf='--perf' in sys.argv;live='--live' in sys.argv
    assert not (live and perf)
    c=Cockpit(v,n,n,1080,0 if perf else 48 if live else 5,live=live,perf=perf)
    if live:
        from native_movie import NativeMovie
        c.encoder=NativeMovie(c.target,30)
    with c:FlightJournal(c).regular()
