"""Short, separate UE processes against throwaway captain profiles only.
No access to a live campaign. Read the title before resuming, compare both the
on-disk envelope and in-game state, and leave input fingerprints for review.
"""
from pathlib import Path
import datetime, os, stat, re, sys, json, uuid
from dock_trial305 import Trial, Cockpit, checkpoint, SLOT, menu, load, store, digest, OUT
from receipt319 import account, twice
from meadow_glass import blake3

PAID='ae56c30896f93548a616a8e908ed835edd2eeb14d2e9000786fdbb85d6496a11'
UNPAID=[8,4,0,0,0]
DAY=datetime.datetime(2026,11,9,10,45,13,tzinfo=datetime.timezone.utc)
CASES=('recovery','payment','future','invalid','empty','unavailable','older','spare')

def slot(path,suffix):
    x=path.with_name(path.name+suffix)
    assert path.name=='campaign-unreal.json' and x.parent==path.parent and x.resolve()==x
    return x

def plant(path,suffix,data,minutes):
    x=slot(path,suffix)
    with x.open('xb') as f: f.write(data)
    stamp=(DAY+datetime.timedelta(minutes=minutes)).timestamp()
    os.utime(x,(stamp,stamp))
    return x

def fixture(c,case):
    assert case in CASES and not any(c.user.iterdir())
    path=c.user/SLOT
    if case=='empty':return
    checkpoint(c,'unload')
    if case=='unavailable':return
    payload=path.read_bytes()
    src=OUT/'profiles'/'receipt320-f638ae'/SLOT
    assert src.resolve()==src and digest(src)==PAID
    paid=src.read_bytes()
    future=json.dumps({**json.loads(paid),'version':999},ensure_ascii=False).encode()
    bad=b'{"engine":"unreal","version":9,"payload":'
    if case=='recovery':
        # The newer invalid backup must not shadow the newer of the good
        # ones. The even newer, valid staging file was never committed.
        path.write_bytes(bad)
        plant(path,'.bak',payload,-6)
        plant(path,'.backup-'+32*'1',paid,0)
        plant(path,'.backup-'+32*'2',bad,4)
        plant(path,'.pending-'+32*'3',payload,8)
    elif case=='future':
        path.write_bytes(future)
        plant(path,'.bak',payload,0)
    elif case=='invalid':
        path.write_bytes(bad)
        plant(path,'.bak',b'not a save',0)
    elif case=='older':
        prior=path.rename(slot(path,'.bak'))
        stamp=(DAY-datetime.timedelta(minutes=9)).timestamp()
        os.utime(prior,(stamp,stamp))
    elif case=='payment':
        plant(path,'.bak',payload,-6)
    elif case=='spare':
        plant(path,'.bak',future,0)

def listing(path):
    assert path.resolve()==path and path.is_relative_to(OUT/'profiles')
    result={}
    for x in sorted(path.parent.glob(path.name+'*')):
        if x.name==path.name+'.lock':continue
        assert x.resolve()==x and x.is_file() and x.stat().st_nlink==1
        result[x.name[len(path.name):] or 'primary']=digest(x)
    return result

def details(s):
    return dict(port=s['dock'],stage=s['stage'],credits=s['credits'],paid=s['data']['paid'],
        cargo=s['slot'],pending=s['pending'],warehouse=s['stock'],busy=s['busy'],
        job=s['job'],save=s['save'],message=s['message'],buttons=menu(s))

def disk(path):
    env=load(path); data=env['payload']
    assert env['engine']=='unreal' and env['blake3']==blake3(data.encode()).hexdigest()
    if 'handling' in env:
        assert env['handling_hash']==blake3((env['blake3']+env['handling']).encode()).hexdigest()
    root=json.loads(data)
    return dict(credits=root['credits'],paid=root['paid'],stage=root['stage'],
                port=root['flight']['dock'],version=env['version'],motion=bool(env.get('handling')))

def preserved(c,p):
    end=load(c.target/'end.json')
    assert not c.settings['osInput'] and not c.settings['screenCaptured'] and end['normalWindowChecks']
    assert not end['exit'] and not end['exception'] and not end['closeTimeout']
    p.update(pid=end['pid'],normalWindowChecks=end['normalWindowChecks'],source=c.settings['programme'])
    p['closed']=listing(c.user/SLOT)
    assert {k:h for k,h in p['before'].items() if k.startswith('.pending-')}=={
           k:h for k,h in p['closed'].items() if k.startswith('.pending-')}

def check_unpaid(s):
    assert s['credits']==0 and s['data']['paid']==[] and s['stage']=='rendezvous' and s['dock']=='relay'
    assert s['slot']==UNPAID and not s['busy']

def check_paid(s):
    assert s['credits']==1130 and s['data']['paid']==['BR-001'] and s['stage']=='settled' and s['dock']=='relay'
    assert '卸货并结算' not in menu(s)

