"""T0034. Independent acceptance using the observed, unloaded case meshes and actual text from visible Slate widgets."""
from collections import Counter
from pathlib import Path
import math,json,hashlib,re,sys
ROOT=Path(__file__).resolve().parents[3]/'Automation/Evidence/K01FirstHaul'
CASES=ROOT/'tests'
def read(p):return json.loads(p.read_text('utf8'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def clean(t):return ''.join(t.split())
def words(s):return list(map(clean,s['words']))
def goods(box):
    role,kind=box[4],box[5] if box[4]=='trade' else box[6]
    assert role in ('trade','contract')
    return role,kind
def fact(box):
    (slot,n,code,kind,role,good,content,x,y,z)=box
    assert n==1 and code=='S-1'
    role,k=goods(box)
    if role=='trade':
        assert k=='medicine'
        return ('自营','药品','本港收购')
    return ('委托',{'water':'净水补给','food':'营养食品','medicine':'常温医疗包'}[k],'送往远望站，不能出售')
def entry(view,r):
    # Ray against the actual small case dimensions in ship cm. No cursor inflation, no engine trace.
    a,b,z=view['at']
    x,y,h=r[-3:]
    yaw,pitch=map(math.radians,(view['yaw'],view['pitch']))
    ray=math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch)
    low,high=0.,float('inf')
    for delta,half,scale in zip((x-a,y-b,h+25.-(z+76.)),(25.,27.,25.),ray):
        if abs(scale)<1.e-8:
            if abs(delta)>half:return math.inf
        else:
            u,v=(delta-half)/scale,(delta+half)/scale
            low,high=max(low,min(u,v)),min(high,max(u,v))
    return low if high>=low else math.inf
def total(cases):
    tally=Counter()
    for box in cases:
        who,name,terms=fact(box)
        tally[who,terms,box[0],name]+=box[1]
    return tally
def manifest(cases,page):
    tally=total(cases)
    text=words(page)
    for (who,terms) in set(key[:2] for key in tally):
        matches=[j for j,x in enumerate(text) if x==who and text[j+1:j+2]==[terms]]
        assert len(matches)==1,(who,terms,text)
        j,=matches
        slots={}
        amount=0
        for (w,t,slot,kind),qty in tally.items():
            if w==who and t==terms:
                slots.setdefault(slot,[]).append(f'{kind}{qty}U')
                amount+=qty
        printed=''.join(f'{i:02d}'+'、'.join(names) for i,names in slots.items())
        assert text[j+2:j+4]==[str(amount)+'U',printed],(text[j:j+4],printed)
    return ['%s %s %02d %s %dU'%(*key,val) for key,val in tally.items()]
def take(tag,n,mode):
    assert re.fullmatch('box'+str(n)+'-'+mode+'-[0-9a-f]{6}',tag)
    p=CASES/tag
    assert p.resolve()==p
    a,b,r=map(lambda x:read(p/x),('start.json','end.json','labels.json'))
    assert b['normalWindowChecks']>0 and b['ack']==b['requested'] and b['exit']==0 and not b['exception'] and not b['closeTimeout']
    assert not a['osInput'] and not a['screenCaptured']
    assert a['programme']==r['source']==read(ROOT/f'crossing{n}-play'/'inputs.json')['gameSourceHash']
    assert r['mode']==mode and r['profile']==sha(CASES/'labels441-t0034'/'mixed.json')
    return r['views']
def compare(before,after,n):
    old,new=take(before,439,'views'),take(after,n,'views')
    boxes=new['cases']['cases306']
    assert old['cases']['cases306']==boxes and len(boxes)==24
    assert new['cases']['order']==old['cases']['order']=='relief'
    assert new['cases']['hold']==old['cases']['hold'] and new['cases']['hold']['medicine']['units']==12
    assert total(boxes)==Counter({('自营','本港收购',2,'药品'):4,
        ('自营','本港收购',4,'药品'):8,('委托','送往远望站，不能出售',2,'常温医疗包'):4,
        ('委托','送往远望站，不能出售',1,'净水补给'):4,('委托','送往远望站，不能出售',1,'营养食品'):4})
    views={}
    for k in ('aisle','aft','order','own','fore','clear'):
        a,b=old[k],new[k]
        dd=math.dist(a['at'],b['at'])
        dr=math.hypot((a['yaw']-b['yaw']+180)%360-180,a['pitch']-b['pitch'])
        assert not a['sit'] and not b['sit'] and a['dock']==b['dock']=='haven'
        frame=words(b)
        d,first=min(((entry(b,box),box) for box in boxes),key=lambda k:k[0])
        assert not set(('委托','自营')) & set(words(a)),k
        views[k]=dict(cm=round(dd,2),degrees=round(dr,2),hit=None)
        if k in ('aisle','clear'):
            assert d>160 and not set(frame) & {'委托','自营','本港收购','送往远望站，不能出售'},(k,frame)
        elif k in ('order','own') or d<160:
            assert d<=160 and first[0]==2 and goods(first)[1]=='medicine',(k,first,d)
            label=fact(first)
            assert any(frame[j:j+3]==list(label) for j in range(len(frame))),(k,frame,label)
            assert sum(x in ('委托','自营') for x in frame)==1
            views[k].update(hit=label,distance=round(d,2),position=first[-3:])
    assert views['order']['hit'][0]=='委托' and views['own']['hit'][0]=='自营'
    return dict(before=before,after=after,rows=manifest(boxes,new['manifest']),views=views)
def unpack(panel):
    # The F2 lens adds a one-unit *preview* for the freshly selected buyable item.
    # Associate displayed cargo with independently observed physical meshes only.
    real=panel['cases']
    mounts={r[0]:r for r in panel['slots306']}
    assert panel['slot']==[8,4,0,0,0]
    assert {j:(r[7],r[8],r[2]) for j,r in mounts.items()}=={1:(8,8,0),2:(4,4,0),4:(0,1,1)}
    assert '试装1U' in words(panel) and len(real)==12
    def mesh(bay,n,x,y,z):return (bay,n,round(x,3),round(y,3),round(z,3))
    used={}
    for j,n,dx,dy,dz in real:
        base=mounts[j+1]
        key=mesh(j+1,n,base[4]+100*dx,base[5]+100*dy,base[6]+100*dz)
        assert key not in used
        used[key]=True
    taken,ghosts=[],[]
    for r in panel['cases306']:
        key=mesh(r[0],r[1],*r[-3:])
        if used.pop(key,None):taken.append(r)
        else:ghosts.append(r)
    assert not used and len(taken)==12
    assert len(ghosts)==1 and ghosts[0][:7]==[4,1,'S-1','medical','trade','medicine','']
    assert all(row[4]=='contract' for row in taken)
    return taken
def check_sale(after,n):
    t=take(after,n,'sale')
    available,limited,posted,retained,end=[t[k] for k in ('available','limited','posted','retained','owned-none')]
    assert available['hold']['medicine']['units']==12 and limited['credits']==available['credits']
    assert '12U' in words(limited) and '+' not in limited['menu']
    assert posted['pending']==12 and posted['credits']>limited['credits']
    assert end['credits']==retained['credits']==posted['credits']
    assert end['hold']['medicine']['units']==posted['hold']['medicine']['units']==0
    assert not any(x.startswith(('卖出','确认卖出')) for x in end['menu'])
    kept=[x for x in available['cases306'] if x[4]=='contract']
    assert retained['cases']==end['cases'] and not retained['pending'] and not retained['busy']
    real=unpack(end)
    # Removal restacks the four remaining cases into one low layer. Match bay + goods + owner,
    # and verify the real positions against the new plan rather than the former 8-case stack.
    assert total(real)==total(kept) and len(kept)==12 and all(x[-1]<49 for x in real if x[0]==2)
    assert all(w in words(t['leaving'])for w in ('等待卸货','送往远望站，不能出售'))
    assert '自营' not in words(retained) and '等待卸货' not in words(retained)
    assert limited['credits']==2218 and posted['credits']==4164
    return dict(tag=after,own=12,kept=manifest(real,retained),creditOnce=posted['credits']-limited['credits'],previewOnly=1)
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Require assertions')
    n,before,after,sale=sys.argv[1:]
    print(json.dumps(dict(inspection=compare(before,after,int(n)),sale=check_sale(sale,int(n))),ensure_ascii=False))
