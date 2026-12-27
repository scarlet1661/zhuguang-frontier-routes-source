"""Reopen a real encoded two-ship career, then find a discarded slip from the owner's page."""
from bay_trial306 import board,Dealer,Cockpit,OUT,SLOT,load,certified
from origin_play350 import checkend
from isolate import store
import json,sys,uuid,re,shutil

def run(tag,prior=None):
    assert __debug__ and re.fullmatch('crossing[0-9]{3,4}',tag)
    folder=('books' if prior else 'audit')+tag[8:]+'-'+uuid.uuid4().hex[:6]
    print(folder,flush=True)
    c=Cockpit(tag,folder,folder,720,3 if prior else 0,timeout=144)
    if prior:
        assert re.fullmatch('audit[0-9]{3,4}-[a-f0-9]{6}',prior)
        source=OUT/'tests'/prior/'career.json'
        assert source.resolve()==source
        expected=json.loads(load(source)['payload'])
        assert expected['economy']['charter']['state']['Shipped']==72 and expected['credits']==7696
    else:
        source=OUT/'tests/duty193-826e93/two.json'
        certified(source,'682b68d454a34b62eb55711df6a845f0ceb3879c20ec7dca3f17cee3f82c9182')
    dest=c.user/SLOT
    assert not any(c.user.iterdir()) and dest.resolve()==dest and not dest.exists()
    dest.parent.mkdir(parents=True)
    shutil.copyfile(source,dest)
    with c:
        t=Dealer(c)
        if not prior:
            t.wait(lambda s:s['title'] and not s['cover'],'title',55)
            r=c.action('state','history363')['history363']
            if 'career' in r:store(c.target/'career.json',json.loads(r.pop('career')))
            store(c.target/'summary.json',r)
            print(str({k:([v.get('count'),v.get('net'),v.get('last')] if isinstance(v,dict) else v) for k,v in r.items()}),flush=True)
            assert r['ok'] and r['isolated']
        else:
            board(c,t)
            t.press('经营')
            t.press('分船账')
            rec={}
            def snap(k):
                t.pause(.42)
                a=c.action('state');eco=a['data']['economy']
                assert a['credits']==expected['credits'] and eco['charter']==expected['economy']['charter']
                assert eco['ledger']==expected['economy']['ledger']
                rec[k]={'words':a['words'],'buttons':[b['text'] for b in a['menu'] if b['on']]}
                store(c.target/'page.json',rec)
                print(k,rec[k]['words'][-11:],flush=True)
                t.photo(k)
                return rec[k]['words']
            def cycle(at):
                arrows=[v for v in t.buttons() if v['text']=='›']
                b=arrows[at]
                c.action('click',b['text'],index=b['i']);t.pause(.21)
            snap('newest')
            t.press('最早一趟')
            first=snap('earliest')
            assert '第 70 → 72 班' in first and '买价超过上限' in first
            cycle(1)
            assert '青禾 → 石脊    食品' in snap('farm')
            cycle(0)
            leased=snap('leased')
            assert '短租驳船' in leased and '租船' in leased
            t.press('最早一趟')
            for i in range(3):cycle(-1)
            a=snap('sixteen')
            cycle(-1)
            b=snap('seventeen')
            assert '第 168 → 170 班' in a and '第 171 → 173 班' in b
            t.press('航次账')
            assert '+5,154' in snap('profit')
            # End sampling on the final photo; let queued GPU readbacks settle on the helm.
            from rig import put
            put(c.vm,36,0)
            t.press("航行",1.2)
            assert c.action('state')['data']['economy']['charter']==expected['economy']['charter']
    checkend(c)
    return folder
if __name__=='__main__':run(*sys.argv[1:])