def confirm(t,p,path):
    button='卸货并结算'
    t.hit('F3',.64)
    start=t.pull()
    assert button in menu(start)
    check_unpaid(start)
    # Refuse the real Win32 replacement even though a temporary file
    # can still be created. This exercises the rollback, not a mock.
    pin=listing(path)
    assert path.resolve()==path and path.is_file() and path.stat().st_nlink==1
    os.chmod(path,stat.S_IREAD)
    try:
        t.hit(button,.72)
        blocked=t.mark('refused',True)
        assert account(start)==account(blocked) and pin==listing(path)
        check_unpaid(blocked)
        assert blocked['save']=='failed' or blocked['navFail'] or '失败' in blocked['message']
        p['denied']={'state':details(blocked),'pinned':pin}
    finally:
        os.chmod(path,stat.S_IREAD|stat.S_IWRITE)
    t.pause(.37)
    buttons=menu(t.pull())
    if button not in buttons and '重试' in ''.join(buttons):button='重试'
    elif button not in buttons and blocked['navFail']:
        t.c.key('C');t.pause(.55)
    assert any(b.startswith(button) for b in menu(t.pull())),menu(t.pull())
    with slot(path,'.bak').open('rb'):  # Windows disallows replacement of this file
        s=twice(t,button,'posted')
        check_paid(s)
        assert s['busy'] and s['pending']==12 and s['slot']==UNPAID
        files=listing(path)
        assert files['.bak']==pin['.bak']
        preserved=[disk(slot(path,k)) for k in files if k.startswith('.backup-')]
        assert any(b['stage']=='rendezvous' and not b['credits'] and not b['paid'] for b in preserved)
        commit=disk(path)
        assert commit['motion'] and commit['paid']==['BR-001'] and commit['credits']==1130
        p['accepted']=dict(state=details(s),retry=button,primary=commit,files=files,prior=preserved)
        t.photo('accepted')

def run(version,case,original=''):
    from contextlib import nullcontext, contextmanager
    assert __debug__ and sys.platform=='win32' and case in CASES and re.fullmatch(r'crossing\d{3,4}',version)
    prefix='vault'+version[8:]+'-'
    if original:
        assert re.fullmatch(prefix+'[0-9a-f]{6}',original)
        prior=load(OUT/'tests'/original/'verified.json')
        assert prior['id']==original and prior['case']==case and not prior['reopen'] and prior['version']==version
    label=prefix+uuid.uuid4().hex[:6]
    print('session',label,case,original or 'initial',flush=True)
    c=Cockpit(version,label,original or label,1080,0 if original or case in ('spare','empty') else 2,timeout=170)
    path=c.user/SLOT
    assert path.resolve()==path and path.is_relative_to(c.user) and c.user.parent==OUT/'profiles'
    if not original:fixture(c,case)
    p=dict(case=case,id=label,version=version,reopen=original,before=listing(path))
    if original:assert prior['closed']==p['before']
    store(c.target/'input.json',p)
    baseline=(version=='crossing324')
    assert not baseline or (case=='recovery' and not original)
    readonly=case in ('invalid','future','unavailable')
    restore=not original and not baseline and case in ('older','recovery')
    action='只读预览' if readonly else '从备份继续' if restore else '开始游戏' if case=='empty' and not original else '继续游戏'
    @contextmanager
    def block():
        import ctypes as ct
        from ctypes import wintypes as w
        kernel=ct.WinDLL('kernel32',use_last_error=True)
        kernel.CreateFileW.restype=w.HANDLE
        kernel.CreateFileW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,w.LPVOID,w.DWORD,w.DWORD,w.HANDLE]
        kernel.CloseHandle.argtypes=[w.HANDLE]
        handle=kernel.CreateFileW(str(path),0x80000000,0,None,3,128,None)
        if handle==w.HANDLE(-1).value:raise ct.WinError(ct.get_last_error())
        try:yield
        finally:assert kernel.CloseHandle(handle)

    with (block() if case=='unavailable' else nullcontext()), c:
        t=Trial(c)
        t.wait(lambda s:not s['cover'] and s['title'],'title',70)
        t.pause(1.1)
        title=t.pull()
        p['title']=details(title)
        print('title',menu(title),p['title']['message'],flush=True)
        assert action in menu(title) and len(set(menu(title))&{'只读预览','从备份继续','继续游戏','开始游戏'})==1
        if not original and c.fps:t.photo('entry')
        if case!='unavailable':assert p['before']==listing(path)
        if readonly:
            # Slate lists widget children in layout order. Only the selected
            # action indicates which item Enter would actually trigger.
            selection=c.action('state','look302')['look302']['focus']
            c.deferred.pop('state-%03d.json'%c.ask,None)
            assert selection=='quit' and '退出游戏' in menu(title),selection
            p['default']=selection
        t.hit(action)
        t.wait(lambda s:s['started'] and not s['cover'] and not s['title'],'resume',35)
        t.pause(1.19)
        s=t.mark('captain')
        p['after']=details(s)
        if readonly or case=='empty':
            assert s['stage']=='available' and s['dock']=='haven' and not sum(s['slot']) and not s['credits']
            assert not s['data']['paid'] and s['data']['order_key']=='relief'
        elif case=='recovery' or (case=='payment' and original):
            check_paid(s)
            if case=='payment':
                t.hit('F3',.46)
                assert '卸货并结算' not in menu(t.pull())
                t.wait(lambda b:not b['busy'],'cart returned',78)
                s=t.mark('cleared',False)
                check_paid(s)
                assert not s['pending'] and not sum(s['slot']) and s['stock']==UNPAID and not s['busy']
                p['cleared']=details(s)
        else:
            check_unpaid(s)
            if case=='payment':confirm(t,p,path)
    preserved(c,p)
    if readonly:
        assert p['before']==p['closed']
    else:
        d=disk(path)
        p['disk']=d
        if case in ('payment','recovery'):
            assert d['credits']==1130 and d['paid']==['BR-001'] and d['stage']=='settled' and d['port']=='relay'
        elif case=='empty':assert d['port']=='haven' and d['stage']=='available' and not d['credits']
        else:assert d['stage']=='rendezvous' and not d['paid'] and d['port']=='relay'
        if case=='spare':assert p['before']['.bak']==p['closed']['.bak'] and any(k.startswith('.backup-') for k in p['closed'])
        if case=='recovery' and not original:
            assert p['before']['primary'] in [h for k,h in p['closed'].items() if k.startswith('.corrupt-')]
            assert p['closed']['.backup-'+32*'1']==PAID
    if original:assert p['pid']!=prior['pid'] and p['source']==prior['source']
    store(c.target/'verified.json',p)
    print('verified',label,case,'reopen' if original else 'first',action,p['after']['credits'],flush=True)

