"""Capture only checksummed facts from an already reviewed candidate; no desktop writes."""
from pathlib import Path
import json,hashlib,sys
lab=Path(__file__).resolve().parents[2]
root=lab/'Automation/Evidence/K01Interior1032'
name=sys.argv[1]
assert name.startswith('H08R3DHab14F18') and name.isalnum()
dest=root/name
def load(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
proof=load(dest/'tour-check.json')
assert proof['zone']==name and len(proof['detail'])==8 and len(proof['doors'])==5
reviews=[]
for suf in dict.fromkeys(('A','B','E','G','H','K',name[-1])):
    ticket='ZG-K01-HAB-1037-'+suf
    p=lab/'Automation/WorkRelay/art-reviews'/(ticket+'.json')
    j=load(p)
    assert j['ticket']==ticket and j['answer'] and not j['error']
    assert len(j['images'])>=3
    if suf==name[-1]:
        assert any(name in path for path in j['images'])
        for img,h in j['images'].items():
            assert sha(lab.parent/img)==h
    reviews.append(dict(ticket=ticket,sha256=sha(p),model=j['model'],at=j['at']))
perf=root/('perf-M02R2-'+name+'-C02')
runs=load(perf/'runs.json')
assert [r['variant'] for r in runs]==['stable','zones']
for r in runs:
    assert len(r['proven'])==17
    assert all(len(samples)==2 and all(row['sampleFrames']==90 for row in samples) for samples in r['raw'].values())
summary=load(perf/'summary.json')
evidence={}
for prefix in ('tour','reach36','doors36','probeside','probe37'):
    k=prefix+'-M02R2-'+name+'-C02'
    d=root/k/'haven/1080'
    evidence[k]={p.name:sha(p) for p in d.glob('*.json')}
    evidence[k]['mounted']=load(d/'mounted.json')['observed']
fit=load(dest/'fit1037.json')
assert not fit['fixedPairs'] and fit['sweeps']==440 and sum(fit['sameViews'].values())==42
assert min(fit['C02MinSeparationCm'].values())>0
cross=load(dest/'inter-zone.json')
assert cross['model']==fit['sha256'] and cross['checked']==fit['parts'] and not cross['contacts']
fit['interZone']=cross
meta=load(dest/'changes.json')
assert meta['modelSHA256']==sha(dest/meta['model'])
if 'textileLibrary' in meta:
    src=dest/'textiles'
    fabrics=meta['textileLibrary']
    assert cross['textileCount']==4
    check=load(src/'check.json')
    assert check['librarySHA256']==fabrics['sha256']==sha(src/'K01-HAB-H18-softgoods.blend')
    assert not check['fails'] and not check['crossings']
    fit['textileLibrary']=fabrics
    fit['textileCheckSHA256']=sha(src/'check.json')
for f,digest in load(dest/'cooked.json')['files'].items():assert sha(dest/'pack'/f)==digest
out=dict(isolated=True,desktopInstalled=False,personalSaves=False,model=meta['modelSHA256'],triangleDelta=meta['triangleDelta'],comparisonPairs=sum(fit['sameViews'].values()),photos=sum(fit['sameViews'].values()),checks=fit,reviews=reviews,results=evidence,performance=summary,performanceEvidence=sha(perf/'runs.json'),contacts='New fittings vs queried hull surfaces and retained parts. C02 travel checked from geometry only. This is not a collision-free certification for the entire cabin.')
(dest/'acceptance1037.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print([(k,v['stable']['wallFrameMsMedian'],v['zones']['wallFrameMsMedian']) for k,v in summary.items()])
