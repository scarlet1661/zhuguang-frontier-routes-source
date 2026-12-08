"""CPU admission for a new layout; no render, gameplay, or author-package writes."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

L=Path(__file__).resolve().parents[2]
E=L/'Automation/Evidence/Environment571'
CONTRACT=L/'Docs/ArtContracts/ART-WORLD-14-belt-environment-main571.json'


def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,message):
    if not ok:raise ValueError(message)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def vec(x):return isinstance(x,list) and len(x)==3 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in x)


def sources():
    refs=read(E/'references.json');native=L/'Automation/Evidence/Rock568/native-main/reload.json'
    table={p['asset']:p for p in read(native)['parts']}
    out={}
    for a in refs['assets']:
        for kind in ('native','source'):require(sha(Path(a[kind]['path']))==a[kind]['sha256'],'source identity changed: '+a['id'])
        n=table[a['nativeAsset']]
        out[a['nativeAsset']]=dict(a,vertices=[v for s in n['sections'] for v in s['vertices']])
    return out,native


def bounds(row,asset):
    # Runtime's source import correction occurs once before the authored basis.
    axes=[row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')]
    points=[]
    for x,y,z in asset['vertices']:
        p=[-y,x,z]
        points.append([row['locationUeCm'][j]+row['scale']*sum(axes[k][j]*p[k] for k in range(3)) for j in range(3)])
    return [[min(v[j] for v in points) for j in range(3)],[max(v[j] for v in points) for j in range(3)]]


def review(data,assets):
    contract=read(CONTRACT);budget=contract['main']['budget'];rows=data.get('instances',[])
    require(data.get('frame')=='site-local-ue-cm' and data.get('site')=='belt_mine','layout coordinate frame/site missing')
    require(0<len(rows)<=budget['newInstancesMax'],'new-instance budget')
    ids=set();total=0;results=[]
    for row in rows:
        name=row.get('id');require(isinstance(name,str) and name and name not in ids,'missing/duplicate instance id');ids.add(name)
        require(row.get('asset') in assets,'asset outside approved four-rock set');asset=assets[row['asset']]
        require(row.get('sourceSHA')==asset['source']['sha256'],'wrong source SHA')
        require(all(vec(row.get(k)) for k in ('locationUeCm','xAxisUe','yAxisUe','zAxisUe')),'invalid position/basis')
        x,y,z=[row[k] for k in ('xAxisUe','yAxisUe','zAxisUe')]
        require(all(abs(dot(v,v)-1)<1e-5 for v in (x,y,z)) and max(abs(cross(x,y)[j]-z[j]) for j in range(3))<1e-5,'basis is not orthonormal/right handed')
        scale=row.get('scale');require(isinstance(scale,(int,float)) and math.isfinite(scale) and .15<=scale<=5,'uniform scale outside contract')
        layer=row.get('layer');require(layer in ('middle','far'),'layer must be middle/far')
        radius=math.sqrt(dot(row['locationUeCm'],row['locationUeCm']))/100
        lo,hi=contract['main']['rangesMetres'][layer];require(lo<=radius<=hi,'distance outside layer range (check cm/metres)')
        require(row.get('proximity') in ('approachable','background'),'proximity policy missing')
        measured=bounds(row,asset);reported=row.get('boundsUeCm')
        require(isinstance(reported,list) and len(reported)==2 and all(vec(v) for v in reported),'missing bounds')
        require(max(abs(measured[i][j]-reported[i][j]) for i in range(2) for j in range(3))<=.5,'bounds do not match native vertices / one import-axis correction')
        a,b=measured
        # AABB lower bound: if this clears the 300m axial cylinder, every
        # triangle clears it. Overlap is not proof of intersection; require a
        # specific triangle-level result rather than silently admitting it.
        dy=0 if a[1]<=0<=b[1] else min(abs(a[1]),abs(b[1]))
        dz=0 if a[2]<=0<=b[2] else min(abs(a[2]),abs(b[2]))
        if b[0]>=-5000000 and a[0]<=5000000:
            require(math.hypot(dy,dz)>30000,'cannot prove transit buffer clear from bounds; move or supply exact triangle clearance')
        for old in read(E/'existing-scene.json')['pieces']:
            c,d=old['boundsUeCm']
            overlap=all(b[j]>c[j] and a[j]<d[j] for j in range(3))
            require(not overlap,'possible overlap with original '+old['id']+'; needs exact geometry decision')
        total+=asset['triangles'];results.append(dict(id=name,boundsUeCm=measured,triangles=asset['triangles']))
    require(total<=budget['visibleLOD0TrianglesMax'],'visible LOD0 triangle budget')
    return dict(passed=True,scope='CPU identities, transforms, budgets and conservative spatial clearance only',
                instances=len(rows),triangles=total,rows=results,unrealVerified=False,gpuVerified=False,installed=False,
                pending=['normal-view occlusion and appearance','reachable geometry collider decision','native instance axes','LOD/culling/context transitions and frame times'])


def self_check():
    assets,native=sources();a=next(v for v in assets.values() if v['id']=='Boulder')
    row=dict(id='probe',asset=a['nativeAsset'],sourceSHA=a['source']['sha256'],locationUeCm=[0,60000,0],
             xAxisUe=[1,0,0],yAxisUe=[0,1,0],zAxisUe=[0,0,1],scale=1,layer='middle',proximity='approachable')
    row['boundsUeCm']=bounds(row,a)
    fixture=dict(frame='site-local-ue-cm',site='belt_mine',instances=[row])
    require(review(fixture,assets)['passed'],'clear-side fixture rejected')
    cases=[]
    for label,change in (
        ('positive-X 5km route obstruction',lambda r:r.update(locationUeCm=[500000,0,0],layer='far')),
        ('metres accidentally submitted as cm',lambda r:r.update(locationUeCm=[0,600,0])),
        ('source version mismatch',lambda r:r.update(sourceSHA='0'*64)),
        ('mirrored basis',lambda r:r.update(zAxisUe=[0,0,-1]))):
        bad=copy.deepcopy(fixture);change(bad['instances'][0]);bad['instances'][0]['boundsUeCm']=bounds(bad['instances'][0],a)
        try:review(bad,assets)
        except ValueError as error:cases.append(dict(case=label,rejected=True,reason=str(error)))
        else:raise AssertionError('Unsafe fixture admitted: '+label)
    result=dict(passed=True,authorCandidateReviewed=False,positive='synthetic off-axis source-rock instance',negative=cases,
                nativeSource=dict(path=str(native),sha256=sha(native)),contractSHA=sha(CONTRACT),personalSaveAccessed=False)
    (E/'layout-reader-check.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print('Layout reader: clear-side fixture admitted; route/unit/SHA/mirrored-basis probes rejected. No author candidate tested.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--self-check',action='store_true');p.add_argument('--layout',type=Path);p.add_argument('--report',type=Path);o=p.parse_args()
    if o.self_check:self_check()
    else:
        require(o.layout is not None,'--layout required')
        if o.report:
            allowed=E.resolve();target=o.report.resolve()
            require(target.is_relative_to(allowed),'reports belong under Environment571, never the author package')
            require(not target.exists(),'do not replace previous report')
        assets,native=sources();r=review(read(o.layout),assets);r.update(inputSHA=sha(o.layout),contractSHA=sha(CONTRACT),nativeSourceSHA=sha(native))
        if o.report:o.report.write_bytes((json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode())
        print(json.dumps(r,ensure_ascii=False))
