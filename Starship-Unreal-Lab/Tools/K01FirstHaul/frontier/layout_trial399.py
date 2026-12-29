"""T0004: read the isolated Slate tree and its real back buffer at three sizes, both text settings."""
from pathlib import Path
import sys,time,uuid,sqlite3,re
from contextlib import closing
from watch_trial389 import Roster, Cockpit, SLOT, OUT, enabled, flat, version, load, digest, certified
from bay_trial306 import board

PROOF='0d92a38863a0342b894e1282e862b2260c412072787127ceb9a76a0a04e928ab'
SOURCE='field204-ac66d0/submission.json'
PORT='outer_hub'
REGULAR='关'
LARGE='开'

def live(ticket):
    with closing(sqlite3.connect((OUT.parents[1]/'HarborDesk/desk.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=3)) as db:
        assert db.execute("SELECT 1 FROM dispatch WHERE id=? AND active=1 AND phase='running'",(ticket,)).fetchone()
        assert db.execute("SELECT id FROM tasks WHERE state='W'").fetchall()==[('T0004',)]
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

    def key(self,k):
        self.check()
        self.c.key(k)
        self.pause(.46)

    def hit(self,word,part=False):
        options=[a for a in self.buttons() if (word in simple(a['text']) if part else simple(a['text']).startswith(word))]
        assert len(options)==1,(word,enabled(self.read()))
        self.press(options[0]['text'],.48)

    def snap(self,key,needs=(),actions=(),photo=True):
        self.pause(.32)
        s=self.read()
        frame=dict(words=s['words'],menu=s['menu'],credits=s['credits'],dock=s['dock'],busy=s['busy'],
                   sit=s['sit'],slot=s['slot'],pending=s['pending'],paused=s['paused'])
        self.report['steps'][key]=frame
        if photo:self.photo(key)
        assert self.c.lastFrame[2:4]==(self.c.width,self.c.height),self.c.lastFrame[2:5]
        for b in s['menu']:
            assert 0<=b['x']<self.c.width and 0<=b['y']<self.c.height,b
        text=simple(''.join(s['words']+[b['text'] for b in s['menu']]))
        for value in needs:assert value in text,(key,value,text)
        live_keys=[simple(x) for x in enabled(s)]
        for action in actions:assert any(k.startswith(action)for k in live_keys),(key,action,live_keys)
        print(key,frame['credits'],len(s['menu']),live_keys[-3:],flush=True)
        return s

    def toggle(self,old,next_size):
        self.hit('F1航行')
        self.key('Escape')
        self.wait(lambda s:s['paused'],'pause',4)
        assert self.snap('pause'+next_size,(),('放大靠港文字'+old,'继续游戏'),False)['paused']
        self.hit('放大靠港文字')
        self.snap('switched'+next_size,(),('放大靠港文字'+(LARGE if old==REGULAR else REGULAR),'继续游戏'),self.c.width==1280)
        self.hit('继续游戏')
        self.wait(lambda s:not s['paused'],'resume',4)
        self.hit('F2靠港')

    def four(self,tag):
        self.hit('交易1')
        self.hit('食品')
        seen=self.snap('browse'+tag,['可用货舱','应付','余款'],['买入'])
        assert seen['credits']==575 and seen['sit'] and seen['dock']==PORT
        self.hit('买入')
        quote=self.snap('quote'+tag,['应付','余款','余舱','食品'],['确认买入','取消报价'])
        assert seen['credits']==quote['credits'] and seen['slot']==quote['slot']
        self.hit('取消报价')
        self.hit('委托2')
        self.snap('orders'+tag)
        self.hit('经营')
        self.hit('限价与船员',True)
        self.snap('charter'+tag,['委托船长','首趟所需','每趟预估净利','最低净利'])
        self.hit('科研档案')
        self.hit('计价与回收',True)
        reports=self.snap('research'+tag,['+580','+820','计价与回收'],['交付…'])
        self.hit('交付…')
        self.snap('offer'+tag,['到账+580'],['确认公开','留在船上'],False)
        self.hit('留在船上')
        after=self.read()
        assert reports['credits']==after['credits']==575 and after['data']['economy']['strata']['revision']==6
        assert not any(after['slot']) and not after['pending'] and not after['busy']

    def spend(self,tag):
        self.hit('交付…')
        self.hit('确认公开')
        earned=self.read()
        assert earned['credits']==1155 and earned['data']['economy']['strata']['journal']==2
        self.hit('经营')
        b=self.read()
        if '最低净利' not in flat(b):self.hit('限价与船员',True)
        before=self.snap('ready'+tag,['1,155','每趟预估净利','最低净利'],['委托船长'])
        self.hit('委托船长')
        paid=self.snap('paid'+tag,photo=False)
        assert before['credits']-paid['credits']==900 and paid['dock']==PORT and paid['sit']
        self.report['commission']=[before['credits'],paid['credits']]

    def water(self):
        board(self.c,self)
        self.hit('净水')
        self.hit('最多')
        self.hit('买入')
        self.pause(.83)
        q=self.snap('water',['1,031','3,616','4,647','24U','余舱0U'],['确认买入','取消报价'])
        assert q['credits']==4647 and q['sit'] and q['dock']=='haven' and not any(q['slot'])
        self.hit('确认买入')
        self.pause(.72)
        s=self.snap('working',['3,616'],(),True)
        assert s['busy'] and s['credits']==3616 and sum(s['slot'])+s['pending']==24
        bills=[r for r in s['data']['economy']['ledger'][len(q['data']['economy']['ledger']):]if r['kind']=='buy']
        assert len(bills)==1 and bills[0]['delta']==-1031
        self.report['bill']=bills[0]
        self.report['allControls']=True

    def play(self,first):
        self.wait(lambda s:s['title'] and not s['cover'],'title',40)
        self.pause(.76)
        self.hit('设置')
        mode=LARGE if first=='125' else REGULAR
        self.snap('title'+first,(),['放大靠港文字'+mode,'返回'],False)
        self.hit('返回')
        board(self.c,self)
        second='100' if first=='125' else '125'
        self.four(first)
        self.toggle(mode,second)
        self.four(second)
        self.spend(second)
        self.report['allControls']=True

def run(n,ticket,mode):
    live(ticket)
    v,game=version(n)
    water=mode=='water'
    width=1920 if water else int(mode.split('-')[0])
    height={1280:720,1920:1080,2560:1080}[width]
    tag=f'sheet{n}-{width}-'+uuid.uuid4().hex[:6]
    print(tag,flush=True)
    source=OUT/'tests'/('agency196-a7386f/company_save.json' if water else SOURCE)
    stamp='2297847ac99fbe13bc4b52d2b0a9bb7d6f92a7624a83a5e4c68367468a2702d4' if water else PROOF
    certified(source,stamp)
    c=Cockpit(v,tag,tag,height,4,timeout=216,width=width)
    assert c.user.parent==OUT/'profiles' and not any(c.user.iterdir())
    slot=c.user/SLOT
    assert slot.resolve()==slot
    live(ticket)
    slot.parent.mkdir(parents=True)
    with slot.open('xb') as dest:dest.write(source.read_bytes())
    assert digest(slot)==stamp and slot.stat().st_nlink==1
    first='100'
    if '-' in mode:
        prior=mode.split('-',1)[1]
        assert re.fullmatch('sheet'+n+'-(1280|1920|2560)-[a-f0-9]{6}',prior)
        tree=OUT/'profiles'/prior
        assert tree.resolve()==tree and tree.parent==OUT/'profiles'
        previous=OUT/'tests'/prior
        assert load(previous/'end.json')['exit']==0
        data=load(previous/'layout.json')
        assert data['game']==game and data['allControls']
        ini,=list(tree.rglob('GameUserSettings.ini'))
        assert ini.resolve()==ini and ini.is_relative_to(tree/'Saved/Config')
        record=ini.read_text(encoding='utf-8-sig')
        match=re.search(r'(?im)^LargeText=(true|false)\s*$',record)
        assert match and '[WayfarerInterface]' in record
        first='125' if match[1].lower()=='true' else '100'
        assert first!=data['first']
        # Replay the full settings written by the previous isolated app. UE discards versionless fragments.
        dest=c.user/ini.relative_to(tree)
        assert dest.resolve()==dest
        live(ticket)
        dest.parent.mkdir(parents=True,exist_ok=True)
        assert ini.stat().st_size<16384 and '[/Script/Engine.GameUserSettings]' in record
        assert re.search(r'(?m)^Version=[0-9]+\s*$',record)
        with dest.open('xb') as out:out.write(ini.read_bytes())
        assert digest(ini)==digest(dest) and dest.stat().st_nlink==1
    live(ticket)
    with c:
        t=Screen(c,ticket)
        c.deferred['layout.json']=c.deferred.pop('roster.json')
        t.report.update(size=[width,height],first=first,seed=stamp,script=digest(Path(__file__)))
        if '-' in mode:t.report.update(inherited=prior,ini=digest(ini))
        assert not c.settings['osInput'] and not c.settings['screenCaptured']
        assert c.settings['programme']==game and c.settings['existing']
        try:t.water() if water else t.play(first)
        except Exception:
            live(ticket)
            s=t.read()
            t.report['last']=dict(words=s['words'],menu=s['menu'])
            print('at',enabled(s)[-21:],s['words'][-24:],flush=True)
            if c.lastFrame[1]:t.photo('failure')
            raise
        t.pause(.62)
    live(ticket)
    done=load(c.target/'end.json')
    assert done['exit']==0 and not done['closeTimeout'] and done['ack']==done['requested']>0
    assert done['lastLayout'][:2]==[width,height] and not done['exception']

if __name__=='__main__':
    run(*sys.argv[1:])
