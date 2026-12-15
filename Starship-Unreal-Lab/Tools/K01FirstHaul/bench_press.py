"""Cook the service wall from AH34 and the original outboard M02R2 stringers.

Author meshes are immutable. Rebuilt fronts share the ship origin, the stock
finish library and a single 1:1 GLB with the look-dev viewer and the cook.
"""
from collections import defaultdict
from pathlib import Path
import hashlib,json,sys
import numpy as np
from bench_folds import form
from boarding_press import g, mesh, upright
from kiln import HERE,OUT,digest,issue,load
HOUSE=HERE.parents[2]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1'
KIT=HOUSE/'candidate-firsthaul-afterhouse-34'
LOT=HOUSE/'candidate-firsthaul-afterhouse-33'
LEGACY=OUT.parent/'K01AftBay/M02R2'
SPEC=OUT.parent/'K01Interior1032/M02R2/spec.json'
BASE=OUT/'bench34-input'
ROOT='FirstHaulBench'
NAMES={'aft bulkhead port':'SM_BenchPort','aft bulkhead starboard':'SM_BenchStarboard','tool board starboard':'SM_BenchTask'}
def inputs():
    sha=digest(KIT/'SHA256SUMS.txt')
    assert sha=='a6828c16fe8776009b3316787ef181b135139eaf52593840797aede59d347778'
    files=dict(v.split('  ')[::-1] for v in (KIT/'SHA256SUMS.txt').read_text('utf8').splitlines() if v)
    assert all((KIT/f).resolve().is_relative_to(KIT.resolve()) and digest(KIT/f)==sig for f,sig in files.items())
    base=load(LEGACY/'changes-m02r2.json')
    assert base['modelSHA256']=='9958a6f986c1b64450cde3b780775cf0f2cca712f4f4be00166169529377d897'
    return {'authored':sha,'mill':digest(LOT/'source/survey.py'),'stock':base['modelSHA256'],
        'stockList':digest(LEGACY/'changes-m02r2.json'),'finishes':digest(SPEC),
        **{n:digest(HERE/n)for n in ('bench_press.py','bench_folds.py','bench_mill.py','bench_gear.py','boarding_press.py','lookout.py','kiln.py','locks_import.py')}}

def parts():
    if digest(LEGACY/'K01-AFT-M02R2.blend')!=inputs()['stock']:raise ValueError('M02R2 changed')
    relations=load(KIT/'build/relations.json')
    omit=relations['replacedOriginals']
    manifest=load(LEGACY/'changes-m02r2.json')['changes']
    keep={v['object']:v for v in manifest if v['zone'] in NAMES}
    original=np.load(BASE/'bay.npz',allow_pickle=False)
    parent=json.loads(str(original['names']))
    owner=original['owner'];positions=original['tris']
    groups=defaultdict(list);retired=set();base=set();present=set()
    for i,record in enumerate(parent):
        key=record['object'];tag=key.split(' | ')[0]
        if tag in omit['base']+omit['signs']:base.add(tag)
        if key not in keep:continue
        row=keep[key];zone=row['zone'];present.add(key)
        if key.startswith(tuple(omit['m01_m02_prefix'])):
            retired.add(key)
            continue
        t=positions[owner==i]
        assert len(t)==row['triangles'] and record['mats']==[row['finish']],key
        for q,side in ((t.min((0,1)),'boundsMin'),(t.max((0,1)),'boundsMax')):
            expected=np.array(row[side],float)
            if 'fastener' in key and len(t)==20:
                # The author nominal bounds use the circumscribed diameter.
                # An X-axis hex head has two flats at R*cos(30) along Z.
                z=(row['boundsMin'][2]+row['boundsMax'][2])/2
                expected[2]=z+(expected[2]-z)*np.cos(np.pi/6)
            assert np.allclose(q,expected,atol=.01),key
        groups[zone].append((key,row['finish'],t))
    assert present==set(keep) and len(keep)==128 and len(retired)==62 and len(base)==39
    assert not groups['tool board starboard']
    kit=np.load(KIT/'build/afterhouse34.npz',allow_pickle=False)
    points,first=kit['tris'],kit['first']
    assert len(kit['names'])==195 and len(points)==11060
    fittings={}
    for i,(name,mat)in enumerate(zip(kit['names'],kit['finish'],strict=True)):
        name,mat=str(name),str(mat)
        t=points[first[i]:first[i+1]].copy()
        # Lift only the cases' lower rolled edge. Do not raise the lid through
        # its retainer. Preserve the bevel without scaling the rest of the case.
        if name.split(' | ')[-1] in ('spares case 01','spares case 02'):
            assert np.allclose(np.unique(t[:,:,2]),[124,124.8,145.2,146])
            z=t[:,:,2];z[z<125.]+=.4
            assert np.allclose(np.unique(z),[124.4,125.2,145.2,146])
        t=form(name.split(' | ')[-1],t.astype(np.float64))
        fittings[name.split(' | ')[-1]]=t
        groups['tool board starboard'].append((name,mat,t))
    for k in ('01','02'):
        assert fittings['spares case '+k][:,:,2].min()==fittings['rack shelf 01'][:,:,2].max()
    assert set(groups)==set(NAMES)
    return groups,sorted(base),sorted(retired)

def palette():
    table=load(SPEC)['materials']
    lookup={k[2:-8]:v+'.'+v.split('/')[-1] for k,v in table.items()}
    lookup['afterhouse_lamp']='/Game/K01HabitatNative/MI_Frost1037.MI_Frost1037'
    return lookup
