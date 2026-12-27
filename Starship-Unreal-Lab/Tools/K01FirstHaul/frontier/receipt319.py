"""F3 duplicate click, failed write and reader re-entry, only on private fixtures."""
import json, sys, uuid, re
from dock_trial305 import Trial, Cockpit, checkpoint, SLOT, open_save, menu, load, store, digest, OUT
from exceptions import twice

def clean(c):
    end=load(c.target/'end.json')
    assert not c.settings['osInput'] and not c.settings['screenCaptured'] and end['normalWindowChecks']
    assert not end['exit'] and not end['exception'] and not end['closeTimeout'] and not end['videoFrames']
    assert not list((c.user/SLOT).parent.glob('*.pending-*'))

def account(s):
    return (s['job'],s['stage'],s['credits'],s['slot'],s['pending'],s['busy'],s['dock'],
            *[s['data'].get(k)for k in ('receipt','paid','loaded','economy')])

def denial_after_checkpoint(c,t,file,button):
    # Watch a replacement of this run's own slot, then hold the existing
    # gate between the navigation and cargo commits. Never access a user save.
    import threading,time
    from concurrent.futures import ThreadPoolExecutor
    key=file.with_suffix('.json.lock')
    initial=file.stat().st_ino
    assert key.resolve()==key and initial!=0
    release=threading.Event();started=threading.Event()
    def lock_transaction():
        until=time.monotonic()+4.
        started.set()
        while time.monotonic()<until:
            try:
                if file.stat().st_ino!=initial:
                    with key.open('a+b'):
                        pin=digest(file)
                        held=json.loads(load(file)['payload'])
                        assert held['stage']=='rendezvous' and not held['paid'] and not held['credits']
                        if not release.wait(8.):raise TimeoutError('inspection of rejected transaction')
                        assert digest(file)==pin
                        return pin
            except (FileNotFoundError,PermissionError):
                pass  # slot is between names or checkpoint still holds the lock
            time.sleep(.0005)
        raise TimeoutError('did not acquire the fixture gate during a pending job')
    with ThreadPoolExecutor(1)as pool:
        held=pool.submit(lock_transaction)
        try:
            assert started.wait(1)
            t.hit(button,.67)
            s=t.mark('blocked-receipt')
        finally:
            release.set()
        checkpointHash=held.result()
    assert not s['busy'] and not s['pending'] and s['slot']==t.volume
    assert s['stage']=='rendezvous' and not s['credits'] and not s['data']['paid']
    assert s['save']=='failed' or '失败'in s['message']
    assert not list(file.parent.glob('*.pending-*'))
    return dict(checkpoint=checkpointHash,paid=0,credits=s['credits'],onboard=s['slot'],message=s['message'])

def receipt(version,step):
    assert re.fullmatch('crossing[0-9]{3,4}',version) and step in ('denied','twice','second')
    label='receipt'+version[8:]+'-'+uuid.uuid4().hex[:6]
    c=Cockpit(version,label,label,1080,0,timeout=145)
    file=c.user/SLOT
    assert file.resolve()==file and file.is_relative_to(c.user) and not any(c.user.iterdir())
    print(label,step,flush=True)
    port=checkpoint(c,'unload')
    test={'id':label,'request':step,'source':c.deferred['origin.json']}
    with c:
        t=Trial(c);t.port=port
        initial=open_save(t)
        assert initial['dock']==port and initial['slot']==t.volume and not initial['busy']
        t.hit('F3',.67)
        button='卸货并结算';first=t.pull()
        assert button in menu(first)
        key=file.with_suffix('.json.lock')
        assert key.resolve()==key
        if step=='denied':
            with key.open('a+b'):
                before=digest(file)
                t.hit(button,.58)
                stopped=t.mark('stopped')
                assert stopped['save']=='failed' or stopped['navFail'] or '失败'in stopped['message']
                assert before==digest(file) and account(first)==account(stopped)
                assert not list(file.parent.glob('*.pending-*'))
                test['refused']={'original':before,'noMutation':True,'save':stopped['save'],'message':stopped['message']}
            t.pause(.37)
            enabled=menu(t.pull())
            if button not in enabled and '重试'in ''.join(enabled):
                button='重试'
            elif button not in enabled and stopped['navFail']:
                c.key('C');t.pause(.55)
        elif step=='second':
            test['refused']=denial_after_checkpoint(c,t,file,button)
            t.pause(.37)
        assert any(b.startswith(button) for b in menu(t.pull())),menu(t.pull())
        s=twice(t,button,'posted')
        assert s['credits']==1130 and s['busy'] and s['pending']==12 and s['data']['paid']==['BR-001']
        assert s['stage']=='settled' and s['slot']==t.volume
        envelope=load(file)
        payload=json.loads(envelope['payload'])
        assert payload['paid']==['BR-001'] and payload['credits']==1130
        assert envelope.get('handling') and envelope.get('handling_hash')
        backup=load(file.with_suffix('.json.bak'))
        a=json.loads(backup['payload'])
        assert a['paid']==[] and not a['credits'] and a['stage']=='rendezvous'
        test.update(charged=s['credits'],paid=s['data']['paid'],previous=a['credits'],hasResume=True,after=digest(file))
    clean(c)
    test['closed']=digest(file);test['sourceProgram']=c.settings['programme']
    store(c.target/'verified.json',test)
    print('verified',label,test,flush=True)

def readback(version,label):
    assert re.fullmatch('crossing[0-9]{3,4}',version) and re.fullmatch('receipt'+version[8:]+'-[0-9a-f]{6}',label)
    src=OUT/'profiles'/label/SLOT
    pin=load(OUT/'tests'/label/'verified.json')
    assert src.resolve()==src and digest(src)==pin['closed'] and pin['id']==label and pin['hasResume']
    name='reentry'+version[8:]+'-'+uuid.uuid4().hex[:6]
    print(name,label,flush=True)
    c=Cockpit(version,name,name,1080,0,timeout=170)
    dst=c.user/SLOT
    assert dst.resolve()==dst and dst.is_relative_to(c.user) and not any(c.user.iterdir()) and src!=dst
    dst.parent.mkdir(parents=True)
    with dst.open('xb')as f:f.write(src.read_bytes())
    assert digest(src)==digest(dst)==pin['closed']
    with c:
        t=Trial(c);t.port='relay'
        s=open_save(t)
        assert c.settings['programme']==pin['sourceProgram']
        assert s['credits']==1130 and s['data']['paid']==['BR-001'] and s['stage']=='settled' and s['dock']=='relay'
        assert '卸货并结算' not in menu(s)
        if s['busy']:
            t.hit('F3',.46)
            assert '卸货并结算'not in menu(t.pull())
            t.wait(lambda a:not a['busy'],'cart returned',74)
        end=t.mark('clear')
        assert end['credits']==1130 and end['data']['paid']==['BR-001'] and not end['pending'] and not sum(end['slot'])
        assert end['stock']==t.volume and not end['busy'] and end['dock']=='relay'
    clean(c)
    assert digest(src)==pin['closed']
    store(c.target/'verified.json',dict(id=name,original=label,source=pin['closed'],receipt=end['data']['paid'],
          credits=end['credits'],warehouse=end['stock'],cargo=end['slot'],startedBusy=s['busy']))
    print('verified',name,s['busy'],end['stock'],end['credits'],flush=True)

if __name__=='__main__':
    if sys.argv[2]=='resume':readback(sys.argv[1],sys.argv[3])
    else:receipt(sys.argv[1],sys.argv[2])
