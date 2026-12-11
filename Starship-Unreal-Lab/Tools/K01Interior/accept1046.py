"""Check measured travel, hinge endpoint, lamp switch and isolation of neighbouring leaves."""
import json,sys
from accept1038 import take,root,sha
import numpy as np

def check(z):
    stops={'cold':('coldDeg',88),'oven':('ovenDeg',87),'sink':('sinkDeg',88),'upper':('upperLDeg',86),'right':('upperRDeg',86)}
    ticks=[5,14,27,39,47,56,67,74,83]
    result={}
    for batch,doors in [(1,('cold','oven')),(2,('sink','upper','right'))]:
        path,keys,exe,frames=take(f'appliancestroke{batch}',z)
        assert exe==sha(root/'client1046/WayfarerCandidate-Win64-Shipping.exe')
        assert len(frames)==len(keys)==len(doors)*2*len(ticks)
        for door in doors:
            field,end=stops[door]
            out={}
            for direction in ('out','back'):
                shots=[frames[f'{door}-{direction}-{t:02d}'] for t in ticks]
                assert all(all(abs(s[q])<.001 for q,_ in stops.values() if q!=field) for s in shots)
                angles=[s[field] for s in shots]
                opened=direction=='out'
                assert 0<angles[0]<end and angles[-1]==(end if opened else 0)
                a=np.array([0 if opened else end]+angles)
                velocity=np.diff(a)*60/np.diff([0]+ticks)*(1 if opened else -1)
                live=velocity[velocity>0]
                assert np.min(velocity)>=0 and len(live)>=5
                assert max(live)>1.9*live[0] and max(live)>1.9*live[-1],velocity
                out[direction]=angles
                if door=='cold':
                    for s in shots:
                        t=max(0,min(1,(s[field]-3)/17))
                        assert abs(s['coldLamp']-.56*t*t*(3-2*t))<.0001,s
                    out[direction+'Lamp']=[s['coldLamp'] for s in shots]
            result[door]=out
            print(door,*[list(np.round(out[k],1).tolist()) for k in ('out','back')])
    # Original cold camera sat aft of the bulkhead. Independently repeat the same
    # pulses from the liner inspection position and verify both readings and visibility.
    from PIL import Image
    p,keys,exe2,cold=take('appliancestrokecold',z)
    assert exe2==exe and len(cold)==18
    for direction in ('out','back'):
        rows=[cold[f'cold-{direction}-{t:02d}'] for t in ticks]
        for prop,suffix in [('coldDeg',''),('coldLamp','Lamp')]:
            assert np.allclose([r[prop] for r in rows],result['cold'][direction+suffix],atol=.0001)
    open_image,shut_image=[np.array(Image.open(p/f'cold-{s}-83.png').convert('RGB'),dtype='i2') for s in ('out','back')]
    delta=float(np.abs(open_image-shut_image).mean())
    assert delta>4,delta
    result['coldCameraRepeat']={'view':p.parent.parent.name,'visibleDelta':delta,'frames':18}
    (root/z/'stroke1046.json').write_text(json.dumps(dict(exe=exe,ticks60Hz=ticks,angles=result,frames=90,realTime=False,installed=False),indent=2),encoding='utf8')
if __name__=='__main__':check(sys.argv[1])
