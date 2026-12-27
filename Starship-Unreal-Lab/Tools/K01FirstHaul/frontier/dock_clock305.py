"""Compare the same BR-001 synthetic dock states. Seconds of player wall time.
The departure interlock overlaps useful input. Never infer attention from timing.
"""
from pathlib import Path
import sys,hashlib,json,math,statistics,collections
ROOT=Path(__file__).resolve().parents[3]/'Automation/Evidence/K01FirstHaul/tests'

def load(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def merge(rows,t0,t1):
    result=[]
    for a,b in sorted(rows):
        assert math.isfinite(a) and math.isfinite(b) and b>=a
        a=max(t0,a);b=min(t1,b)
        if b<=a:continue
        if result and result[-1][1]>=a:result[-1][1]=max(b,result[-1][1])
        else:result.append([a,b])
    return result

def total(spans):return sum(y-x for x,y in spans)
def row(folder):
    d=ROOT/folder
    assert d.resolve()==d and d.parent==ROOT
    audit=load(d/'valid.json')
    for k,n in zip(('events','marks','samples','checkpoint'),('events','attempts','samples','origin')):
        assert audit[k]==sha(d/(n+'.json'))
    origin=load(d/'origin.json')
    observed_run=load(d/'start.json')
    end_record=load(d/'end.json')
    observer=load(ROOT.parent/(audit['version']+'-fixture')/'inputs.json')
    assert observed_run['exe']==observer['exe'] and observer['observer']
    assert observer['gameSourceHash']==observed_run['programme']==audit['source']
    assert observed_run['osInput'] is False and observed_run['screenCaptured'] is False
    assert audit['windows']==end_record['normalWindowChecks']>0
    assert end_record['ack']==end_record['requested'] and not end_record['closeTimeout']
    assert end_record['exit']==0 and end_record['exception'] is None
    assert audit['source']==load(ROOT.parent/(audit['version']+'-play')/'inputs.json')['gameSourceHash']
    marks=load(d/'attempts.json');samples=load(d/'samples.json')
    commands=[e for e in load(d/'events.json') if e.get('op') in ('key','down','click')]
    first=next(j for j,x in enumerate(samples)if x['busy'])
    parked=next(j for j in range(first,len(samples)) if not samples[j]['busy'])
    full=samples[first:parked+1]
    start,end=full[0]['time'],full[-1]['time']
    assert not any(s['busy']for s in samples[parked:])
    assert {a['pending'] for a in full}=={0,4,12}
    assert all(a['started'] and not any(a[k]for k in ('cover','title','paused','move','outside','waiting'))for a in full)
    assert all(a['dock']==full[0]['dock'] and a['job']=='BR-001' for a in full)
    phase=origin['trial'];unload=phase=='unload'
    amount=1130 if unload else 0
    assert all(a['credits']==amount and a['sending']==unload for a in full[:-1])
    assert marks['parked']['credits']==amount and not marks['parked']['busy']
    assert marks['parked']['paid']==(['BR-001'] if unload else [])
    assert marks['parked']['stock' if unload else 'slot']==[8,4,0,0,0]
    if unload:
        assert marks['quotes']['busy'] and len([m for m in marks['quotes']['menu']if m.endswith(' CR')])>=2
        assert not marks['quotes']['move']
    else:assert '本星系' in marks['course']['menu'] and marks['course']['busy']
    last=next(x['time'] for x in full if not x['pending'])
    ticks=list(zip(full,full[1:]))
    uncertainty=max(v['time']-a['time'] for a,v in ticks)
    assert 0<uncertainty<1. and all(y['time']>x['time'] for x,y in ticks)
    assert all(y['pending']<=x['pending'] for x,y in ticks)
    for a in full[:-1]:
        settled={12:[0,0],4:[8,0],0:[8,4]}[a['pending']]+[0,0,0]
        assert a['stock' if unload else 'slot']==settled and a['returning']==(a['pending']==0)
    seated=sum(b['time']-a['time'] for a,b in ticks if a['sit'])
    # A departure goal starts at each rejected C. A different intentional
    # action (not a telemetry poll) or a clear ramp ends it. Merge repeats.
    intent=[]
    asked=[e for e in commands if start<=e['time']<end and e['value']=='C']
    assert len(asked)==3 and asked[0]['time']<last<=asked[1]['time']
    for a in asked:
        stop=next((e['time']for e in commands if e['time']>a['time'] and e['value']!='C'),end)
        intent.append((a['time'],min(end,stop)))
    blocked=merge(intent,start,end)
    assert len(blocked)==2
    # The guaranteed opportunity is conservative. Exclude the first unknown
    # frame, seat handovers and all intervals with no observed usable action.
    # Infer continuity only during an unchanged panel/seat state.
    unknown=[(start,marks['start']['time'])]
    if audit['case']=='2':
        exit_at,enter_at=[e['time'] for e in commands if e['value']=='E']
        assert marks['walk']['busy'] and not marks['walk']['sit'] and marks['back']['sit']
        assert math.dist(marks['moved']['at'],marks['walk']['at'])>9
        unknown.extend([(exit_at,marks['walk']['time']),(enter_at,marks['back']['time'])])
    else:assert all(a['sit']for a in full)
    checks=[a for a in marks.values()if a['busy'] and a['sit']]
    options=load(d/'options.json') if (d/'options.json').exists()else []
    if options:
        checks.extend(dict(menu=e['buttons'],time=e['time'])for e in options if e['seat'])
    checks.sort(key=lambda k:k['time'])
    keys={'F1航行','F2靠港','F3作业','航线与船务','本星系','查看航线','预览下一趟'}
    for i,a in enumerate(checks):
        if not set(a['menu'])&keys:
            unknown.append((a['time'],checks[i+1]['time']if i+1<len(checks)else end))
    off=merge(unknown,start,end)
    refused_and_unknown=merge([(max(a,x),min(b,y)) for a,b in blocked for x,y in off
                               if max(a,x)<min(b,y)],start,end)
    observed=max([b-a for a,b in off]or[0.])
    assert observed<=5.,off
    def relative(periods):
        return [[round(a-start,4),round(b-start,4)] for a,b in periods]
    nav=[e['value'] for e in commands if marks['blocked']['time']<e['time']<=marks['work-again']['time']]
    edition=audit['version']
    assert edition in ('crossing301','crossing305')
    assert audit['op']==phase and phase in ('load','unload')
    assert full[0]['dock']==('relay' if unload else 'haven')
    assert marks['start']['pending']==12 and marks['last-cart']['returning']
    assert marks['last-box']['pending']==marks['last-cart']['pending']==0
    assert marks['parked']['busy'] is False
    if unload:
        assert nav[0]=='预览下一趟' and nav[-1]=='看卸货'
        if 'choice' in marks:
            assert marks['choice']['orderKey']=='relief' and marks['choice']['credits']==amount
        quotes=[m for m in marks['quotes']['menu']if m.endswith(' CR')]
        if edition=='crossing305':
            assert 'choice' in marks and all('港' in q or '站' in q for q in quotes)
    else:
        assert len(nav)==(2 if edition=='crossing305' else 4)
        assert nav[0]==('查看航线' if edition=='crossing305' else 'F1航行')
    assert marks['parked']['time']>=end and not marks['parked']['move']
    if unload and audit['case']=='3':
        assert marks['next']['stage']=='available'
        assert marks['signed']['orderKey']=='bulk' and marks['signed']['paid']==['BR-001']
        assert marks['signed']['credits']==amount and marks['signed']['slot']==[0]*5
    else:
        assert marks['launched']['move'] or not marks['launched']['dock']
        assert any(e['time']>=end and e['value']=='C' for e in commands)
    machine=end-start
    return dict(version=edition,case=int(audit['case']),op=phase,trial=d.name,
        inputHash=origin['testHash'],source=origin['sourceHash'],proof=sha(d/'valid.json'),
        menuHash=sha(d/'options.json')if options else None,menuSamples=len(checks),
        machine=machine,afterLast=end-last,seated=seated,walking=machine-seated,
        canAct=machine-total(off),blockedUnion=total(blocked),
        blockedWithoutProvenAlternative=total(refused_and_unknown),
        noAlternativeMax=observed,sampleGap=uncertainty,blockedPeriods=relative(blocked),
        unconfirmed=relative(off),denials=len(asked),routeActions=nav,
        tookNext='signed'in marks,payment=amount)

def report(folders):
    assert __debug__
    assert merge([(-8,2),(1,3),(1,2),(3,4),(5,12),(0,0)],0,7)==[[0,4],[5,7]]
    assert total(merge([(1,3),(1,3),(2,6),(8,9)],0,9))==6
    data=[row(k) for k in folders]
    cases=collections.Counter((r['version'],r['op'],r['case'])for r in data)
    assert cases==collections.Counter((v,o,i)for v in ('crossing301','crossing305')
                   for o in ('load','unload')for i in [1,2,3])
    for op in ('load','unload'):
        assert len({(r['inputHash'],r['source']) for r in data if r['op']==op})==1
    totals={}
    for v in ('crossing301','crossing305'):
        for op in ('load','unload'):
            rows=sorted([r for r in data if r['op']==op and r['version']==v],key=lambda r:r['case'])
            keys=['machine','afterLast','seated','walking','canAct','blockedUnion',
                'blockedWithoutProvenAlternative','noAlternativeMax','sampleGap']
            med={k:round(statistics.median(a[k]for a in rows),3)for k in keys}
            totals[v+'-'+op]=med
            assert rows[1]['walking']>0.1 and abs(rows[0]['walking'])+abs(rows[2]['walking'])<.001
            if op=='unload':assert [r['tookNext'] for r in rows]==[False,False,True]
            print(v,op,med)
    print('longest uncertain',max(a['noAlternativeMax']for a in data))
    return dict(seconds=True,records=data,medians=totals,
        boundaries='Observed first busy frame to first clear. Last-box return is a subset.',
        availability='Evidence estimate using enabled menu or actual movement in unchanged states. Seat transitions and unknowns excluded.',
        blocked='Union from rejected C until another action or ramp clear. Can overlap useful actions. Not a survey of boredom.',
        limitations='Synthetic BR-001. 1 seated, 2 leave/walk/return, 3 route/back or handoff to second contract. Case 1 includes photos; 301 case 1 uses marks only. No other use of screens inferred.')
if __name__=='__main__':
    import uuid
    result=report(sys.argv[1:])
    out=ROOT/('dockclock305-'+uuid.uuid4().hex[:6])
    out.mkdir()
    with (out/'result.json').open('x',encoding='utf8')as f:
        json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(out.name)