def collect(version,labels):
    # Re-evaluate independent local evidence, including after both process
    # lifetimes. Do not infer success from a launch or a caption alone.
    assert re.fullmatch(r'crossing\d{3,4}',version)
    baseline,*items=labels
    def evidence(name):
        assert re.fullmatch(r'vault[0-9]{3,4}-[a-f0-9]{6}',name)
        root=OUT/'tests'/name
        proof=load(root/'verified.json')
        end=load(root/'end.json')
        assert proof['id']==name and proof['before']==load(root/'input.json')['before']
        assert end['pid']==proof['pid'] and end['normalWindowChecks'] and end['exit']==0 and not end['exception']
        assert not end['closeTimeout']
        return proof
    older=evidence(baseline)
    assert older['version']=='crossing324' and older['case']=='recovery'
    player=load(OUT/(version+'-play')/'inputs.json')
    twin=load(OUT/(version+'-fixture')/'inputs.json')
    assert not player['observer'] and twin['observer']
    assert player['inputs']==player['playerInputs']==twin['playerInputs']
    assert player['gameSourceHash']==twin['gameSourceHash']
    records={}
    for name in items:
        b=evidence(name);a=evidence(b['reopen'])
        assert a['version']==b['version']==version and a['case']==b['case']
        assert b['source']==a['source']==player['gameSourceHash'] and a['pid']!=b['pid']
        assert a['closed']==b['before'] and not a['reopen']
        k=a['case']
        assert k in CASES and k not in records
        if k in ('invalid','future','unavailable'):
            assert a['before']==a['closed']==b['closed']
            assert all('只读预览' in item['title']['buttons'] for item in (a,b))
        elif k=='recovery':
            assert older['before']==a['before'] and a['before']['.backup-'+32*'1']==PAID
            assert a['after']['credits']==b['after']['credits']==1130
            assert '从备份继续' in a['title']['buttons'] and '继续游戏' in b['title']['buttons']
        elif k=='payment':
            assert a['denied']['pinned']==a['before'] and a['denied']['state']['cargo']==UNPAID
            assert a['accepted']['primary']['paid']==b['cleared']['paid']==['BR-001']
            assert b['cleared']['credits']==1130 and b['cleared']['warehouse']==UNPAID
            assert not sum(b['cleared']['cargo']) and not b['cleared']['pending']
        elif k=='older':
            assert 'primary' not in a['before'] and a['before']['.bak']==a['closed']['.bak']
            assert a['after']['port']==b['after']['port']=='relay'
        elif k=='empty':
            assert not a['before'] and a['disk']['port']==b['disk']['port']=='haven'
        elif k=='spare':
            assert a['before']['.bak']==b['closed']['.bak']
        records[k]=dict(first=a['id'],second=name,pids=[a['pid'],b['pid']],input=a['before'],
                        restored=b.get('cleared',b['after']),hashes=b['closed'])
    assert set(records)==set(CASES)
    result=dict(version=version,prior=baseline,game=player['gameSourceHash'],inputs=len(player['inputs']),
                player=player['exe'],observer=twin['exe'],cases=records)
    target=OUT/'tests'/records['recovery']['first']/'checks.json'
    if target.exists():assert load(target)==result
    else:store(target,result)
    print('validated',len(records),'pairs',target)

if __name__=='__main__':
    if sys.argv[2]=='verify':collect(sys.argv[1],sys.argv[3:])
    else:run(*sys.argv[1:])
