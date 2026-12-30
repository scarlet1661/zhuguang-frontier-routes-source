"""T0034. Sell only the owned portion of a mixed load in a disposable copy of the checked game save."""
from label_trial441 import authorized,version,Run,OUT,Test,menu,seed,checkend,board,validate
from collections import Counter
import sys,uuid

def active(s,button):
    return any(x.strip().startswith(button) for x in menu(s))

def loads(s):
    rows=Counter()
    for slot,units,code,kind,role,good,content,*xyz in s['model']['cases306']:
        rows[role,good if role=='trade' else content]+=units
    return rows

def run(t):
    c=t.c
    board(c,t)
    t.hit('药品')
    ready=t.note('available',False,True)
    assert ready['data']['economy']['hold']['medicine']['units']==12
    validate(ready,{1:8,2:8,4:8},None)
    before=loads(ready)
    assert before['trade','medicine']==12 and before['contract','medicine']==4,before
    for _ in range(11):
        if not active(t.pull(),'+'):break
        t.hit('+',.19)
    top=t.note('ceiling',False)
    assert active(top,'卖出') and not active(top,'+'),menu(top)
    # Same input as manual quantity increments, one extra past the rightmost enabled step.
    c.key('Right')
    limited=t.note('limited',True)
    assert not active(limited,'+') and active(limited,'卖出'),menu(limited)
    assert limited['slot']==top['slot'] and limited['credits']==top['credits'] and limited['data']['economy']['hold']==top['data']['economy']['hold']
    t.hit('卖出')
    quoted=t.note('quote',False)
    assert active(quoted,'确认卖出') and not active(quoted,'+'),menu(quoted)
    t.hit('确认卖出')
    paid=t.note('posted',False)
    assert paid['credits']>ready['credits'] and paid['data']['economy']['hold']['medicine']['units']==0
    assert paid['busy'] and paid['pending']==12 and paid['data']['loaded']*4==12
    assert not active(paid,'确认卖出')
    t.hit('F3')
    t.note('leaving',True)
    t.wait(lambda s:not s['busy'],'sale completed',90)
    t.pause(.62)
    left=t.note('retained',True)
    assert left['credits']==paid['credits'] and sum(left['slot'])==left['data']['loaded']*4==12
    t.hit('F2')
    if active(t.pull(),'交易'):t.hit('交易')
    t.hit('药品')
    after=t.note('owned-none',True,True)
    assert after['credits']==left['credits'] and not active(after,'卖出') and not active(after,'确认卖出')
    assert after['data']['order_key']==ready['data']['order_key']=='relief'
    del before['trade','medicine']
    from label_verify441 import unpack
    real=unpack(after)
    remaining=loads(dict(model=dict(cases306=real)))
    assert remaining==before and sum(before.values())==12,(remaining,before)
    validate(after,{1:8,2:4,4:0},{1:8,2:4,4:1})
    print('only own medicine was sold',dict(before),flush=True)

def trial(n,ticket,mode):
    authorized(ticket)
    assert mode=='sale' and n=='441'
    v,source=version(n)
    tag='box'+n+'-sale-'+uuid.uuid4().hex[:6]
    assert not (OUT/'profiles'/tag).exists()
    print(tag,flush=True)
    c=Run(v,tag,tag,1080,3,timeout=173)
    c.ticket=ticket
    assert c.user.parent==OUT/'profiles' and c.user.resolve()==c.user
    c.deferred['labels.json']=dict(mode=mode,source=source,profile=seed(c,mode),views={})
    authorized(ticket)
    with c:
        assert c.settings['existing'] and not c.settings['osInput'] and not c.settings['screenCaptured']
        assert c.settings['programme']==source
        t=Test(c)
        try:
            run(t)
            c.drain()
        except Exception:
            authorized(ticket)
            t.photo('failure')
            raise
        finally:
            for k in list(c.deferred):
                if k.startswith('state-'):del c.deferred[k]
    authorized(ticket)
    checkend(c)
    print('recorded',tag,flush=True)
if __name__=='__main__':trial(*sys.argv[1:])
