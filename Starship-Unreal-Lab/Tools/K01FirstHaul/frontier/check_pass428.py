"""Compare two independently rendered traffic actors on a single machine.

Run against the first client's trial.json directory. The local host clock and
UE clock differ by an offset. Both clients use the same high-resolution timer.
The largest interval between measured frames stays visible in the output.
"""
import json, math, bisect, statistics
from pathlib import Path

def rd(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def pass_check(root):
    data=rd(root/'trial.json');log=data["observations"];relay=data["events"]
    assert {v["pilot"]for v in relay}=={"a","b"} and len(set(log["piers"].values()))==2
    real=[[(e['ms']/1000,e['p']) for e in relay if e["pilot"]==k and "p"in e]for k in "ab"]
    def minus(a,b):return [x-y for x,y in zip(a,b)]
    def times(seq):
        t=[r[0]for r in seq]
        assert t==sorted(t) and len(t)>3
        return t
    def span(seq,t):
        i=bisect.bisect_right(seq,(t,[math.inf]))-1
        assert 0<=i<len(seq)
        if seq[i][0]==t:return seq[i][1]
        if i==len(seq)-1:raise ValueError((t,seq[-1]))
        a,x=seq[i];b,y=seq[i+1]
        return [p+(q-p)*(t-a)/(b-a) for p,q in zip(x,y)]
    def closest(s):
        # Continuous closest point on each segment, including the vertical offset.
        def edge(a,b):
            v=minus(b[1],a[1]);u=max(0.,min(1.,-sum(q*m for q,m in zip(a[1],v))/max(1e-9,sum(m*m for m in v))))
            t=a[0]+u*(b[0]-a[0])
            return [math.dist(a[1],[-j*u for j in v]),t]
        return min(edge(a,b)for a,b in zip(s,s[1:]))
    obs=log['rows'];report={}
    clock=[.0005*(v['start']+v['finish'])-v['time427']for row in obs for v in row['views']if 'time427'in v]
    offset=statistics.median(clock)
    for leg in [k for k in ["nose","tail","cross"] if k+"-end" in log["marks"]]:
        rows=[row for row in obs if row["leg"]==leg];assert rows
        start=rows[0]["ms"]/1e3;end=rows[-1]["ms"]/1e3
        valid=[[v for r in rows for v in [r['views'][k]]if v.get('bodies427')==1 and "difference427"in v]for k in range(2)]
        planes=[[(v['time427']+offset,[(-1 if k else 1)*x for x in v['difference427']])for v in side] for k,side in enumerate(valid)]
        cmp=[times(d) for d in planes];when=sorted(set(t for seq in cmp for t in seq if max(q[0]for q in cmp)<=t<=min(q[-1]for q in cmp)))
        gaps=[math.dist(span(planes[0],t),span(planes[1],t))for t in when]
        near=[closest(s)for s in planes]
        real_t=sorted(set(t for seq in real for t,p in seq if start<t<end))
        actual=[(t,minus(span(real[1],t),span(real[0],t)))for t in real_t]
        server=closest(actual)
        speed=[minus(span(s,server[1]+.4),span(s,server[1]-.4)) for s in real]
        angle=math.degrees(math.acos(max(-1.,min(1.,sum(x*y for x,y in zip(*speed))/math.prod(math.hypot(*v)for v in speed)))))
        direction=[]
        for seq in [actual,*planes]:
            t=closest(seq)[1]
            direction.append(minus(span(seq,t+.5),span(seq,t-.5)))
        corr=[sum(a*b for a,b in zip(v,direction[0]))/max(1e-9,math.hypot(*v)*math.hypot(*direction[0]))for v in direction[1:]]
        count=[[sum(v.get("mix427",0)>.999 for v in seq),len(seq)] for seq in valid]
        def r2(x):return round(x,3)
        def visible(v):
            pt=v.get("projection427")
            return bool(pt and 0<=pt[0]<1280 and 0<=pt[1]<720)

        # A projected centre is a direction, not proof of an unoccluded ship.
        # Read the actual images separately; a hidden actor must not be counted.
        cameras=[{
            'inside':sum(not v.get('external') and visible(v) for v in side),
            'outside':sum(v.get('external') is True and visible(v) for v in side),
            'absent':sum(not visible(v) for v in side)
        } for side in valid]
        report[leg]=dict(
            samples=len(rows), commonAndVisible=count, projected=cameras, trueGap=r2(server[0]),
            course=r2(angle), client=[round(x,2) for x,t in near],
            dt=r2(abs(near[0][1]-near[1][1])),offset=[r2(t-server[1]) for x,t in near],
            corr=[r2(x) for x in corr],
            delta=[r2(statistics.median(gaps)),r2(sorted(gaps)[int(.95*len(gaps))]),r2(max(gaps))],
            step=[r2(max(b-a for a,b in zip(s,s[1:]))) for s in cmp],
            bodies=sorted({v.get("bodies427",-1) for row in rows for v in row["views"]}),
            closestAt=[round(t,4) for x,t in near],
            savedFrames={name:round(1000*abs(v['time'][0]-v['time'][1]),1)
                         for name,v in log["photos"].items() if name.startswith(leg+'-')}
        )
    return dict(pair=log["run"],legs=report,observations=len(obs),host=len(relay),clockStdMs=round(statistics.pstdev(clock)*1e3,3),nonOK=[e["kind"]for e in relay if e["code"]!=200][:10])

def verify(root):
    # Sampling is automated, single PC, stock flight controls. A complete run
    # must include the return to the other heading, not just one close pass.
    data=pass_check(root)
    assert not data['nonOK'] and set(data['legs'])=={'nose','tail','cross'},data
    j=rd(root/'paired.json')
    assert j==rd(root/'trial.json')['observations']
    assert j['run']+'a'==root.name
    assert sorted(j['piers'].values()) in ([1,2],[2,3],[1,3])
    for n in 'ab':
        p=root.with_name(j['run']+n)
        f=rd(p/'start.json')
        assert not f["screenCaptured"] and not f["osInput"]
        end=rd(p/'end.json')
        assert end['exit']==0 and end['exception'] is None
        assert end['ack']==end['requested'] and not end['closeTimeout']
        assert len([v for v in rd(p/'events.json') if v.get('value')=='V' and v.get("op")=='key'])==6
    for case,deg in [('nose',180),('tail',0),('cross',90)]:
        result=data['legs'][case]
        assert abs(result['course']-deg)<4, result
        assert result['bodies']==[1] and min(result['corr'])>.97,result
        assert all(v['inside']>0 for v in result['projected']),result
        assert all(row[1]==result['samples'] for row in result['commonAndVisible']),result
        assert all(30<d<220 for d in result['client']),result
    return data

# Specific fixed intervals in the retained pass427-cab7132a log. Reproduce
# the old and new histories at 50 Hz with a constant 60 ms reply. Only the
# accepted report timestamps and positions come from the actual game.
def replay_passing(path,r):
    from test_sight426 import HARNESS,RUN,compile_dump
    import tempfile,struct,bisect,math,json
    src=path.read_text('utf8')
    core=src[src.index('namespace Passage426 {'):src.index('struct FPeer {',src.index('namespace Passage426 {'))].strip()
    hold='Cursor=-1.' in core
    assert 'Passing426.View' in src and 'Other.Push' in src and 'Track Here426' in src
    old=src[src.index('static void Present410('):src.index('static bool Ready(FKit&')]
    d=json.loads((r/'trial.json').read_text('utf8'))
    legs={'nose':(408,418),'tail':(429,440)}
    rx=[[v for v in d['events']if v['pilot']==n and 'p' in v]for n in 'ab']
    times=[[v['ms']/1000. for v in seq]for seq in rx]
    def live(k,t):
        i=bisect.bisect_left(times[k],t); t1,t2=times[k][i-1:i+1];a,b=rx[k][i-1:i+1]
        return [x+(y-x)*((t-t1)/(t2-t1))for x,y in zip(a['p'],b['p'])]
    hz=50
    with tempfile.TemporaryDirectory(prefix='pass-controls-') as td:
        inp=Path(td)/'jitter.txt'
        with inp.open("w",encoding="ascii")as out:
            for name,(lo,hi)in legs.items():
                for k in [0,1]:
                    print("0 0 0 0 0 0",file=out)
                    i=bisect.bisect_left(times[k],lo-2)
                    recent=None
                    for j in range((hi-lo+2)*hz):
                        t=lo-2+j/hz
                        while times[k][i]+.06<=t:
                            x=rx[k][i];stamp=times[k][i]
                            print(1,stamp,*x["p"],0,file=out)
                            if x['age']is not None:
                                peer=stamp-x['age']/1000.
                                m=min(range(len(times[1-k])),key=lambda j:abs(times[1-k][j]-peer))
                                recent=(m,peer)
                                print(2,peer,*rx[1-k][m]["p"],0,file=out)
                            elif not hold or not recent or stamp-recent[1]>.74:
                                print("4 0 0 0 0 0",file=out)
                            else:
                                # Duplicated fix too old for another age stamp. Do not extrapolate.
                                # The trial records no new position from the peer over this period.
                                assert abs(times[1-k][recent[0]]-recent[1])<.012
                                assert bisect.bisect_right(times[1-k],stamp-.01)==recent[0]+1
                            i+=1
                        print(3,t,*live(k,t),1/hz,file=out)
        run=RUN.replace("@input@",inp.as_posix()).replace("if(code==1)","if(code==4)lane.Clear();if(code==1)")
        binary=compile_dump(HARNESS+core+"\n"+old+run,standalone=True)
    seq=struct.iter_unpack('7d',binary)
    res={}
    for name,(lo,hi)in legs.items():
        two=[[next(seq)for j in range((hi-lo+2)*hz)][2*hz:]for k in range(2)]
        diff=sorted(math.dist(a[3:6],[-q for q in b[3:6]])for a,b in zip(*two))
        approach=[min(range(len(s)),key=lambda j:math.hypot(*s[j][3:6]))/hz+lo for s in two]
        sign=1 if name=="nose"else -1
        back=[max([0.]+[(v[5]-w[5])*sign*(1 if k==0 else -1)for v,w in zip(side,side[1:])])for k,side in enumerate(two)]
        res[name]=dict(p50=diff[len(diff)//2],p95=diff[int(len(diff)*.95)],worst=diff[-1],closest=approach,reverse=back)
    return res

if __name__=="__main__":
    import sys
    print(json.dumps(verify(Path(sys.argv[1])),indent=2))
