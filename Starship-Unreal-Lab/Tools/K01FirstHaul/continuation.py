"""Verify the route across the two launches and prepare a spoiler-only board."""
from haul_prints import OUT,load,store,digest,read,plates,FRAME
from edition import clean_name
import json,sys

def run(first,second):
    x,a,b=read(first)
    y,c,d=read(second)
    assert x['programme']==y['programme'] and x['mounts']==y['mounts']
    assert not x['existing'] and y['existing']
    origin=OUT/'profiles'/first/'Saved/WayfarerRuntime/campaign-unreal.json'
    finish=OUT/'profiles'/second/'Saved/WayfarerRuntime/campaign-unreal.json'
    f,g=[json.loads(load(p)['payload']) for p in [origin,finish]]
    assert f['credits']==1130 and g['credits']==2999
    ledger=lambda v:[t for t in v['economy']['ledger'] if t['kind'] in ('buy','contract','sell')]
    assert ledger(f)==ledger(g)[:1]
    budget=[(t['kind'],t['delta']) for t in ledger(g)]
    assert budget==[('contract',1130),('buy',-186),('contract',1630),('sell',425)]
    assert ledger(g)[3]['profit']==239 and ledger(g)[1]['qty']==ledger(g)[3]['qty']==4
    assert ledger(g)[1]['good']==ledger(g)[3]['good']=='ore' and g['loaded']==0
    cases=load(OUT/'tests'/second/'order.json')
    def verify(k,credit,slots,warehouse):
        row=cases[k]
        assert (row['credits'],row['slot'],sum(row['stock']))==(credit,slots,warehouse),row
        z,=[event for event in c if event['photo']==k]
        assert z['hash']==digest(OUT/'tests'/second/(k+'.png'))
        return second+'/'+k
    offer=verify('four-left',1130,[0]*5,0)
    aboard=verify('port',944,[8,8,0,8,0],0)
    home=verify('home',2574,[0,0,0,4,0],20)
    empty=verify('both-paid',2999,[0]*5,4)
    root=OUT/'review/red-kestrel'
    result=plates(root,'再飞一趟的理由','隔离实拍   /   首单结算档续玩 · 右栏为本次作业',[
        ((offer,'远望站   ·   挑选回程单','20 U 工程物资能留下 4 U 空位。这里的 239 CR 仍是估价。'),
         (aboard,'同一单   ·   满舱出发','自费 186 CR 带上矿料。作业页列着两种货，合计 24 U。'),FRAME,
         [(318,764,1166,1015),(1227,256,1887,614)]),
        ((home,'启明港   ·   委托已交付','收了 1,630 CR 运费，左舷还留着自己的 4 U 矿料。'),
         (empty,'同一港   ·   另行售出','矿料另收 425 CR，扣掉进价净赚 239 CR，舱内清空。'),FRAME,
         [(361,172,1195,536),(1242,495,1892,727)])
    ],'08-回程')
    store(root/'continuation.json',dict(source=x['programme'],campaign=digest(origin),continued=digest(finish),
        transactions=budget,receipt=result))
    print(budget,'balance',g['credits'])

if __name__=='__main__':
    if not __debug__:raise ValueError('checks mandatory')
    run(*[clean_name(s)for s in sys.argv[1:]])
