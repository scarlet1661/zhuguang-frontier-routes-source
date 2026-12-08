"""Bind existing cabin assets and additive upgrades. Never write Unity or maps."""
import hashlib
import json
import math
from pathlib import Path

lab = Path(__file__).resolve().parents[1]
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
source = read(lab/'SourceData/ship.json')
extra = read(lab/'SourceData/RuntimeCabin/ship.json')
catalog = read(lab/'SourceData/RuntimeCabin/installed-models.json')
manifest = read(lab/'SourceData/import-manifest.json')
assert all(hashlib.sha256((lab.parent/'Starship-Unity-Lab'/a['path']).read_bytes()).hexdigest() == a['sha256'] for a in catalog['sourceAssets'])
nodes = {p['path']: p for p in extra['parts']}
by_source = {p['sourceId']: p for p in extra['parts'] if p['sourceId']}
original = {p['id']: p for p in source['parts']}
roots = {by_source[s]['path']: {'role': key, 'level': i+1} for key, ids in {'hold':['n01956','n02044'], 'insulation':['n02006','n02094'], 'reliability':['n02024','n02112']}.items() for i,s in enumerate(ids)}
for i in range(5): roots[f'MissionFixtures/CargoBerths/Berth{i}'] = {'role':'berth','index':i}
roots[by_source['n01716']['path']] = {'role':'valve'}
roots[by_source['fixture/_MeshInstance3D_81']['path']] = {'role':'spare'}
pivots = [dict(path=path, matrix=nodes[path]['matrix'], **role) for path,role in roots.items()]
for i in range(5):
    root=f'MissionFixtures/CargoBerths/Berth{i}'
    handles=[p for path,p in nodes.items() if path.startswith(root+'/') and path.endswith('/LatchLever')]
    assert len(handles)==4
    parents=[nodes[p['path'].rsplit('/',1)[0]] for p in handles]
    center=sum(p['matrix'][11] for p in parents)/4
    for p in parents:pivots.append(dict(path=p['path'],matrix=p['matrix'],role='handle',index=i,openAngle=-math.copysign(90,p['matrix'][11]-center)))
def owner(path):
    found=[p['path'] for p in pivots if path==p['path'] or path.startswith(p['path']+'/')]
    return max(found,key=len) if found else ''
items=[]
for fresh,records in [(False,[r for k in ['parts','labels','colliders'] for r in manifest[k]]),(True,catalog['models'])]:
    for r in records:
        path=r['sourcePath']; root=owner(path)
        special=r['sourceId'] in ['n02038','n02126']
        if not root and not special:continue
        if fresh: assert not any(i['path']==path and i['kind']==r['kind'] for i in items),'Duplicate original/extra geometry'
        group=max((key for key in roots if path==key or path.startswith(key+'/')),key=len,default='')
        items.append(dict(r,existing=not fresh,path=path,pivot=root,group=group))
lights=[]
for s in ['n00958','n00974','n00990','n01006','n01022','n01261','n01262','n01335','n01362','n01400','n01439','n01572','n01612','n01652','n02177','n02184']:
    p=next(p for p in source['parts'] if p['sourceId']==s)
    lights.append({'source':s,'actor':'light_'+p['id']})
def vec(v):return [v[k] for k in 'xyz']
def point(m,v):return [sum(m[r*4+c]*v[c] for c in range(3))+m[r*4+3] for r in range(3)]
def axis(m,col):return [m[r*4+col] for r in range(3)]
def length(v):return math.sqrt(sum(x*x for x in v))
def unit(v):return [x/length(v) for x in v]
def ue(v):return [v[2],v[0],v[1]]
texts=[]
targets={'n01571':'capacity','fixture/_Label3D_85':'pump','fixture/_Label3D_92':'cold','n02039':'controller0','n02127':'controller1'}
targets.update({f'fixture/_Label3D_{86+i}':f'bay{i}' for i in range(5)})
for fresh,data in [(False,source),(True,extra)]:
    parts={p['id']:p for p in data['parts']}
    for label in data['labels']:
        p=parts[label['id']]; parent=parts.get(p['parent'],p);sid=p['sourceId'] or parent['sourceId']; path=p['path'];role=targets.get(sid)
        if label['text'].startswith('货位状态'):role='overview'
        if label['text']=='空位':
            role=next((f'empty{i}' for i in range(5) if f'/Berth{i}/' in path),role)
        if not role:continue
        # The additional export contains only inactive upgrades/upper receivers.
        if fresh and any(t['key']==role for t in texts):continue
        m=p['matrix'];size=vec(label['boundsSize']);color=label['color']
        texts.append(dict(key=role,path=path,hide=['text_'+label['id']],position=[x*100 for x in ue(point(m,vec(label['boundsCenter'])))],normal=ue([-x for x in unit(axis(m,2))]),up=ue(unit(axis(m,1))),width=size[0]*length(axis(m,0))*100,height=size[1]*length(axis(m,1))*100,color=[color[k] for k in 'rgba'],initial=label['text'],rows=len(label['text'].splitlines()),pivot=owner(path)))
