"""Exercise production sessions, not a manufactured ore balance. The only UI seed
is the file the isolated session encoded after the mine job and the two calls.
"""
import hashlib,json,re,sys,uuid
from bay_trial306 import board,Dealer,Cockpit,OUT,SLOT,load,certified
from isolate import store

def boot(tag,name,frames=0):
    assert __debug__ and re.fullmatch(r'crossing[0-9]{3,4}',tag)
    key=name+tag[8:]+'-'+uuid.uuid4().hex[:6]
    print(key,flush=True)
    return Cockpit(tag,key,key,720,frames,timeout=175)
def checkend(run):
    end=load(run.target/'end.json')
    assert end['exit']==0 and end['ack']==end['requested'] and not end['closeTimeout'] and not end['exception']
    assert not run.settings['osInput'] and not run.settings['screenCaptured']
def matrix(tag):
    run=boot(tag,'lab')
    with run as c:
        assert not c.settings['existing']
        p=Dealer(c)
        p.wait(lambda s:s['title'] and not s['cover'],'entry',55)
        bundle={}
        for term in ('origin350','mix350','jump350','direct350','pair350'):
            reply=c.action('state',term)['origin350']
            print(term,reply.get('failed','ok'),reply.get('balance',''),reply.get('offer',{}).get('message',''),flush=True)
            if 'ready' in reply:
                raw=json.loads(reply.pop('ready'))
                store(c.target/'ready.json',raw)
            if 'fitted' in reply:
                raw=json.loads(reply.pop('fitted'))
                store(c.target/(term+'.json'),raw)
            bundle[term]=reply
        store(c.target/'checks.json',bundle)
    checkend(run)
    assert all(r.get('ok')for r in bundle.values()),{i:a.get('failed') for i,a in bundle.items() if not a.get('ok')}
    print('passed',flush=True)

def receipt(path):
    assert path.resolve()==path and (path.is_relative_to(OUT/'tests') or path.is_relative_to(OUT/'profiles'))
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    return json.loads(certified(path,sha)['payload']),sha
def equipment(state):
    return [x for x in state['economy']['ledger'] if x['kind']in
            ('module_start','module_fit','assay_work','ship_fit','assay_intake','assay_ping')]

def visit(tag,folder,case="origin350"):
    assert case in ("pair350","origin350","jump350")
    install=case=="origin350"
    assert re.fullmatch(r'lab[0-9]{3,4}-[0-9a-f]{6}',folder)
    root=OUT/'tests'/folder
    assert root.resolve()==root
    assert load(root/'start.json')['programme']==load(OUT/(tag+'-play')/'inputs.json')['gameSourceHash']
    assert load(root/'checks.json')[case]['ok'] and load(root/'end.json')['exit']==0
    seed=root/('ready.json' if install else case+'.json')
    ready,digest=receipt(seed)
    expected,_=receipt(root/(case+'.json'))
    assert equipment(ready)[-1]['kind']==('module_start' if install else 'module_fit') and equipment(expected)[-1]['kind']=='module_fit'
    run=boot(tag,'fit' if install else 'lot' if case=='pair350' else 'mix',3)
    target=run.user/SLOT
    assert not any(run.user.iterdir()) and target.resolve()==target and target.is_relative_to(run.user)
    target.parent.mkdir(parents=True)
    raw=seed.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==digest
    with target.open('xb')as f:f.write(raw)
    with run as c:
        trace=[]
        p=Dealer(c)
        board(c,p)
        def record(key,do=True):
            s=c.action('state')
            assert s['dock']=='haven' and not s['busy'] and not s['save']
            x=dict(name=key,credits=s['credits'],words=s['words'],buttons=[v['text']for v in s['menu']if v['on']],
                   parts=s['data']['economy']['hold']['parts']['units'],events=equipment(s['data']))
            trace.append(x)
            print(key,s['credits'],x['buttons'][-5:],flush=True)
            if do:p.photo(key)
            return x
        p.press('委托加工',.92)
        if install:
            d=record('order')
            if not any(x.startswith('安装组件')for x in d['buttons']):
                p.press('冷链组件',.7)
                d=record('ready')
            assert d['events']==equipment(ready) and d['parts']==0
            p.press('安装组件',1.)
            fixed=record('mounted')
            assert fixed['credits']==ready['credits'] and fixed['events']==equipment(expected)
            assert not any(x.startswith(('安装组件','确认制造')) for x in fixed['buttons'])
            p.press('查看船舶专长',.67)
            profile=record('profile',False)
            assert any(x.startswith('查看组件履历') for x in profile['buttons'])
            p.press('查看组件履历',.67)
            back=record('returned',False)
            assert back['events']==fixed['events'] and back['credits']==fixed['credits']
        else:
            p.press('跃迁核心' if case=='jump350' else '冷链组件',1.)
            owned=record('owned')
            assert owned['events']==equipment(expected) and owned['credits']==expected['credits'] and owned['parts']==0
            assert not any(x.startswith(('安装组件','查看价格','确认制造')) for x in owned['buttons'])
            print('loaded',case,flush=True)
        c.deferred['panel.json']=dict(steps=trace,source=folder,sha=digest,case=case)
    checkend(run)
    disk,sha=receipt(target)
    assert disk['credits']==expected['credits'] and equipment(disk)==equipment(expected)
    assert not disk['economy']['manufacturing']['job'] and not disk['economy']['hold']['parts']['units']
    print('verified',sha,flush=True)

if __name__=='__main__':
    if len(sys.argv)==2:matrix(sys.argv[1])
    else:visit(*sys.argv[1:])
