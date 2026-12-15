"""Targeted playable checks for the new public interior.
Inputs are sent to the offscreen fixture's own observer. No control of the
desktop, player profile, player save, game clock, pawn transform or camera.
"""
from pilot import Pilot,Cockpit,open_save
import sys,time,math,json
class Visitor(Pilot):
    def look(self,name,yaw,pitch=-5):
        self.face(yaw,pitch)
        self.pause(.45)
        a=self.mark(name)
        self.status(a,name)
        return a
    def status(self,s,name="at"):
        print(name,*(round(v) for v in s['at']),round(s['yaw']),s.get('aim',''),flush=True)
    def gait(self,x,y,tilt=-4):
        c=self.c
        s=c.action("state")
        assert not s['move'] and not s['sit'] and s['dock']==getattr(self,'port','haven')
        dx=x-s['at'][0];dy=y-s['at'][1]
        remain=math.hypot(dx,dy)
        if remain<18:return True
        self.face(math.degrees(math.atan2(dy,dx)),tilt)
        a,b=dx/remain,dy/remain
        best=remain;when=time.monotonic()
        end=when+3+remain/190.
        c.action("down","W")
        try:
            while time.monotonic()<end:
                u,v,h=c.latest['at']
                gap=(x-u)*a+(y-v)*b
                if gap<45:break
                if gap<best-8:best=gap;when=time.monotonic()
                if time.monotonic()-when>.62 or h< -380:break
                c.check();time.sleep(.012)
        finally:c.action('up','W')
        self.pause(.24)
        s=c.action('state')
        self.status(s)
        return math.hypot(s['at'][0]-x,s['at'][1]-y)<53
    def toward(self,x,y,tilt=-4):
        if self.gait(x,y,tilt):return
        # A missed turn is investigated here, not by starting a new campaign.
        if not self.c.perf:
            self.look('blocked%d'%self.c.ask,self.c.latest['yaw'],-23)
        raise RuntimeError((x,y,self.c.latest['at']))
    def trace(self,seq):
        for row in seq:
            if isinstance(row[0],str):
                if row[0]=='safe':
                    self.c.key('V');self.c.key('C');self.pause(.45)
                    s=self.mark('lockout',False)
                    assert not any(s[k] for k in ('outside','move','sit')) and s['dock']==getattr(self,'port','haven')
                else:self.look(*row)
            else:self.toward(*row)
    def local(self,seq):
        j=0
        while j<len(seq):
            try:self.trace(seq[j:j+1]);j+=1
            except RuntimeError:
                if '--branch' not in sys.argv:raise
                dest=self.c.target/'route.json';last=''
                print('walk held',seq[j],flush=True)
                end=time.monotonic()+65
                while time.monotonic()<end:
                    self.c.check()
                    if dest.is_file():
                        msg=dest.read_text('utf-8-sig')
                        if msg and msg!=getattr(self,'lastbranch',''):
                            data=json.loads(msg);self.lastbranch=msg
                            assert isinstance(data['path'],list)
                            seq=data['path']+seq[j+data['skip']:]
                            j=0
                            break
                    time.sleep(.18)
                else:raise
APRON=[[3,435,-32],[530,430,-32],[546,890,-9],['ship',-134,4],[-1890,882],[-2170,-1140],['gangway',180,3],[-4450,-1140],['threshold',180,1],[-5220,-1140],['open',180,-3],[-6130,-1140],['stairs',180,17]]
CHANGE=[[-9130,-1140,15],['hall',180,0],[-11960,-1140],['watch',180,4],['safe'],[-12540,-20],['store',166,-6],[-12093,1100],['link',90,-1],[-12093,5480,7],['landing',90,5],[-12093,11690,8],['turn',45,1],[-9235,14604],['lounge',45,-6],[-8170,16188],['glass',45,0],['behind',-136,-5]]
RETURN=[[-9260,14540],[-12093,11706],[-12093,741],['wayhome',-88,-7],[-12093,-1140],['ramp',0,-4],[-9050,-1140],['below',0,-18],[-6010,-1140,-18],[-4510,-1140],[-2170,-1140],[-1900,885],[550,880],[531,430],[4,431,21],[3,120],['home',0,-5]]
if __name__=="__main__":
    version,name,profile,what=sys.argv[1:5]
    with Cockpit(version,name,profile,1080,6,timeout=340) as c:
        t=Visitor(c)
        if what=='out':
            t.fresh()
            t.walk(3,178);t.face(90,-17);t.pause(.4);t.mark('door')
            t.local(APRON+CHANGE)
            t.pause(2.5);t.mark('stay',False)
        elif what=='back':
            s=open_save(t)
            assert s['dock']==getattr(self,'port','haven') and not s['sit'] and s['at'][2]>2300
            t.local(RETURN)
        elif what=='ground':
            s=open_save(t)
            assert s['dock']==getattr(self,'port','haven') and not s['sit'] and math.dist(s['at'],[-12093.,749.,931.])<18
            t.local(RETURN[3:])
        else:raise ValueError(what)
