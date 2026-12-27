"""Run short fixed duty scenes with real crew, real orders and no desktop input.
No actor transform writes. The pilot can start at a recorded seat pose only.
"""
import json,math,re,sys,time,uuid
from bay_trial306 import Dealer,Cockpit,OUT,SLOT,load,certified
from origin_play350 import checkend
from mixed_check import envelope
from isolate import store

def capture(tag,mode,src=None):
    assert __debug__ and re.fullmatch(r'crossing[0-9]{3,4}',tag)
    assert mode in ('duty','seed','cargo','fault','walk')
    mode_key='service' if mode=='seed' else 'tech'+mode
    name=mode_key+tag[8:]+'-'+uuid.uuid4().hex[:6]
    follow=mode in ('cargo','walk') and int(tag[8:])>=358
    run=Cockpit(tag,name,name,1080 if src else 720,36 if follow else (5 if src else 0),live=follow,timeout=176)
    print(name,flush=True)
    if src:
        assert re.fullmatch('service[0-9]{3,4}-[0-9a-f]{6}',src)
        source=OUT/'tests'/src/('fault.json' if mode in ('fault','walk') else 'cargo.json')
        assert source.resolve()==source
        original=load(source);main=json.loads(original['payload'])
        view=json.loads(certified(OUT/'tests/roster189-3264e8/stopped.json',
            'cc5c9be00f3f7558a41007257b8ba448df2bdfcf4a151e1ed8a542dbf97f3ca0')['payload'])['crew_view']
        assert main['engineer']['employed'] and view['seated'] and view['ship']=='legacy-kestrel-0001'
        main['crew_view']=view
        dest=run.user/SLOT
        assert not any(run.user.iterdir()) and not dest.exists() and dest.resolve()==dest
        dest.parent.mkdir(parents=True)
        store(dest,envelope(original,main))
    if follow:
        from native_movie import NativeMovie
        run.encoder=NativeMovie(run.target,24)
    with run as c:
        t=Dealer(c)
        t.wait(lambda s: s['title'] and not s['cover'],'title',54)
        if mode=='seed':
            assert not c.settings['existing']
            r=c.action('state','crew-seed356')['seed356']
            for k in ('cargo','fault'):
                if 'file' in r[k]:
                    store(c.target/(k+'.json'),json.loads(r[k].pop('file')))
            print(r)
            store(c.target/'fixture.json',r)
            assert r['missing'] and not r['attendance'] and not r['shapes'] and r['clean'] and r['reported']=='轮机员骨架不可用'
            assert r['cargo'].get('wanted')=='cargo' and r['fault'].get('wanted')=='engineering'
        else:
            assert c.settings['existing'] and src
            frames=[];marks={};clock=time.monotonic()
            c.deferred['motion.json']=dict(trace=frames,marks=marks,mode=mode,origin=src)
            def trace(tag=''):
                for _ in range(128):
                    st=c.action('state','frames356')
                    assert not st['missing356']
                    rows=st.pop('frames356')
                    frames.extend(rows)
                    if len(rows)<80:break
                assert frames,st.get('message')
                if tag:
                    info={k:st[k] for k in ('at','sit','time','yaw','pitch','message','frame','block356','stage') if k in st}
                    info['i']=len(frames)-1;marks[tag]=info
                    last=frames[-1]
                    print(tag,'robot',*[round(k,1) for k in last['foot']],last['post'],round(last['look'],2),round(last['work'],2),
                          'view',*[round(k)for k in st['at']],st.get('block356'),flush=True)
                    t.photo(tag)
                return frames[-1]
            def until(test,reason,limit=42):
                end=time.monotonic()+limit
                while time.monotonic()<end:
                    row=trace()
                    if test(row):return row
                    t.pause(.19)
                trace('timeout')
                raise TimeoutError((reason,row))
            t.pause(.34)
            t.press('继续游戏')
            st=t.wait(lambda a:a['started'] and not a['cover'],'control',32)
            t.pause(1.35)
            first=c.action('state','attendance')
            print('initial',first['at'],first['sit'],first['attendance'],flush=True)
            assert first['sit'] and 'feet' in first['attendance']
            trace()
            t.pause(.3)
            if mode in ('cargo','duty'):
                until(lambda r: r['foot'][0]<-92,'cross berth')
            else:
                until(lambda r: r['foot'][0]<-470,'through hold')
            if mode!='duty':
                c.key('E')
                t.wait(lambda a:not a['sit'],'stand');t.pause(.5)
            if mode in ('cargo','duty'):
                if mode=='cargo':
                    t.walk(-55,6);t.face(-164,-13,.28);trace('arrive')
                    until(lambda r:r['look']>.13,'raise');trace('raise')
                until(lambda r:r['at'] and r['ticks']>=1,'read')
                if mode=='cargo':trace('inspect')
                if mode=='duty':
                    t.press('作业');t.press('值班');trace('handover')
                    t.press('接手核舱');t.press('航行')
                until(lambda r:r['retract'],'withdraw',14)
                if mode=='cargo':trace('release')
                until(lambda r:not r['retract'] and r['look']<.01,'turn',6)
                if mode=='cargo':trace('park')
                state=c.action('state')
                duty=state['data']['economy']['watch']['legacy-kestrel-0001']
                assert duty['countedBy']==('engineer' if mode=='cargo' else 'pilot') and not duty['assignment'],duty
                c.deferred['result.json']=duty
            else:
                t.walk(-215,5);t.walk(-542,-19)
                t.face(154,-10,.45);trace('pass')
                until(lambda r:r['foot'][0]<-742,'entry')
                t.walk(-668,-16);t.face(132,-14,.39);trace('turn')
                until(lambda r:r['foot'][1]>126 or r['work']>0,'clear threshold')
                t.walk(-849,-31)
                t.face(88,-14,.27);trace('overlook')
                until(lambda r:r['work']>.17,'reach');trace('reach')
                until(lambda r:r['work']>.999,'working');trace('contact')
                if mode=='walk':
                    t.walk(-833,29);t.face(82,-19,.25);trace('yield')
                    until(lambda r:r['yield'],'clear',9);trace('clear')
                else:
                    until(lambda r:r['step']>0,'signed');trace('diagnosed')
                    until(lambda r:r['retract'],'release',22);trace('lower')
                until(lambda r:r['work']==0 and not r['retract'],'stowed',9);trace('clearance')
                if mode=='walk':
                    # First hold the walking line clear, then take the real service point.
                    until(lambda r:abs(r['foot'][0]+813.75)>58,'lane',10)
                    trace('stepaside')
                    t.walk(-835,95)
                    trace('stand')
                    at=c.action("state")["at"]
                    dx,dy=-835-at[0],177.645-at[1]
                    t.face(math.degrees(math.atan2(dy,dx)),math.degrees(math.atan2(186.87-at[2]-76,math.hypot(dx,dy))),.32)
                    t.pause(.28)
                    aimed=c.action("state","attendance")
                    assert aimed['aim']=='engineering',(aimed['aim'],at)
                    c.key('E');t.pause(.57)
                    assert c.action('state','attendance')['attendance']['panelId']=='engineering'
                    trace('handover')
                    c.key('One');t.pause(.6)
                    taken=c.action('state')['data']['engineer']['job']
                    c.deferred['result.json']=taken
                    assert taken['held'] and taken['phase']=='taken_over',taken
                    trace('manual')
            t.pause(.45);trace()
            print(len(frames),'steps',len(marks),'views',round(time.monotonic()-clock,1),'s')
    checkend(run)
if __name__=='__main__':capture(*sys.argv[1:])
