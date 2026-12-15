"""A full fresh route with inputs to active Slate buttons and the real movement controller only."""
from rig import *
import argparse
class Trip:
    def __init__(self,c,route='relief',short=False):
        self.c=c
        self.wheat=route=='greenhouse'
        self.route=route
        self.short=short
        self.fee=1030 if self.wheat else 1130
        self.opening=0
        self.port='meadow' if self.wheat else 'relay'
        self.volume=[8,0,0,0,0] if self.wheat else [8,4,0,0,0]
        self.record={}
    def pause(self,n):time.sleep(n)
    def buttons(self):
        a=self.c.action('state')
        return [b for b in a['menu'] if b['on']]
    def press(self,prefix,delay=.38):
        v=self.c.version.removeprefix("crossing")
        if v.isdecimal() and int(v)>=134:
            # The keycap is now a separate Slate child. Resolve by the
            # literal label scan, preserving ambiguous/missing button failures.
            prefix={"航行":"F1航行","靠港":"F2靠港","作业":"F3作业","委托    2":"委托2"}.get(prefix,prefix)
        til=now()+6
        while True:
            buttons=self.buttons()
            v=[b for b in buttons if b['text'].startswith(prefix)]
            if len(v)==1:break
            if now()>til:raise RuntimeError((prefix,[b['text'] for b in buttons],self.c.latest['message']))
            time.sleep(.15)
        b=v[0];s=self.c.action('click',b['text'],index=b['i'])
        self.pause(delay)
        return s
    def photo(self,name):
        if self.c.fps:self.c.image(name,self.c.latest['time']+.02)
    def mark(self,name,photo=True):
        s=self.c.action('state','hangar' if name in ('seat','aligned') and not self.c.perf else '')
        e=s['data']['economy']
        facts={k:s[k] for k in ('id','time','frame','at','yaw','pitch','dock','job','stage','slot','pending','credits','busy','returning','stock','message')}
        facts.update({k:e.get(k) for k in ('market','frontier')},meadow=e.get('stocks',{}).get('meadow'))
        self.record[name]=facts
        self.c.deferred['order.json']=self.record
        print(name,round(s['time'],2),s['dock'],s['stage'],s['credits'],s['slot'],s['message'][:47],flush=True)
        if photo:
            # Keep both invoices, both sets of cargo and the two contexts.
            image_key='crop-'+name if self.route=='meadow_return' and ('first-'+name) in self.record else name
            self.photo(image_key)
        return s
    def wait(self,test,reason,seconds=8):return self.c.wait(test,seconds,reason)
    def fresh(self,entry='开始游戏'):
        c=self.c
        assert not c.settings['existing']
        self.wait(lambda a:not a['cover'] and a['title'],'entry',70)
        self.pause(1.35)
        self.mark('title')
        self.press(entry)
        self.wait(lambda a:a['started'] and not a['cover'] and not a['title'],'take over',35)
        self.pause(1.48)
        s=self.mark('start')
        assert s['stage']=='available' and s['dock']=='haven' and not s['sit'] and not sum(s['slot']) and s['credits']==0
        assert s['data']['order_key']=='relief'
    def turn(self,x,y=0,duration=.36):
        c=self.c; t0=now();frac=0
        while frac<1:
            new=min(1.,(now()-t0+.012)/duration)
            weight=new*new*(3-2*new)
            inc=weight-frac
            if inc>0:
                c.action('look',x=x*inc,y=y*inc);frac=weight
            time.sleep(.007)
    def go(self,key,duration):
        c=self.c
        c.action('down',key)
        try:self.pause(duration)
        finally:c.action('up',key)
    def seat(self):
        c=self.c
        self.turn(-7.9)
        self.go('W',1.24)
        self.pause(.18)
        a=c.latest;dx=676-a['at'][0];dy=-a['at'][1]
        import math
        self.turn((math.degrees(math.atan2(dy,dx))-a['yaw'])/2.2,-11.6,.45)
        self.pause(.35)
        if c.latest['aim']!='seat':
            self.turn((24-c.latest['yaw'])/2.2,-2.3,.27)
        self.mark('chair')
        self.wait(lambda a:a['aim']=='seat','target the chair')
        c.key('E')
        self.wait(lambda a:a['sit'],'be seated')
        self.pause(1.25)
        self.mark('seat')
    def orders(self,direct=False):
        if direct:self.press('本港委托')
        else:
            self.press('靠港')
            self.photo('station')
            self.press('委托    2')
        s=self.mark('jobs')
        assert any('边境补给' in e['text'] for e in s['menu'])
        if self.wheat:self.press('温室循环泵补给')
        elif self.c.version=='original':self.press('边境补给')
        self.pause(1.3)
        self.mark('first-job')
        self.press('接取委托')
        a=self.mark('accepted')
        assert a['stage']=='loading' and a['data']['order_key']==self.route and a['dock']=='haven'
    def transfer(self,out,exit_chair=False):
        c=self.c;name='out' if out else 'in'
        self.press('交付并卸货' if out else '一键装货')
        self.wait(lambda a:a['busy'] and a['sending']==out,'machine moving')
        self.pause(.38)
        s=self.mark('paid' if out else 'start-load')
        if out:
            assert s['stage']=='settled' and s['credits']==self.opening+self.fee and s['slot']==self.volume
            self.bill(s)
        else:
            assert s['stage']=='rendezvous' and s['pending']==sum(self.volume) and sum(s['slot'])==0
        c.key('C');self.pause(.33)
        self.mark('paid-c' if out else 'try-c-load')
        if exit_chair:
            self.press('航行')
            c.key('E');self.pause(.75)
            assert not c.latest['sit']
            self.mark('step-out')
            self.pause(.8)
            c.key('E')
            self.wait(lambda a:a['sit'],'be reseated')
            self.pause(.48)
            self.press('作业')
        if out:
            self.wait(lambda a:a['phase']==3 and sum(a['slot'])<a['pending'],'cart loaded',32)
            self.pause(1.3)
            c.key('C');self.pause(.3)
            self.mark('reject1')
        if self.wheat and c.fps and not c.live and not c.perf and self.route=='greenhouse':
            if out:
                from crossing import iteration
                if iteration(c.version)>=153:
                    # The shared scale is at 17.50 m now. The belt, not the
                    # truck, carries an unloaded case to the back rows.
                    self.wait(lambda a:a['phase']==3 and a['sending'] and
                              a['pending']==sum(self.volume) and not sum(a['slot'])
                              and abs(a['cart'][0]-17.50)<.002 and abs(a['rackAngle'])>87,
                              'scale handoff',28)
                else:
                    self.wait(lambda a:a['cart'][0]>25 and abs(a['rackAngle'])>87,'to storage',28)
                self.mark('placing')
            else:
                for spot,m in [('pickup',28),('aisle',17),('lift',6.53),('berth',1.14)]:
                    self.wait(lambda a:a['carrying'] and a['cart'][0]<=m,spot,15)
                    self.mark('rover-'+spot)
        self.wait(lambda a:a['pending']<sum(self.volume),'first consignment complete',60)
        if not self.wheat:
            self.pause(1.)
            self.mark('inbound' if out else 'mid-load')
        self.wait(lambda a:a['returning'] and a['pending']==0,'final return',80)
        c.key('C');self.pause(.34)
        a=self.mark('returning' if out else 'zero-c')
        assert a['busy'] and a['dock'] and not a['move']
        self.wait(lambda a:not a['busy'],'cart at home',30)
        self.pause(.54)
        a=self.mark('finished' if out else 'ready')
        if out:
            assert not sum(a['slot']) and a['stock']==self.volume and a['credits']==self.opening+self.fee
            self.bill(a)
        else:assert a['slot']==self.volume and a['pending']==0
    def bill(self,s):
        d=s['data'];bill=d['receipt']
        rows=[e for e in d['economy']['ledger'] if e['kind']=='contract' and e['id']==s['job']]
        assert len(rows)==1 and rows[0]['order']==self.route and rows[0]['delta']==bill['net']==self.fee and bill['gross']-bill['service']==self.fee and bill['quality']==100
        return bill
    def station_match(self,label):
        # Both passes approach on the same controller and camera. Increase only
        # the recorder sampling rate around this sightline. Never stop the ship.
        c=self.c
        if not c.fps or c.live or c.perf:return
        put(c.vm,36,50)
        try:
            self.wait(lambda s:0<s.get('scene',{}).get('inBay',[1.e8])[0]<=26600,'upper houses',5)
            limit=now()+2.
            while True:
                s=c.action('state')
                if s['scene']['inBay'][0]<=25500:break
                if now()>limit:raise TimeoutError('inbound at 255 metres')
                time.sleep(.006)
            assert s['scene']['local']=='meadow' and s['stage'] in ('rendezvous','available','loading','settled')
            c.image(label+'-near',s['time'])
        finally:
            put(c.vm,36,c.fps)
    def terminal_view(self,label):
        q=self.wait(lambda a:0<a.get("scene",{}).get("inBay",[1.e9])[0]<=29700,'terminal datum',6)
        assert q['scene']['local']=='meadow' and 29400<q['scene']['inBay'][0]
        self.mark(label)
    def fly(self,dest,prefix='',outside=False,*,underway=False):
        c=self.c
        if not underway:c.key('C')
        self.wait(lambda a:not a['dock'] and a['move'],'depart',14)
        start=c.latest['time']
        for t in (.12,.51,.93,1.2,1.5,1.83,2,3,3.5,4,4.5,5,6,7,8,9,10,11,12,13,14,15,16,18,20,24,29,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,56,58,61,63,65,68):
            s=self.wait(lambda a:a['time']-start>=t or a['docking'] or a['dock']==dest,'track outbound',20)
            if s['docking'] or s['dock']==dest:break
            self.photo(prefix+('launch' if t<.18 else 'launch'+str(t).replace('.','-')))
            if dest=='meadow' and t==50 and not c.perf:
                self.terminal_view(prefix+'before-works')
            if dest=='meadow' and t==51 and not c.perf:
                self.station_match(prefix+'before-works')
            if outside and t in (2,15,32,43,48):c.key('V')
        self.wait(lambda a:a['docking'] or a['dock']==dest,'approach',200)
        self.photo(prefix+'entry')
        dock0=c.latest['time']
        if self.c.fps:
            for t in (1.35,2.,3.,4.,5.,7.,9.,11.,12.,13.,14.,15.,16.,17.):
                if self.wait(lambda a:a['time']-dock0>=t or a['dock']==dest,'capture',26)['dock']==dest:break
                self.photo(prefix+'berth'+str(int(t)))
        self.wait(lambda a:a['dock']==dest and a['flightPort']==dest and not a['docking'] and not a['move'],'berth',55)
        self.pause(1.22)
        if outside and c.latest['outside']:
            self.photo(prefix+'outside-berth');c.key('V');self.pause(.32)
        return self.mark(prefix+'aligned')
    def refresh(self,prefix=''):
        # Returning from a receiver preview keeps the selected contract.
        # The same real click is labelled differently from a fresh list.
        names={'核对委托','查看新订单'}
        til=now()+8
        while True:
            valid=[b['text'] for b in self.buttons() if b['text'] in names]
            if valid: break
            if now()>til:raise RuntimeError('no next order button after truck parked')
            self.pause(.13)
        chosen,=valid
        self.press(chosen)
        a=self.mark(prefix+'next')
        assert a['stage']=='available' and a['credits']==self.opening+self.fee
        return a
    def first(self,direct=False,outside=False):
        self.fresh(); self.seat();self.orders(direct)
        self.pause(1.)
        self.transfer(False,not self.wheat)
        self.pause(1.)
        self.fly(self.port,outside=outside)
        self.pause(1.)
        if self.wheat:self.mark("waiting-glass")
        self.transfer(True)
        self.pause(1.4)
        self.refresh()
        self.pause(2.6)
def main():
    a=argparse.ArgumentParser()
    a.add_argument('version');a.add_argument('run');a.add_argument('profile')
    a.add_argument('--route',choices=['relief','greenhouse'],default='relief')
    a.add_argument('--perf',action='store_true')
    a.add_argument('--direct',action='store_true')
    a.add_argument('--outside',action='store_true')
    a.add_argument('--live',action='store_true')
    a.add_argument('--height',type=int,default=1080)
    a.add_argument('--hz',type=int,default=5)
    args=a.parse_args()
    assert not (args.perf and args.live)
    c=Cockpit(args.version,args.run,args.profile,args.height,0 if args.perf else args.hz,live=args.live,perf=args.perf)
    assert not any(c.user.iterdir()),'requires fresh profile'
    if args.live:
        from native_movie import NativeMovie
        c.encoder=NativeMovie(c.target,args.hz)
    with c:Trip(c,args.route).first(args.direct,args.outside)
if __name__=='__main__':main()
