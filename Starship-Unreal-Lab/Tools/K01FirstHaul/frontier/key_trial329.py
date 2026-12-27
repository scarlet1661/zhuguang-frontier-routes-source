"""T0003. Same starting location, ordinary Slate / PlayerController inputs only.
No desktop, input injection into Windows, artificial flight or save assignment.
"""
from look_trial import Test,Cockpit,OUT,digest,load,store
import math,uuid,sys,re,time
from pathlib import Path
defaults='K01-1|E|F|M|J|C|X|V|R|F1|F2|F3|H'
physical='K01-1|G|F|M|J|N|B|V|R|I|K|L|H'
labels=['交互 / 入座','手电','舱内导览','航行日志','启航 / 接管','紧急制动','切换视角','备用启航','航行','靠港','作业','致意 / 回礼']
def readkeys(c):
    paths=list(c.user.rglob('WayfarerBindings.txt'))
    assert len(paths)<=1
    if not paths:return ''
    p=paths[0];assert p==c.user/'Saved'/'WayfarerBindings.txt' and p.resolve()==p and p.is_relative_to(c.user) and p.stat().st_nlink==1
    return p.read_text(encoding='utf-8-sig')
def buttons(s):
    return [r['text'].strip()for r in s['menu']if r['on']]
def flat(s):return ''.join(''.join(buttons(s)).split())
def alltext(s):return ''.join(''.join([r['text']for r in s['menu']]+s['words']).split())
class Pilot329(Test):
    def take(self,label,photo=False):
        self.pause(.14)
        s=self.state()
        snap={k:s[k]for k in ('time','at','aim','sit','stage','dock','move','leg','mode','modeName','nav','speed','paused','credits','slot','message','words','to')}
        snap['buttons']=buttons(s)
        self.record[label]=snap
        self.c.deferred['marks.json']=self.record
        print(label,repr(s['dock']),s['aim'],s['mode'],round(s['speed'],2),flat(s)[:73],flush=True)
        if photo:self.photo(label)
        return s
    def key(self,k,delay=.31):
        self.c.key(k);self.pause(delay);return self.state()
    def test_layout(self,where,layout):
        self.click('按键设置')
        q=self.take(where,True)
        for action,key in zip(labels,layout.split('|')[1:],strict=True):
            assert ''.join((action+key).split()) in flat(q),(action,key,buttons(q))
        assert q['paused']
    def change(self,index,new):
        label=labels[index]
        self.click(label+defaults.split('|')[index+1]);s=self.key(new,.15)
        assert ''.join((label+new).split())in flat(s),(label,new,buttons(s))
    def set_up(self):
        c=self.c;assert not readkeys(c)
        self.click('设置');self.take('settings')
        self.test_layout('original',defaults)
        self.click(labels[0]);s=self.key('X')
        f=self.take('conflict',True)
        assert not readkeys(c) and '紧急制动' in alltext(f) and '已用于'in alltext(f),f['words']
        self.key('W')
        r=self.take('reserved')
        assert not readkeys(c) and '保留'in alltext(r),r['words']
        self.key('Escape')
        assert not readkeys(c)
        for i in (0,5,4,8,9,10):
            self.change(i,physical.split('|')[i+1])
        assert readkeys(c)==physical
        # Collision on a newly assigned key must not alter either binding.
        self.click(labels[5]);self.key('G')
        f=self.take('custom-conflict')
        assert readkeys(c)==physical and '已用于' in alltext(f) and '入座' in alltext(f)
        self.key('Escape')
        self.take('layout',True)
        self.key('Escape')
        assert self.state()['look302']['settings']
        self.key('Escape')
        assert not self.state()['look302']['settings']
    def play(self,custom):
        c=self.c
        if custom:
            assert readkeys(c)==physical
            self.click('设置')
            self.test_layout('reopened',physical)
            self.key('Escape');self.key('Escape')
        else:
            self.click('设置')
            assert not any(x.startswith('按键设置')for x in buttons(self.take('original')))
            self.key('Escape')
        self.fresh()
        self.walk(137,3);self.walk(574,-54)
        s=self.state()
        self.face(math.degrees(math.atan2(-s['at'][1],676-s['at'][0])),-26,.46)
        self.pause(.44)
        self.wait(lambda a:a['aim']=='seat','aim')
        stand=self.take('standing',True)
        assert not stand['sit']
        if custom:
            self.key('E',.6)
            z=self.take('old-interact')
            assert not z['sit'] and z['aim']=='seat'
        self.key('G'if custom else'E',.19)
        self.wait(lambda a:a['sit'],'board')
        self.pause(1.7)
        q=self.take('seated',True)
        assert q['sit'] and q['dock']=='haven'
        base=''.join(('I航行','K靠港','L作业')) if custom else 'F1航行F2靠港F3作业'
        assert base in alltext(q),alltext(q)[:344]
        assert ('G离座' if custom else 'E离座')in flat(q)
        assert ('G入座' if custom else 'E入座')in alltext(stand),stand['words']
        assert ('N'if custom else'C')in ''.join(x for x in buttons(q)if '启航' in x)
        if custom:
            self.key('F2')
            assert flat(self.take('old-page'))==flat(q)
            self.key('K')
        else:self.click('F2靠港')
        page=self.take('port',custom)
        assert '交易1'in flat(page)
        self.key('Escape')
        assert ('G离座'if custom else'E离座')in flat(self.take('back'))
        if custom:
            self.key('L');assert '装卸'in flat(self.take('work'))
            self.key('I')
            self.key('C',.71);old=self.take('old-travel')
            assert not old['move'] and old['dock']=='haven'
        self.key('N' if custom else 'C')
        self.wait(lambda a:a['move']and not a['dock']and a['speed']>5,'outbound',14)
        cruise=self.take('leaving',True)
        assert cruise['move'] and cruise['sit']
        assert ('B' if custom else 'X') in ''.join(x for x in buttons(cruise) if '制动'in x or '手动'in x),buttons(cruise)
        if custom:
            self.key('X',.48)
            old=self.take('old-brake')
            assert old['move'] and old['speed']>=cruise['speed']
        self.key('B' if custom else 'X',.18)
        stop=self.take('brake',True)
        assert not stop['move'] and not stop['dock'] and stop['sit']
        self.wait(lambda a:not a['move']and abs(a['speed'])<.1,'stop',15)
        still=self.take('stopped')
        assert still['credits']==0 and not sum(still['slot'])
        if custom:
            self.key('E',.64);assert self.take('old-leave')['sit']
        self.key('G' if custom else 'E',.65);self.wait(lambda a:not a['sit'],'stand',5)
        self.pause(1.22);assert not self.take('away',custom)['sit']
        if custom:
            self.set_pause(True);self.take('paused')
            self.test_layout('in-session',physical)
            self.click('恢复默认按键')
            after=self.take('reset',True)
            assert readkeys(c)==defaults and '交互/入座E'in flat(after)and '紧急制动X'in flat(after)
            self.key('Escape')
            assert self.state()['paused']
            self.set_pause(False)
            q=self.state()
            self.face(math.degrees(math.atan2(-q['at'][1],676-q['at'][0])),-26,.46)
            self.wait(lambda a:a['aim']=='seat','reset aim')
            self.key('G',.52);assert not self.state()['sit']
            self.key('E',.68);self.wait(lambda a:a['sit'],'reset E')
            self.pause(1.5);y=self.take('restored')
            assert 'E离座' in flat(y) and 'F1航行F2靠港F3作业'in alltext(y)
