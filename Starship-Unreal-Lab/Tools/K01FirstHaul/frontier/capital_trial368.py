"""Read the same food-line operator record in both a quote and a paid shift archive."""
from bay_trial306 import board,Dealer,Cockpit,OUT,SLOT,load,certified
from origin_play350 import checkend
from isolate import store
import json,sys,uuid,re,shutil

def run(tag,prior=None,kind='example'):
    assert __debug__ and re.fullmatch('crossing[0-9]{3,4}',tag)
    folder=('books' if prior else 'audit')+tag[8:]+'-'+uuid.uuid4().hex[:6]
    print(folder,flush=True)
    c=Cockpit(tag,folder,folder,720,3,timeout=144)
    if prior:
        assert re.fullmatch('audit[0-9]{3,4}-[a-f0-9]{6}',prior)
        source=OUT/'tests'/prior/(kind+'.json')
    else:
        source=OUT/'tests/audit365-dca4f3/preview.json'
        certified(source,'0598ed9c302558bb090c0f58538c7215716b9b5f5fc8a32e42355cb355031e2e')
    assert source.resolve()==source
    expected=json.loads(load(source)['payload'])
    assert kind in ('example','line')
    weak=kind=='line'
    shift=84 if prior and not weak else 68
    assert expected['economy']['district']['shift']==shift and expected['economy']['charter']['state']['Built']==(2 if prior and not weak else 0)
    dest=c.user/SLOT
    assert not any(c.user.iterdir()) and dest.resolve()==dest and not dest.exists()
    dest.parent.mkdir(parents=True)
    shutil.copyfile(source,dest)
    with c:
        t=Dealer(c)
        if not prior:
            t.wait(lambda s:s['title'] and not s['cover'],'title',55)
            r=c.action('state','plant367')['plant367']
            if 'example' in r:store(c.target/'example.json',json.loads(r.pop('example')))
            store(c.target/'summary.json',r)
            print([(z['built'],z['running'],z.get('after'),z.get('forecast'))for z in r.get('variants',[])],flush=True)
            assert r['ok'] and r['isolated']
            w=c.action('state','line368')['line368']
            if 'line' in w:store(c.target/'line.json',json.loads(w.pop('line')))
            store(c.target/'quote.json',w)
            print(w,flush=True)
            assert w['ok'] and w['isolated']
        board(c,t)
        t.press('经营')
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
            return [book[u] for u in ('Built','Float','Net')]+[len(receipt)]
        def select(prefix):
            keys=[v['text'] for v in t.buttons() if v['text'].startswith(prefix)]
            assert len(keys)==1,(prefix,keys)
            t.press(keys[0])
        if weak:
            t.press('仓储')
            select('扩建试算')
            assert snap('risk')==[0,640,0,0]
            assert rec['risk']['book']==expected['economy']['charter']['state']
            select('确认扩建')
            assert snap('empty')==[1,0,-640,1]
        elif prior:
            t.press('仓储')
            select('查看开工')
            assert snap('actual')==[2,2060,-640,0]
            assert rec['actual']['book']==expected['economy']['charter']['state']
            assert not any(u.startswith('确认扩建')for u in rec['actual']['buttons'])
        else:
            t.press('产线')
            assert snap('quote')==[0,2700,0,0]
            assert rec['quote']['book']==expected['economy']['charter']['state']
            t.press('›')
            assert snap('earlier')==[0,2700,0,0]
            t.press('‹')
            select('确认扩建')
            assert snap('built')==[2,2060,-640,1]
            assert not any(u.startswith('确认扩建')for u in rec['built']['buttons'])
            t.press('分船账')
            assert snap('expense')==[2,2060,-640,1]
            t.press('产线')
            select('石脊')
            assert snap('ore')==[2,2060,-640,1]
            assert not any(u.startswith('确认扩建')for u in rec['ore']['buttons'])
        from rig import put
        put(c.vm,36,0)
        t.press("航行",1.2)
        assert c.action('state')['data']['economy']['charter']['state']==rec['empty' if weak else 'actual' if prior else 'built']['book']
    checkend(c)
    return folder
if __name__=='__main__':run(*sys.argv[1:])