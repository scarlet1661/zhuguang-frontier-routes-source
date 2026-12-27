"""Reconstruct a real expired warehouse from a certified pilot and exercise the regular F2 buttons."""
from bay_trial306 import board,Dealer,Cockpit,OUT,SLOT,load,certified
from origin_play350 import checkend
from isolate import store
import json,sys,uuid,re,shutil

def run(tag,prior=None,stock="room"):
    assert stock in ("room","full","preview")
    closed=stock=="full"
    before=stock=="preview"
    shift=68 if before else 84 if closed else 85
    assert __debug__ and re.fullmatch('crossing[0-9]{3,4}',tag)
    folder=('books' if prior else 'audit')+tag[8:]+'-'+uuid.uuid4().hex[:6]
    print(folder,flush=True)
    c=Cockpit(tag,folder,folder,720,3 if prior else 0,timeout=144)
    if prior:
        assert re.fullmatch('audit[0-9]{3,4}-[a-f0-9]{6}',prior)
        source=OUT/'tests'/prior/(stock+'.json')
        assert source.resolve()==source
        expected=json.loads(load(source)['payload'])
        assert expected['economy']['district']['shift']==shift and expected['economy']['charter']['state']['Stored']==(0 if before else 8)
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
            if int(tag[8:])>=365:
                preview=c.action('state','quote365')['lease364']
                if 'preview' in preview:store(c.target/'preview.json',json.loads(preview.pop('preview')))
                store(c.target/'forecast.json',preview)
                assert preview['ok'] and preview['isolated']
            r=c.action('state','lease364')['lease364']
            for key in ('full','room','settled'):
                if key in r:store(c.target/(key+'.json'),json.loads(r.pop(key)))
            store(c.target/'summary.json',r)
            print(str(r)[-544:],flush=True)
            assert r['ok'] and r['isolated'] and r['atomic'] and r['preflight']
        else:
            board(c,t)
            t.press('经营')
            t.press('仓储')
            rec={}
            def snap(k):
                t.pause(.46)
                a=c.action('state');eco=a['data']['economy']
                receipt=eco['ledger'][len(expected['economy']['ledger']):]
                book=eco['charter']['state']
                rec[k]=dict(words=a['words'],buttons=[b['text'] for b in a['menu'] if b['on']],
                            book=book,receipts=receipt,wallet=a['credits'],shift=eco['district']['shift'])
                store(c.target/'page.json',rec)
                print(k,rec[k]['words'][-11:],flush=True)
                t.photo(k)
                assert a['credits']==expected['credits'] and eco['district']['shift']==shift
                assert eco['ledger'][:len(expected['economy']['ledger'])]==expected['economy']['ledger']
                return [book[u] for u in ('Stored','Basis','Float','End')]+[len(receipt)]
            def select(prefix):
                keys=[v['text'] for v in t.buttons() if v['text'].startswith(prefix)]
                assert len(keys)==1,(prefix,keys)
                t.press(keys[0])
            if before:
                assert snap('preview')==[0,0,2700,0,0]
                words=rec['preview']['words']
                assert any('本班最多备 8 U' in w for w in words) and any('货款 262 CR'in w for w in words)
                assert any('停航留仓' in w for w in words)
                assert rec['preview']['book']==expected['economy']['charter']['state']
                select('租仓')
                assert snap('rented')==[0,0,2682,76,1]
            elif closed:
                assert snap('full')==[8,262,0,76,0]
                note=rec['full']
                assert any('满仓' in w for w in note['words']) and any('1 班后可卖 1 U' in w for w in note['words'])
                assert not any(u.startswith(('卖 ','清仓','续租','备货')) for u in note['buttons'])
            else:
                assert snap('before')==[8,262,0,76,0]
                select('卖 1 U')
                assert snap('after')==[7,230,24,76,1]
                t.press('分船账')
                assert snap('ledger')==[7,230,24,76,1]
                t.press('仓储')
                select('续租')
                assert snap('renewed')==[7,230,6,93,2]
            from rig import put
            put(c.vm,36,0)
            t.press("航行",1.2)
            assert c.action('state')['data']['economy']['charter']['state']==rec['rented' if before else 'full' if closed else 'renewed']['book']
    checkend(c)
    return folder
if __name__=='__main__':run(*sys.argv[1:])