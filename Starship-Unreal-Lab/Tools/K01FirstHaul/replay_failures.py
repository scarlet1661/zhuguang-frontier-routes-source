"""Reopen private campaigns after the close-failure/short write fixtures."""
from isolate import OUT as fhe, Path, load as rd
import json,sys,math
from edition import clean_name
if __name__!='__main__' or not __debug__:raise RuntimeError('requires checked, direct invocation')
version,safe=map(clean_name,sys.argv[1:])

fixed=fhe/'profiles'/safe
def point(n,k):
 folder=fhe/'tests'/((safe+'-')+str(n))
 si=rd(folder/'start.json');stop=rd(folder/'end.json')
 assert Path(si['user'])==fixed and si['programme']==rd(fhe/(version+'-fixture/inputs.json'))['gameSourceHash']
 assert not si['screenCaptured'] and not si['osInput'] and stop['exit']==0 and stop['normalWindowChecks']>0
 ref=rd(folder/'order.json')[k]
 result=rd(folder/('state-%03d.json'%ref['id']))
 assert result['frame']==ref['frame']
 return result
data={}
for n,tag,retry in [(1,'accept','accepted'),(1,'load','loading'),(2,'delivery','paid')]:
 f,h=point(n,'failure-'+tag),point(n,retry)
 assert f['navFail'] or f['save']=='failed' or '失败' in f['message']
 assert not f['credits'] and not f['data']['paid']
 assert h['stage']==dict(accept='loading',load='rendezvous',delivery='settled')[tag]
 data[tag]=dict(denial=f['message'],retry=h['stage'],balance=h['credits'])
x,y=point(1,'blocked'),point(1,'blocked-again')
assert x['waiting'] and y['waiting'] and x['cart']==y['cart']
data['blockedSeconds']=y['time']-x['time']
v=rd(fhe/('tests/'+safe+'-1/locked-in-flight.json'))
assert v['resumed']!=v['refused'] and v['resumeEvents']==1
data['travel']=v
for key,n,k in [('cruise',1,'pause'),('lastDelivery',2,'save-before-exit')]:
 a,b=point(n,k),point(n+1,'reloaded')
 for r in ['credits','slot','dock','stock','stage','pending']:
  assert a[r]==b[r],(key,r)
 assert all(abs(a[r]-b[r])<.01 for r in ('yaw','pitch')) and math.dist(a['at'],b['at'])<.01
 assert b['sound'][5:9]==[0]*4 and a['data']['economy']==b['data']['economy']
 data[key]=dict(credits=b['credits'],slot=b['slot'],truck=b['truckUnits'],warehouse=b['stock'],eyeCm=b['at'],sfx=b['sound'][5:9])
fin=point(3,'paid-once')
assert fin['stock']==[8,4,0,0,0] and not fin['busy']
d=json.loads(rd(fixed/'Saved/WayfarerRuntime/campaign-unreal.json')['payload'])
net=[s['delta'] for s in d['economy']['ledger'] if s['kind']=='contract']
assert d['credits']==1130 and d['paid']==['BR-001'] and net==[1130]
data['end']=dict(credits=d['credits'],paid=d['paid'],transactions=net,warehouse=fin['stock'])
assert not list(fixed.rglob('*.pending-*'))
(fhe/('tests/'+safe+'-3/fixed.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),'utf8')
print(data['end'])
