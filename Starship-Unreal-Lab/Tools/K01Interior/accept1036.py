"""Capture only checksummed facts from an already reviewed candidate; no desktop writes."""
from pathlib import Path
import json,hashlib,sys
lab=Path(__file__).resolve().parents[2]
root=lab/'Automation/Evidence/K01Interior1032'
name=sys.argv[1]
assert name=='H08R3DHab14F'
dest=root/name
def load(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
proof=load(dest/'tour-check.json')
assert proof['zone']==name and len(proof['detail'])==8 and len(proof['doors'])==5
reviews=[]
for suf in ('','-R2','-R3','-R4'):
    ticket='ZG-K01-HAB-H14-1036-REVIEW'+suf
    p=lab/'Automation/WorkRelay/art-reviews'/(ticket+'.json')
    j=load(p)
    assert j['ticket']==ticket and j['answer'] and not j['error']
    reviews.append(dict(ticket=ticket,sha256=sha(p),model=j['model'],at=j['at']))
perf=root/('perf-M02R2-'+name+'-C02')
runs=load(perf/'runs.json')
assert [r['variant'] for r in runs]==['stable','zones']
for r in runs:
    assert len(r['proven'])==17
    assert all(len(samples)==2 and all(row['sampleFrames']==90 for row in samples) for samples in r['raw'].values())
summary=load(perf/'summary.json')
evidence={}
for prefix in ('tour','reach36','doors36'):
    k=prefix+'-M02R2-'+name+'-C02'
    d=root/k/'haven/1080'
    evidence[k]={p.name:sha(p) for p in d.glob('*.json')}
    evidence[k]['mounted']=load(d/'mounted.json')['observed']
assert all(len(c)==13 for c in load(dest/'brace.json').values())
meta=load(dest/'changes.json')
assert meta['modelSHA256']==sha(dest/meta['model'])
for f,digest in load(dest/'cooked.json')['files'].items():assert sha(dest/'pack'/f)==digest
out=dict(isolated=True,desktopInstalled=False,personalSaves=False,model=meta['modelSHA256'],triangleDelta=meta['triangleDelta'],comparisonPairs=26,photos=31,reviews=reviews,results=evidence,performance=summary,performanceEvidence=sha(perf/'runs.json'),contacts='Original supports at the mess table and track plus instrument backpan. This is not a collision-free certification for the entire cabin.')
(dest/'acceptance1036.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print([(k,v['stable']['wallFrameMsMedian'],v['zones']['wallFrameMsMedian']) for k,v in summary.items()])
