"""Read back measured chair motion and compare matched captures, including cooked content."""
from accept1038 import root,read,sha,take
from pathlib import Path
import sys,json
from PIL import Image
import numpy as np

def run(tag,z):
    p,key,exe,rows=take(tag,z)
    assert exe==sha(root/'client1051b/WayfarerCandidate-Win64-Shipping.exe')
    m=read(p/'mounted.json')['before']
    assert all(m['WayfarerCandidate/Content/Paks/'+k]==v==sha(root/z/'pack'/k)
               for k,v in read(root/z/'cooked.json')['files'].items())
    return p,key,exe,rows

def delta(a,b):
    with Image.open(a) as x, Image.open(b) as y:
        assert x.size==y.size==(1920,1080)
        d=np.abs(np.array(x.convert('RGB'),dtype=np.int16)-np.array(y.convert('RGB'),dtype=np.int16))
        return int((d.max(axis=2)>25).sum())

def verify(z):
    p,keys,exe,f=run('sit51b',z)
    assert len(f)==31
    for k,v in f.items():
        t=v['chairTick']
        assert int(k[-3:])==t and not v['seated'] and v['guest']==(t<136)
        assert v['dynamicVisible']==(v['weight']>0) and v['staticVisible']!=v['dynamicVisible']
        assert abs(v['weight']*2.53772708-v['cushionCm'])<.0001
        assert 0<=v['weight']<=1 and v['maxStepDeg']<4
        if k.startswith('guest'):assert v['eye']==v['guestEye']
    w=[v['weight'] for v in f.values()]
    assert w[0]==w[-1]==0 and w==sorted(w[:w.index(1)])+sorted(w[w.index(1):],reverse=True)
    assert f['guest-096']['weight']==1 and f['guest-096']['guestEye'].endswith('126.462')
    assert f['guest-136']['guestEye']==f['guest-220']['guestEye']=='X=228.000 Y=102.000 Z=168.000'
    turn=[np.array([float(x.split('=')[1]) for x in f['guest-'+k]['rotation'].split()]) for k in ['096','097']]
    assert np.allclose(turn[1]-turn[0],[7,34,0],atol=.3)
    d={}
    for view,n in [('seam','000'),('side','001')]:
        assert len({str(k[1:]) for k in keys if k[0].startswith(view)})==1
        a,b,c=[p/f'{view}-{t}.png' for t in (n,'096','220')]
        d[view]=[delta(a,b),delta(a,c)]
        assert d[view][0]>1000 and d[view][1]<d[view][0]*.05
    return dict(exe=exe,count=len(f),compare=d,peak=f['guest-096']['cushionCm'],maxStep=f['guest-220']['maxStepDeg'],
                input='synthetic 60Hz, E, deliberate +34 yaw +7 pitch before E exit',mounted=sha(p/'mounted.json'),
                manifest=sha(p/'player-camera.json'),samples=sha(p/'phase-108.json'),body=False)

def reading(z):
    a,ka,ea,_=run('reading52',z[:-3])
    b,kb,eb,_=run('reading52',z)
    assert ka==kb and ea==eb and len(ka)==6
    contacts=read(root/z/'inter-zone.json')['contacts']
    assert sorted(contacts)==sorted(read(root/z[:-3]/'inter-zone.json')['contacts'])
    d={k:delta(a/(k+'.png'),b/(k+'.png')) for k,*_ in ka}
    assert min(d.values())>500
    return dict(exe=ea,changed=d,manifests=[sha(x/'player-camera.json') for x in [a,b]],priorContacts=len(contacts))

if __name__=='__main__':
    z=sys.argv[1]
    data,path=(reading(z),'reading-trial1052') if z.endswith('52A') else (verify(z),'seat-trial1051')
    print(data)
    (root/z/(path+'.json')).write_text(json.dumps(data,indent=2),encoding='utf8')
