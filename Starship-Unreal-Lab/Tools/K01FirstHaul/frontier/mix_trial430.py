"""T0027 • Match stereo UE master buffers to game time and actual Slate actions on a private synthetic save."""
import sys,sqlite3,uuid
from pathlib import Path
from contextlib import closing
from watch_trial389 import version,enabled,flat,digest,Cockpit,OUT,SLOT
from bay_trial306 import board,Dealer,attach,ledger
from origin_play350 import checkend
from rig import now

def authorized(ticket):
    if not __debug__:raise RuntimeError('Verification requires assertions')
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=2)) as db:
        assert db.execute("select 1 from dispatch where id=? and active=1 and phase='running'",(ticket,)).fetchone()
        assert db.execute("select id from tasks where state='W'").fetchall()==[('T0027',)]
    assert not (OUT.parents[1]/'stop-shipping-acceptance').exists()

class Run(Cockpit):
    def check(self):
        if now()>=getattr(self,'gate_at',0):
            try:authorized(self.ticket)
            except BaseException:
                if self.p is not None and self.p.poll() is None:self.owned.stop()
                raise
            self.gate_at=now()+.6
        super().check()



import time, re, configparser
import numpy as np

class Listen(Run):
    gather=False
    def on_pcm(self,data,channels,rate,stamp):
        super().on_pcm(data,channels,rate,stamp)
        if self.gather:self.blocks.append((stamp,data))
    def save_pcm(self):
        authorized(self.ticket)
        assert self.channels==2 and self.rate==48000 and self.blocks and self.audioPeak<1
        with (self.target/'master.npz').open('xb') as out:
            np.savez(out,time=[b[0] for b in self.blocks],
                     count=[len(b[1])//8 for b in self.blocks],
                     pcm=np.frombuffer(b''.join(b[1]for b in self.blocks),'<f4').reshape(-1,2))

names=('Main','Air','Drive','Hand')
def prefs(c):
    cfg,=c.user.rglob('GameUserSettings.ini')
    assert cfg.resolve()==cfg and cfg.is_relative_to(c.user/'Saved/Config') and cfg.stat().st_nlink==1
    config=configparser.RawConfigParser(strict=False,allow_no_value=True)
    raw=cfg.read_bytes()
    config.read_string(raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8-sig'))
    group=config['WayfarerSound']
    return [group.getint(n) for n in names],[i for i,n in enumerate(names) if group.getboolean(n+'Off')]

class Test:
    def __init__(self,c):
        self.c=c
        self.t=Dealer(c)
        self.steps={}
        c.deferred['mix.json']=dict(tag=c.target.name,profile=c.user.name,version=c.version,steps=self.steps)
    def wait(self,x):
        end=now()+x
        while now()<end:
            self.c.check()
            time.sleep(max(0,min(.075,end-now())))
    def read(self):
        s=self.c.action('state')
        self.c.deferred.pop('state-%03d.json'%self.c.ask,None)
        return s
    def mark(self,tag,photo=False):
        s=self.read()
        assert tag not in self.steps
        row={k:s.get(k) for k in ('time','sit','outside','started','paused','dock','slot','stage','mode','busy','carrying','clamped','phase','credits','message')}
        row['labels']=enabled(s)
        row['words']=s['words'][:36]
        self.steps[tag]=row
        if photo:self.t.photo(tag)
        return s
    def button(self,row,sign='mute'):
        items=[b for b in self.read()['menu'] if b['on'] and (b['text'] in ('静音','取消静音')if sign=='mute' else b['text']==sign)]
        assert len(items)==4,(sign,enabled(self.read()))
        b=sorted(items,key=lambda v:v['y'])[row]
        r=self.c.action('click',b['text'],index=b['i'])
        self.wait(.10)
        return r
    def key(self,k,delay=.16):
        a=self.c.key(k)
        self.wait(delay)
        return a
    def confirm(self,tag,levels,mutes,photo=False,config=True):
        s=self.mark(tag,photo)
        if config:
            p=prefs(self.c)
            self.steps[tag]['ini']=p
            assert p==(levels,mutes),(tag,p,levels,mutes)
        ui=[int(x)for x in re.findall(r'(\d+)%',' '.join(s['words']))]
        assert ui==levels,(tag,s['words'])
        buttons=[b for b in s['menu'] if b['on'] and b['text'] in ('静音','取消静音')]
        assert len(buttons)==4 and [i for i,b in enumerate(sorted(buttons,key=lambda b:b['y'])) if b['text']=='取消静音']==mutes,(tag,enabled(s))
        print(tag,levels,mutes,flush=True)
    def title(self):
        self.t.wait(lambda s:s['title'] and not s['cover'],'title',50)
        self.wait(.85)
        self.t.press('设置')
        self.t.press('声音')
    def leave(self):
        self.key('Escape',.34)
        self.key('Escape',.42)
    def enter(self):
        self.key('Escape',.35)
        s=self.read()
        assert s['paused'] and '声音' in enabled(s),enabled(s)
        self.t.press('声音')
    def setup(self):
        self.title()
        self.confirm('new',[100]*4,[],True,False)
        self.key('Left')
        self.key('Down')
        self.key('Left')
        self.key('Left')
        self.button(2,'-')
        self.button(3)
        self.confirm('toggled',[95,90,95,100],[3],True)
        self.t.press('恢复默认')
        self.confirm('reset',[100]*4,[])
        self.leave()
    def seating(self):
        board(self.c,self.t)
        self.key('Escape',.75)
        s=self.read()
        assert s['sit'] and not s['paused'] and s['dock']=='haven',enabled(s)
        self.c.gather=True
        self.wait(.5)
        self.mark('seat')
        self.wait(2)
    def isolate(self):
        self.enter()
        self.wait(.9)
        self.mark('pause')
        self.wait(.75)
        self.button(0)
        self.confirm('main-off',[100]*4,[0])
        for i in (1,2,3):
            self.button(i,'-')
            self.mark('blocked'+str(i))
            self.wait(1.5)
        self.button(0)
        self.confirm('main-on',[100,95,95,95],[])
        self.wait(1.7)
        self.t.press('恢复默认')
        self.wait(1.5)
        for i in (1,2,3):self.button(i)
        self.confirm('all-off',[100]*4,[1,2,3],True)
        self.button(0,'-')
        self.mark('isolated')
        self.wait(1.6)
        self.button(0,'+')
        self.wait(1.6)
        for i in (1,2,3):
            other=[j for j in (1,2,3) if i!=j]
            self.button(i)
            self.confirm(names[i]+'-on',[100]*4,other)
            self.wait(1.7)
            self.button(i)
            self.confirm(names[i]+'-off',[100]*4,[1,2,3])
            self.button(0,'-')
            self.mark('silent'+str(i))
            self.wait(1.6)
            self.button(0,'+')
            self.wait(.14)
        self.leave()
        self.mark('silent-seat')
        self.wait(1.85)
        self.enter()
        self.t.press('恢复默认')
        self.button(2)
        self.confirm('views',[100]*4,[2])
        self.leave()
        self.wait(1.2)
        for tag,key,field,value in [('external','V','outside',True),('cabin','V','outside',False),('stood','E','sit',False)]:
            self.key(key,.6)
            self.t.wait(lambda s:s[field]==value,tag,6)
            s=self.mark(tag)
            assert s[field]==value
            self.wait(1.7)
        self.t.sit()
        self.wait(.8)
        self.mark('seated-again')
        self.enter()
        self.confirm('retained',[100]*4,[2])
        for i in range(16):self.button(0,'-')
        self.button(1,'-')
        self.button(3,'-')
        self.button(3,'-')
        self.confirm('saved',[20,95,100,90],[2],True)
        self.wait(1.6)
        self.c.gather=False
    def transfer(self):
        self.title()
        self.confirm('readback',[20,95,100,90],[2],True)
        self.button(2)
        self.button(3,'+')
        self.button(3,'+')
        self.button(1,'+')
        self.confirm('low',[20,100,100,100],[])
        self.leave()
        self.seating()
        self.t.press('靠港')
        self.t.press('委托    2')
        self.t.press('接取委托')
        self.t.press('一键装货')
        self.mark('requested')
        self.t.wait(lambda s:s['carrying'],'carriage',34)
        self.mark('carried')
        self.t.wait(lambda s:sum(s['slot'])>0,'handover',42)
        s=self.mark('handover',True)
        assert sum(s['slot'])==8 and s['dock']=='haven'
        self.wait(2.55)
        self.mark('settled')
        self.c.gather=False

def trial(n,ticket,mode):
    authorized(ticket)
    v,h=version(n)
    assert mode=='measure' or re.fullmatch('reopen-voices'+n+'-[0-9a-f]{6}',mode)
    name='voices'+n+'-'+uuid.uuid4().hex[:6] if mode=='measure' else mode[7:]
    Run.ticket=ticket
    for i in range(int(mode!='measure'),2):
        authorized(ticket)
        tag=name+'r'*i
        print(tag,h,flush=True)
        c=Listen(v,tag,name,720 if not i else 1080,5,timeout=190)
        c.blocks=[]
        assert c.user.parent==OUT/'profiles'
        if not i:attach(c)
        else:assert prefs(c)==([20,95,100,90],[2])
        with c:
            assert c.settings['existing'] and not c.settings['osInput'] and not c.settings['screenCaptured']
            s=Test(c)
            try:
                if not i:
                    s.setup()
                    s.seating()
                    s.isolate()
                else:s.transfer()
            except Exception:
                authorized(ticket)
                s.t.photo('failure')
                raise
        checkend(c)
        c.save_pcm()
        authorized(ticket)

if __name__=='__main__':trial(*sys.argv[1:])