def launch(n,part='full',profile=None):
    assert __debug__ and re.fullmatch(r'\d{3}',n)
    v='crossing'+n
    t0=load(OUT/(v+'-play/inputs.json'));t1=load(OUT/(v+'-fixture/inputs.json'))
    assert t0['inputs']==t1['playerInputs'] and len(t0['inputs'])==488
    assert t0['gameSourceHash']==t1['gameSourceHash']==load(OUT/'ue59'/(v+'-staged.json'))['source']
    origin=profile or 'binding'+n+'-'+uuid.uuid4().hex[:6]
    if profile:
        assert re.fullmatch('binding'+n+'-[0-9a-f]{6}',profile) and part=='flight'
        assert (OUT/'tests'/profile/'checked.json').is_file()
    else:assert not (OUT/'profiles'/origin).exists()
    print('testing',origin,flush=True)
    def enter(setup):
        tag=origin if setup or n=='325' else origin+'r'
        if (OUT/'tests'/tag).exists():tag+='-'+uuid.uuid4().hex[:5]
        print('tag',tag,flush=True)
        with Cockpit(v,tag,origin,720,6,timeout=165)as c:
            t=Pilot329(c);t.wait(lambda s:s['title']and not s['cover'],'load',60);t.pause(.73)
            assert not c.settings['osInput'] and not c.settings['screenCaptured']
            if setup:t.set_up()
            else:t.play(n!='325')
        end=load(c.target/'end.json')
        assert not end['exception']and end['exit']==0 and end['normalWindowChecks']>0 and end['ack']==end['requested'] and not end['closeTimeout']
        assert all(r.get('op')in ('state','click','key','up','down','look','exit')or 'photo'in r for r in c.timeline)
        store(c.target/'checked.json',dict(build=v,source=t0['gameSourceHash'],name=tag,setup=setup,view=origin,marks=digest(c.target/'marks.json'),events=digest(c.target/'events.json'),config=readkeys(c)))
        print('checked',tag,flush=True)
    if n!='325'and part!='flight':enter(True)
    if part!='setup':enter(False)
if __name__=='__main__':launch(*sys.argv[1:])
