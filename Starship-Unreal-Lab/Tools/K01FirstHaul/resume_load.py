"""Resume from an interrupted loading job. No editing of saved positions or cargo."""
from exceptions import *

def pickup(t):
    c=t.c
    meta=json.loads(load(saved(c))['handling'])
    print('loading checkpoint', meta,flush=True)
    s=open_save(t)
    assert s['dock']=='haven' and not s['credits'] and s['stage']=='rendezvous'
    assert s['busy'] and not s['sending'] and s['pending']==meta['left']
    assert sum(s['slot'])+s['pending']==12
    if s['waiting']:
        assert not s['sit']
        t.walk(-613,16,-13)
    t.wait(lambda a:not a['waiting'],'yield')
    t.wait(lambda a:a['pending']==4,'second job',25)
    t.mark('resumed-load')
    t.wait(lambda a:not a['busy'],'all secured',45)
    q=t.mark('onboard')
    assert q['slot']==t.volume and not q['pending'] and q['credits']==0
    assert payload(c)['loaded']*4==12  # stored cargo lots, 4 U per lot
    assert not any(row['kind']=='contract' for row in payload(c)['economy']['ledger'])

if __name__=='__main__':
    v,n,profile=sys.argv[1:4]
    with Cockpit(v,n,profile,720,5) as c:pickup(Pilot(c))
