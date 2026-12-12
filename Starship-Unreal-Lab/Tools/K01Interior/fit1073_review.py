"""Blind spot and fastener check. Compare actual pixels at the same lens and brightness."""
import json,sys
from materials_drape1063_review import comparison
from accept1038 import root,read,sha,take
old,new=sys.argv[1:]
assert new==old+'72A73D'
dest=root/new
prev=old+'72A'
for rev in [prev,new]:
    d=read(root/rev/'jamb-rays.json')
    assert d['sha256']==sha(root/rev/read(root/rev/'changes.json')['model'])
    for v in d['sides'].values():
        assert sum(v['firstHit'].values())==6348
        assert v['exposedByScreenQuadrant'].get('forward')==323
        assert v['exposedByScreenQuadrant'].get('rear',0)==(605 if rev==prev else 0)
sweep=read(dest/'sweep.json')
assert len(sweep)==5 and sum(x['poses'] for x in sweep.values())==440
assert all(not x['hits'] for x in sweep.values())
report={}
for tag in ('tour20D73','entry72','rail53','lock70rear','chair70'):
    f,views,client,samples=take(tag,new)
    before=read(f/'mounted.json')['before']
    for k,digest in read(dest/'cooked.json')['files'].items():
        assert [x for name,x in before.items() if name.endswith('/'+k)]==[digest]==[sha(dest/'pack'/k)]
    report[tag]=dict(frames=len(views),proof=sha(f/'phase-108.json'))
comparison('entry73','entry72',old,new,[
    ('alcove-up',(0,240,1920,1000),(109,355,1802,880),'入舱抬头 · 看两扇检修盖与长边平齐，门楣的转角延伸到竖边。'),
    ('pocket-port',(238,80,1138,457),(519,203,735,445),'左端 · 从竖衬板向上折回门楣，后面不再露出顶板。'),
    ('pocket-starboard',(783,80,1683,457),(1184,203,1400,445),'右端 · 同一截面反向收口，保留上方可拆的压条。'),
    ('nozzle-near',(0,0,1920,1080),(425,8,1512,1070),'顶棚喷头 · 饰环换成细颗粒铸件，分缝两边分别锁紧，护笼采用钢面。')],'entry72')
comparison('pin73','lock70rear',old[:-3],new,[
   ('aft-throat',(640,343,1456,684),(1022,370,1213,670),'后脚 · 朝内的端头改用止退螺钉，垫片在叉架内侧。'),
   ('forward-throat',(460,340,1276,681),(652,362,851,666),'前脚 · 反向装配，销轴两端均有限位。')],'lock70rear')
comparison('nap73','rail53',old,new,[
    ('rail',(0,48,1920,932),(445,158,1369,916),'擦手巾 · 只在搭杆处和常被抓握处压低绒毛，保留原来的垂坠。'),
    ('bar',(0,197,1920,990),(430,320,1640,829),'靠杆局部 · 比较受压处与背面未摸到的毛圈反光。')],'rail53')
(dest/'checks73.json').write_text(json.dumps(dict(takes=report,client=client,sweep=sweep),indent=1))
print({k:v['frames'] for k,v in report.items()})