for label in read(lab/'SourceData/cabin-unity-oracle.json')['labels']:
    m=label['matrix'];size=label['size'];path=label['path']
    assert size[0]>0 and size[1]>0
    texts.append(dict(key=label['key'],path=path,hide=[],position=[x*100 for x in ue(point(m,label['center']))],normal=ue([-x for x in unit(axis(m,2))]),up=ue(unit(axis(m,1))),width=size[0]*length(axis(m,0))*100,height=size[1]*length(axis(m,1))*100,color=label['color'],initial=label['text'],rows=1,pivot=''))
assert len(texts)==16,[(t['key'],t['path']) for t in texts]
# Live screens use the exact authored face; the text sits 3 mm in front.
stations={'cargo':(0,1.4,-3.1),'life':(1.5,1.4,3),'equipment':(1.6,1.4,-1),'engineering':(1.05,1.4,-8.35),'pump':(-1.05,1.4,-8.35)}
screens=[('instrument'+str(i),s,None) for i,s in enumerate(['n00088','n00130','n00210'])]
screens += [('terminal_'+key,f'fixture/_Node3D_{21+i*10}/_MeshInstance3D_{24+i*10}',stations[key]) for i,key in enumerate(stations)]
for key,sid,station in screens:
    p=by_source[sid];m=p['matrix'];mesh=read(lab/'SourceData/RuntimeCabin/Meshes'/(p['mesh']+'.json'))
    vertices=[vec(v) for v in mesh['vertices']];lo=[min(v[c] for v in vertices) for c in range(3)];hi=[max(v[c] for v in vertices) for c in range(3)]
    sizes=[(hi[c]-lo[c])*length(axis(m,c)) for c in range(3)];center=point(m,[(lo[c]+hi[c])/2 for c in range(3)])
    thin=min(range(3),key=lambda c:sizes[c]);up=max((c for c in range(3) if c!=thin),key=lambda c:abs(unit(axis(m,c))[1]));wide=next(c for c in range(3) if c not in [thin,up])
    normal=unit(axis(m,thin));direction=[station[c]-center[c] for c in range(3)] if station else [-x for x in unit(axis(m,2))]
    if sum(normal[c]*direction[c] for c in range(3))<0:normal=[-x for x in normal]
    upward=unit(axis(m,up));upward=upward if upward[1]>0 else [-x for x in upward]
    center=[center[c]+normal[c]*(sizes[thin]/2+.003) for c in range(3)]
    # Match the original terminal's static text suppression by local holder.
    holder=p['path'].rsplit('/',1)[0]
    hidden=[r['id'] for r in manifest['labels'] if r['sourcePath'].startswith(holder+'/')]
    texts.append(dict(key=key,path=p['path'],hide=hidden,position=[x*100 for x in ue(center)],normal=ue(normal),up=ue(upward),width=sizes[wide]*90,height=sizes[up]*90,color=[.88,.92,.91,1],initial='',rows=5 if station is None else 9,pivot=''))
out={'schema':1,'sourceAssets':catalog['sourceAssets'],'pivots':pivots,'items':items,'lights':lights,'texts':texts,'hideAlways':[r['id'] for r in manifest['labels']+catalog['models'] if any(r['sourcePath'].startswith(by_source[s]['path']+'/') for s in ['n01997','n02085'])]}
assert len(lights)==16 and len(pivots)==33
path=lab/'SourceData/runtime-cabin-bindings.json'
if path.exists():assert read(path)==out,'Existing cabin binding differs; review before replacing'
else:path.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print(json.dumps({'pivots':len(pivots),'items':len(items),'lights':len(lights),'texts':len(texts)}))
