"""Exercise the owner's real route page on the legacy synthetic save. No forced shifts."""
import hashlib,json,re,sys,uuid
from bay_trial306 import Dealer,Cockpit,attach,board

def run(version):
    assert __debug__ and re.fullmatch('crossing[0-9]{3,4}',version)
    folder='limits'+version[8:]+'-'+uuid.uuid4().hex[:6]
    print(folder,flush=True)
    c=Cockpit(version,folder,folder,720,3,timeout=165)
    attach(c)
    report={}
    with c:
        t=Dealer(c)
        board(c,t)
        def snap(tag,photo=True):
            t.pause(.41)
            a=c.action('state')
            d=a['data']['economy']
            b=d['charter']['state']
            acts=[r['text'] for r in a['menu'] if r['on']]
            proof=json.dumps([d["charter"],d["ledger"],a["credits"],d["district"]['shift']],sort_keys=True,ensure_ascii=False).encode()
            print(tag,a['credits'],b['Float'],b['Stop'],acts[-6:],flush=True)
            report[tag]=dict(shift=d['district']['shift'],state=b,paid=d['charter']['paid'],credits=a['credits'],
                buttons=acts,words=a['words'],lines=len(d["ledger"]),stamp=hashlib.sha256(proof).hexdigest())
            (c.target/'limits.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),'utf8')
            if photo:t.photo(tag)
            return report[tag]
        def fold(name):
            acts=[b['text'] for b in t.buttons()]
            matches=[x for x in acts if x.endswith(name)]
            assert len(matches)==1,(name,acts)
            if not matches[0].startswith('−'):t.press(matches[0])
        t.press("经营")
        t.press("跑线")
        t.press("续签",.53)
        t.press("暂停发船",.53)
        base=snap("stopped",False)
        assert base['state']['Stop'] and base['state']['Run']==0
        fold('试算调整')
        a=snap('resume')
        assert a['stamp']==base['stamp']
        fold('资金')
        for i in range(10):
            fold('资金')
            t.press('提取',.24)
        low=snap("short",False)
        assert low["state"]["Float"]==0 and low['credits']==base['credits']+base['state']['Float']
        fold('试算调整')
        paused=snap("paused")
        assert low['stamp']==paused['stamp']
        t.press("继续执行")
        dry=snap("dry",False)
        assert dry['state']['Stop']==0 and dry['state']['Float']==0
        fold('试算调整')
        cash=snap('cash')
        assert cash['stamp']==dry['stamp']
        fold('资金')
        value=snap('topup')
        assert value['stamp']==dry['stamp']
        button=next(s for s in value['buttons'] if s.startswith('补足 '))
        funds=int(button.split()[1])
        t.press(button,.58)
        full=snap('funded')
        assert full['credits']==cash['credits']-funds and full['state']['Float']==funds>0
        assert full["state"]["terms"]==base["state"]["terms"] and full['state']['Serial']==dry['state']['Serial']+1
        assert '周转金缺' not in str(full['words']) and not any(s.startswith('补足 ')for s in full['buttons'])
        assert full['shift']==base['shift'] and all(x['paid']==base['paid'] for x in report.values())
    end=json.loads((c.target/'end.json').read_text('utf8'))
    assert not end['exception'] and end['exit']==0 and end['requested']==end['ack']

if __name__=='__main__':run(sys.argv[1])