def packet():
    groups,retire,thin=parts()
    from bench_mill import machine
    from bench_gear import service
    groups=service(machine(groups))
    family=load(BASE/'objects.json')['materials']
    slots=sorted({mat for items in groups.values() for _,mat,_ in items})
    paths=palette()
    def finish(mat):
        lit=mat=='afterhouse_lamp'
        paint=[1.,.95,.84,1.] if lit else family[mat][:3]+[1.]
        alloy=mat in ('mat_0238','mat_0012','mat_0003','mat_0081','mat_0233')
        pbr=dict(baseColorFactor=paint,metallicFactor=.8 if alloy else .08,
                 roughnessFactor=.32 if alloy else (.76 if mat=='mat_0027' else .51))
        return dict(name=mat,pbrMetallicRoughness=pbr,emissiveFactor=paint[:3] if lit else [0,0,0],extras=dict(stock=paths[mat]))
    out=g.File([finish(s)for s in slots])
    assets={};catalog={}
    for zone,asset in NAMES.items():
        items=groups[zone];merged=defaultdict(list)
        raw=np.concatenate([p for _k,_m,p in items])
        for key,mat,p in items:
            if zone=='tool board starboard':
                t,shells,flat,paired=upright(p.astype(np.float64))
                assert not flat and not paired and shells>0,key
            else:t=p.astype(np.float64)
            # Faces of two objects in contact must never share smoothed normals.
            v,idx=mesh(t)
            assert np.isfinite(v).all(),key
            catalog[key]=[asset,mat,sum(len(q)//3 for q in merged[mat]),len(t)]
            merged[mat].append(v)
        sections=[]
        for s,pieces in sorted(merged.items()):
            v=np.vstack(pieces)
            sections.append((slots.index(s),v,np.arange(len(v),dtype=np.uint32)))
        out.attach(asset,mesh=out.mesh(asset,sections))
        assets[asset]=dict(bounds=[raw.min((0,1)).tolist(),raw.max((0,1)).tolist()],materials=sorted(merged),triangles=len(raw))
    assert len(catalog)==297 and sum(k.startswith('HAUL | controls |') for k in catalog)==28
    return out.bytes(),assets,dict(catalog=catalog,retire=retire,remove=thin,materials={s:paths[s]for s in slots})

def validated_sheet(current):
    # Original signed run (147) remains usable, independent of the new cook.
    sheet=load(OUT/('wall-fitted.json' if current==2 else 'wall-service.json' if current else 'wall-current.json'))
    assert sheet['key']=='workwall-'+sheet['glb'][:12]
    index=OUT/sheet['key']/'receipt.json'
    receipt=load(index)
    if current==1:
        assert digest(index)=='505a3a0cd820a3eb986bc63e7f08375a572cd0f680171450a2904d9da941654c'
        previous=inputs()
        previous['bench_press.py']='63d617bff100f8a0ccbb72359adafd22412883a058471688ff054ffccc2f0558'
        previous['bench_gear.py']='df38d418265a873712451217214599d315034c947a6f73c69d4da756f2cdeab1'
        assert receipt['inputs']==previous and len(receipt['catalog'])==297
    elif current==2:
        assert receipt['inputs']==inputs() and len(receipt['catalog'])==297
    else:
        assert digest(index)=='4acf24a91daab35403b97411c3421e87de0e465972a53525f3688a510f270ea3'
        assert len(receipt['catalog'])==290
        previous=inputs()
        previous.pop('bench_gear.py')
        previous['bench_press.py']='689f4de3f9d8457837c2b4cc8b5189eef39b90b974d6b3f8c432b7d1f93f25d3'
        assert receipt['inputs']==previous
    assert receipt['glb']==sheet['glb'] and receipt['assets']==sheet['assets']
    return sheet

def cook():
    before=inputs()
    data,plan,details=packet()
    sha=hashlib.sha256(data).hexdigest()
    mark='workwall-'+sha[:12]
    def setup(host):
        (host/'wharf.glb').write_bytes(data)
        (host/'wharf.json').write_text(g.js(plan),'utf8')
        task=host/'wall_import.py'
        s=(HERE/'locks_import.py').read_text('utf-8')
        assert s.count('/Game/FirstHaulLocks')==1
        task.write_text(s.replace('/Game/FirstHaulLocks','/Game/'+ROOT),'utf8')
        return task
    assert before==inputs()
    issue(mark,974,ROOT,'FIRST_HAUL_LOCKS',inputs,setup,tuple(plan),dict(assets=plan,glb=sha,**details))
    receipt=load(OUT/mark/'receipt.json')
    assert receipt['inputs']==before and receipt['glb']==sha and receipt['assets']==plan
    view=OUT/mark/'wall.glb'
    if not view.exists():view.write_bytes(data)
    assert digest(view)==sha
    g.write(OUT/'wall-fitted.json',g.js(dict(key=mark,glb=sha,assets=plan)))
    print(mark,len(plan),sum(x['triangles']for x in plan.values()))
if __name__=='__main__':
    if sys.argv[1:]==['cook']:cook()
    elif sys.argv[1:]==['preview']:
        data,plan,_=packet()
        sha=hashlib.sha256(data).hexdigest()
        key='wall-test-'+sha[:12]
        p=OUT/key
        p.mkdir(exist_ok=True)
        (p/'wall.glb').write_bytes(data)
        g.write(OUT/'wall-study.json',g.js(dict(key=key,glb=sha,assets=plan)))
        print(key)
    else:print(packet()[1])
