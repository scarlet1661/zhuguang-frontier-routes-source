"""Verify isolated Shipping photographs against the H08R3D tour and mounted checksums."""
import json,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Interior1032'
zone=sys.argv[1]
assert zone.startswith('H08R3DHab14')
def check(key):
    folder=root/key/'haven/1080'
    def read(n):return json.loads((folder/(n+'.json')).read_bytes())
    p,m,c,v=map(read,['phase-108','mounted','player-camera','verified'])
    assert v['passed'] and not v['errors'] and p['passed'] and p['actualPackagedClient']
    assert not any(p[n] for n in ('personalSaveAccessed','nativeWindow','osInput'))
    assert m['before']==m['after'] and len(m['before'])==17
    for name,h in c['screenshots'].items():
        assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==h
    ss=p['presentationMetrics']['samples']
    assert len(c['screenshots'])==len(ss)
    return c['clientSHA256'],{r['view']:(r['eye'],r['rotation'],r['fov']) for r in ss},ss
client,ref,_=check('tour-M02R2-H08R3D-C02')
exe,after,shots=check('tour-M02R2-'+zone+'-C02')
assert client==exe and ref==after and len(ref)==18
result=dict(zone=zone,client=exe,angles=list(ref),tour=len(ref),mounted=17)
print('Match',len(after))
if '--doors' in sys.argv:
    e,poses,rows=check('doors36-M02R2-'+zone+'-C02')
    assert e==client and len(poses)==5
    for r,travel in zip(rows,(0,47.5,95,47.5,0),strict=True):
        bindings={b['node']:b for b in r['leafBindings']}
        for leaf,sign in [('n01115',-1),('n01127',1)]:
            b=bindings[leaf]
            assert max(abs(a-b) for a,b in zip(b['origin'],(sign*travel,0,0)))<.001
            assert abs(b['leafY']-sign*(45+travel))<.001
    e,views,_=check('reach36-M02R2-'+zone+'-C02')
    assert e==client and len(views)==(8 if (zone.endswith('Hab14F') or zone.startswith('H08R3DHab14F18')) else 6)
    if zone.endswith('Hab14F') or zone.startswith('H08R3DHab14F18'):
        old_e,old_views,_=check('reach36-M02R2-H08R3D-C02')
        assert old_e==e and views==old_views
    result['detail']=list(views)
    result['doors']=[dict(view=r['view'],leaves=r['leafBindings']) for r in rows]
def data(name):return json.loads((root/zone/(name+'.json')).read_bytes())
j=data('changes')
def get(name):return next(r for r in j['changes'] if r['object'].endswith(' | '+name))
def gap(a,b,k):return round(get(a)['boundsMin'][k]-get(b)['boundsMax'][k],4)
result.update(added=j['parts']-j['retained'],curtainAboveDuvetCm=gap('gather','duvet',2),rackBesideAidCm=gap('stow bay','first aid cabinet',1))
assert min(result['curtainAboveDuvetCm'],result['rackBesideAidCm'])>0
moving=[r for r in j['changes'] if r['zone']=='Airlock']
jamb=[r for r in j['changes'] if r['zone']=='airlock door' and not r.get('movesWith')]
assert {r['movesWith'] for r in moving}=={'n01115','n01127'}
result['trimToFixedJambCm']=round(min(r['boundsMin'][1] for r in moving)-max(r['boundsMax'][1] for r in jamb),4)
assert result['trimToFixedJambCm']>0
sweep=data('sweep')
assert len(sweep)==5 and not any(r['hits'] for r in sweep.values())
result['poses']=sum(r['poses'] for r in sweep.values())
print({k:v for k,v in result.items() if isinstance(v,(int,float))})
(root/zone/'tour-check.json').write_text(json.dumps(result,indent=2))
