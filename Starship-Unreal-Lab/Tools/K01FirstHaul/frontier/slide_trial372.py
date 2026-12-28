"""T0065. Ordinary UI only. Walk from the seat, keep the exact disk snapshots.
The client alone writes the campaign, including every restore point.
"""
from onramp_trial346 import economy,active
from bay_trial306 import board,Dealer,Cockpit,OUT,SLOT,load
import uuid,hashlib,sys,re,shutil,json,time,math
PAIRS={
    'scope':('tests/field225-80556e/ready.json','5c0dc4b924ec41edb80a10c34afbfedac1ce08dcb15cb125617a2df74c2a9865'),
    'missing':('tests/slides372-t0065/bare.json','f5ab19815bdfafa721deb3b377754a45fd61a65c8fd855620e41fca41323c312'),
    'old':('tests/field204-ac66d0/midlab.json','2f7d11fb4fecf5be488052f05c1805e2a30a8b90708d97e1c189692cbac4caf4'),
    'pay':('tests/field204-ac66d0/submission.json','0d92a38863a0342b894e1282e862b2260c412072787127ceb9a76a0a04e928ab')
}
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def disk(p):return json.loads(load(p)['payload'])
def at(d):return d['economy']['district']['shift']*120+d['district_elapsed']
def ref(d):return d['economy']['strata']
def rows(d):return [i for i in d['economy']['ledger']if i['kind']=='field_action']
def trial(tag,mode,link=''):
    assert __debug__ and tag=='crossing372'
    if mode in ('zero','eight','reported','handed'):
        assert re.fullmatch('slides372-[0-9a-f]{6}',link)
        old=OUT/'tests'/link
        path=old/(mode+'.json')
        expected=load(old/'slides.json')['snapshots'][mode]
        assert not load(old/'end.json')['exception']
    else:
        name,expected=PAIRS[mode]
        path=OUT/name
    assert path.resolve()==path and digest(path)==expected
    begin=disk(path);seed=ref(begin)
    key='slides372-'+uuid.uuid4().hex[:6]
    print(key,mode,flush=True)
    run=Cockpit(tag,key,key,720,3,timeout=192)
    save=run.user/SLOT
    assert not any(run.user.iterdir()) and save.resolve()==save and save.is_relative_to(run.user)
    save.parent.mkdir(parents=True)
    shutil.copyfile(path,save)
    with run as c:
        t=Dealer(c)
        evidence=dict(mode=mode,source=expected,link=link,rows=[],snapshots={})
        def publish():
            (c.target/'slides.json').write_text(json.dumps(evidence,ensure_ascii=False),encoding='utf8')
        def state():return c.action('state')
        def record(label,pic=False):
            s=state();d=s['data']
            b=ref(d)
            r=dict(label=label,game=at(d),dock=s['dock'],credits=s['credits'],position=s['at'],aim=s['aim'],
                sit=s['sit'],words=s['words'],menu=active(s),box=b,status=s['save'],ledger=rows(d),tray=economy(s).get('survey_tray'))
            evidence['rows'].append(r);publish()
            print(label,round(at(d),3),s['aim'],b['revision'],[x for x in s['words']if any(y in x for y in ('批次','读片','样品','报告','分析仪'))][:5],flush=True)
            if pic:t.photo(label)
            assert s['dock']==begin['flight']['dock'] and s['stage']=='available'
            if label!='failure':assert s['save']==('failed' if label=='blocked' else ''),(label,s['save'])
            return r
        def keep(label,expect):
            end=time.monotonic()+3
            while ref(disk(save))!=expect and time.monotonic()<end:t.pause(.06)
            dest=c.target/(label+'.json')
            assert not dest.exists() and ref(disk(save))==expect
            shutil.copyfile(save,dest)
            evidence['snapshots'][label]=digest(dest)
            publish()
            return disk(dest)
        def aim(tag,xx,yy,zz):
            x,y,z=state()['at']
            a=math.degrees(math.atan2(yy-y,xx-x))
            b=math.degrees(math.atan2(zz-z-76,math.hypot(xx-x,yy-y)))
            for adj in (0.,2.5,-2.5):
                t.face(a,b+adj,.33);t.pause(.21)
                if state()['aim']==tag:return
            s=state();raise AssertionError([tag,s['at'],s['aim'],s['yaw'],s['pitch']])
        def look():aim('assay_scope',-936,-19,109.5)
        def keypress(k,delay=.26):
            c.key(k);t.pause(delay)
        def both(r):
            assert '批次  002 / 003' in ' '.join(r['words']),r['words']
            assert r['box']['first_core']==seed['first_core'] and r['box']['control']==seed['control']
            assert r['credits']==begin['credits']
        def ready(d):
            b=ref(d)
            return b['ready']+b.get('slide_us',0)/1e6
        def wait_to(due,offset):
            stop=time.monotonic()+24
            while time.monotonic()<stop:
                left=due+offset-at(state()['data'])
                if left<=0:return
                t.pause(min(.32,max(.024,left*.72)))
            raise TimeoutError('reader clock')
        def reported(r):
            both(r)
            assert '差异显著' in r['words'] and r['box']['result']==2 and not r['box']['ready'] and 'slide_us'not in r['box']
            assert not any(w.startswith('取报告') or w.startswith('读片') for w in r['menu'])
        def to_lab():
            t.press('航行');keypress('E')
            t.wait(lambda a:not a['sit'],'stand');t.pause(.58)
            for x,y,limit in ((-220,6,-180),(-220,6,-180),(-611,14,-510),(-772,1,-741),(-853,0,-820)):
                if state()['at'][0]>limit:t.walk(x,y,-9)
            look()
        def to_scope():
            t.wait(lambda s:s['title'] and not s['cover'],'start',40)
            t.pause(.65);t.press('继续游戏')
            t.wait(lambda s:s['started'] and not s['cover'],'resume',30)
            t.pause(.64)
            if state()['sit']:to_lab()
            else:look()
        try:
            t.wait(lambda s:s['title'] and not s['cover'],'loaded',40)
            resume=state();data0=resume['data']
            assert not resume['started'] and ref(data0)==seed and rows(data0)==rows(begin)
            assert abs(at(data0)-at(begin))<.00001,(at(data0),at(begin))
            evidence['restored']=dict(at=at(data0),book=ref(data0),ledger=rows(data0),credits=resume['credits'])
            publish()
            if mode=='scope':
                board(c,t);to_lab()
                keypress('E');r=record('warning',True);both(r)
                assert '制片后两份样品均不可捐出' in r['words'] and r['box']==seed
                keypress('One',.11)
                start=record('cut')
                keypress('E',.14)
                zero=keep('zero',start['box']);due=ready(zero)
                assert 0<=at(zero)-(due-9)<1 and start['box']['revision']==seed['revision']+1
                assert start['box']['result']==0 and rows(zero)[-1]['op']==2
                aim('assay_box',-936,0,104);keypress('E')
                shelf=record('drawer',True);both(shelf)
                assert '样品匣' in shelf['words'] and shelf['box']==start['box']
                keypress('E');look();keypress('E')
                gate=save.with_name(save.name+'.lock')
                assert gate.resolve()==gate and gate.is_file() and gate.is_relative_to(run.user)
                original=digest(save)
                # Production uses exclusive sharing on this private save gate.
                # A second open denies only this attempt. No bytes are written by the harness.
                with gate.open('rb') as lock:
                    keypress('E',.18);failed=record('blocked')
                    assert failed['box']==start['box'] and any('保存失败' in w for w in failed['words'])
                    assert digest(save)==original
                keypress('E');keypress('E')
                assert record('retry')['box']==start['box']
                wait_to(due,-.96);keypress('One',.07)
                pre=record('early')
                assert due-1<=pre['game']<due and pre['box']==start['box'] and not any('取报告' in w for w in pre['words'])
                keypress('E',.13);eight=keep('eight',start['box'])
                assert due-1<=at(eight)<due,(due,at(eight))
                keypress('E',.19);wait_to(due,.01)
                done=record('ready',True);both(done)
                assert done['box']==pre['box'] and any('取报告'in w for w in done['words'])
                keypress('One');keypress('One');end=record('report',True);reported(end)
                assert end['box']['revision']==seed['revision']+2
                keypress('E');keypress('E')
                again=record('reopen');reported(again)
                assert again['ledger']==end['ledger']
                keep('reported',end['box'])
            elif mode in ('zero','missing','pay','handed'):
                board(c,t)
                t.press('科研档案')
                lead=record('geology')
                assert lead['box']==seed and lead['ledger']==rows(begin)
                if mode=='pay':
                    t.press('交付…');record('consent')
                    t.press('确认公开')
                    paid=record('paid',True)
                    assert paid['credits']==1155 and paid['box']['journal']==2
                    t.press('地质组');closed=record('closed')
                    assert closed['ledger']==paid['ledger'] and not any(w.startswith('交付…')for w in closed['menu'])
                    keep('handed',paid['box'])
                elif mode=='handed':
                    assert lead['credits']==1155 and seed['journal']==2 and '交付…' not in lead['menu']
                else:
                    t.press('样品')
                    screen=record('equipment' if mode=='missing'else 'deck',True)
                    if mode=='missing':
                        raw=state()
                        assert '缺分析仪' in screen['words'] and raw['to']=='haven'
                        assert any(not x['on'] and x['text']=='启明港  ·  已设航'for x in raw['menu'])
                        assert not any(w.startswith(('取报告','读片'))for w in screen['menu'])
                    else:
                        both(screen);due=ready(begin)
                        assert 8<due-at(data0)<=9
                        assert (screen['game']>=due)==('取报告' in screen['menu'])
                        assert any('查看薄片' in w for w in lead['menu'])
                        t.press('船装');t.pause(.31);t.press('科研档案')
                        if '批次  002 / 003' not in ' '.join(state()['words']) or any('查看薄片' in w for w in active(state())):t.press('样品')
                        wait_to(due,.02);ok=record('available');both(ok)
                        assert '取报告' in ok['menu']
                        t.press('取报告')
                        res=record('result',True);reported(res)
                        t.press('地质组')
                        assert record('posted')['ledger']==res['ledger']
            else:
                to_scope();keypress('E')
                entry=record('resume',mode=='old');both(entry)
                assert entry['box']==seed
                if mode in ('eight','old'):
                    wait_to(ready(begin),.03);keypress('One');keypress('One')
                done=record('after',mode=='eight');reported(done)
                assert done['ledger'][:len(rows(begin))]==rows(begin)
                assert done['box']['revision']==6
                if mode=='reported':assert done['box']==seed and done['ledger']==rows(begin)
        except BaseException:
            if c.p.poll() is None:
                r=record('failure',True);print(r['menu'][-18:],r['words'][-13:])
            raise
    end=load(run.target/'end.json')
    assert not end['exception'] and not end['exit'] and end['requested']==end['ack'] and not end['closeTimeout']
    assert digest(path)==expected
    print(key,'ok',end['ack'],flush=True)
if __name__=='__main__':trial(*sys.argv[1:])