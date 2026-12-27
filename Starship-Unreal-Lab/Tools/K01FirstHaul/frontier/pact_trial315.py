"""Check the warehouse fit at 720p; no district clock manipulation, no player saves."""
import re,sys,json,uuid
from bay_trial306 import Dealer,Cockpit,attach,board

def run(version):
    assert re.fullmatch('crossing[0-9]{3,4}',version)
    folder='pact'+version[8:]+'-'+uuid.uuid4().hex[:6]
    print(folder,flush=True)
    c=Cockpit(version,folder,folder,720,3,timeout=124)
    attach(c)
    report={}
    with c:
        t=Dealer(c)
        board(c,t)
        def snap(tag):
            t.pause(.45)
            a=c.action('state')
            d=a['data']['economy']
            b=d['charter']['state']
            acts=[r['text'] for r in a['menu'] if r['on']]
            print(tag,d['district']['shift'],b['Expiry'],b['Run'],b['Pledged'],acts[-12:],flush=True)
            report[tag]=dict(shift=d['district']['shift'],state=b,paid=d['charter']['paid'],credits=a['credits'],buttons=acts,visible=a['words'])
            (c.target/'pact.json').write_text(json.dumps(report,ensure_ascii=False,indent=1),'utf8')
            t.photo(tag)
            return b
        t.press('经营')
        t.press('仓储')
        old=snap('closed')
        assert old['Served']==3 and old['Shipped']==12 and old['terms']['Units']==2 and old['Run']==6
        t.press('跑线')
        t.press('续签',.55)
        t.press('仓储')
        second=snap('renew')
        assert second['Run']==0 and second['Serial']==old['Serial']+1
        if not any(b.startswith('锁价 3 趟') for b in report['renew']['buttons']):
            raise RuntimeError('Check the real receiving stock or terms of the 92nd shift')
        t.press('锁价 3 趟',.55)
        locked=snap('signed')
        assert locked['Pledged']==6 and locked['Expiry']==report['renew']['shift']+12
        assert not locked['Served'] and locked['Run']==0 and locked['Serial']==second['Serial']+1
        t.press('暂停发船')
        b=snap('suspended')
        assert b['Stop']==1 and b['Pledged']==6 and b['Expiry']==locked['Expiry']
        assert all(r['credits']==4647 and r['paid']==report['closed']['paid'] for r in report.values())

if __name__=='__main__':run(sys.argv[1])
