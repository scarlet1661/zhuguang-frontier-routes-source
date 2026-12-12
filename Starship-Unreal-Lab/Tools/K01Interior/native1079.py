"""Read back the actual installed LOD0 buffers for the stock objects surrounding H22/H24."""
from pathlib import Path
from hab1072 import sha,read
from surface1030 import transforms
import numpy as np
root=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01Interior1032'
ref=root/'probe79-M02R2-H08R3DHab14F18K19B22C21C22DEF23E24B25AB47CD48B3R50A52A53B54A55B57A58A62F64B65A66A67B68A69A69B70C71A72A73D74B-C02'
digest='9b5897fecdf2f68344284b4d46bec4b8fb385cc015d06ea0cfd432033eab52b9'
def readback():
    fn=ref/'geometry.json'
    assert sha(fn)==digest
    cam=ref/'haven/1080'
    assert read(cam/'verified.json')['passed']
    m=read(cam/'mounted.json')
    assert m['before']==m['after']
    results={}
    for obj in read(fn)['items']:
        if not obj.get('visible') or not obj.get('lod0Indices'):continue
        v=transforms(obj)
        f=np.array(obj['lod0Indices'],dtype=int).reshape(-1,3)
        assert np.isfinite(v).all() and f.min()>=0 and f.max()<len(v)
        lower,upper=np.array(obj['shipBoundsCm'])
        assert np.all(v>=lower-.025) and np.all(v<=upper+.025)
        results[obj['queryId']]=v*[1,-1,1],f
    assert results['part_00155'][0][:,0].min()>283.65
    assert len(results['part_00153'][1])==9020 and len(results['part_00155'][1])==1726
    assert len(results['part_01117'][1])==1364
    # Buffer snapshot is taken during the automatic opening. Re-zero ONLY the moving parts.
    for sign,leaf,panel in [(-1,1090,[1090,1093,*range(1095,1101)]),(1,1102,[1102,*range(1106,1112)])]:
        r=results['part_%05d'%leaf][0][:,0]
        delta=.5*(r.min()+r.max())-sign*45.
        assert 0<=sign*delta<=95.01
        for code in panel:
            v=results['part_%05d'%code][0]
            v[:,0]-=delta
    return results
