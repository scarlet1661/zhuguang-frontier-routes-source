"""Match original camera matrices and verify the four live legacy nodes before accepting a desktop delivery."""
import sys
from accept1038 import read,take,root,sha
from surface1030 import transforms
import numpy as np,json
z=sys.argv[1]
assert z.endswith('53B54A')
e=read(root/z[:-3]/'rail-trial1053.json')['exe']
m=read(root/z/'changes.json')
assert m['previousSHA256']==read(root/z[:-3]/'changes.json')['modelSHA256']
assert m['seatLibraries']==read(root/z[:-3]/'changes.json')['seatLibraries']
check=read(root/z/'bag-check.json')
assert check['pairs']==64 and not check['hardwareHits'] and check['gapMinXcm']>60
result=dict(client=e,underFrame=m['underFrame'],gapMinXcm=check['gapMinXcm'],views={})
for tag in ('probe54','chair50'):
    a,ka,ea,_=take(tag,z[:-3])
    b,kb,eb,_=take(tag,z)
    assert ka==kb and ea==eb==e
    for p in (a,b):
        if tag=='probe54':
            probe=p.parents[1]/'geometry.json'
            if p==a:assert sha(probe)==check['readback']
            items={v['queryId']:v for v in read(probe)['items']}
            assert len(items)==4
            if p==a:initial=items
            for key,v in items.items():
                assert v['visible'] and v['lod0Indices']==initial[key]['lod0Indices']
                assert np.max(np.abs(transforms(v)-transforms(initial[key])))<.002
    from PIL import Image
    for frame,*_ in ka:
        f=frame+'.png'
        def rgb(folder):
            with Image.open(folder/f) as im:
                assert im.size==(1920,1080)
                return np.asarray(im.convert('RGB'),dtype=np.int16)
        x,y=rgb(a),rgb(b)
        delta=np.abs(y-x).max(2)
        changed=(delta>15)
        if frame in ('aisle','eye','socket','inner'):assert changed.sum()>150
        result['views'][frame]=dict(before=sha(a/f),after=sha(b/f),pixelsAbove15=int(changed.sum()))
assert len(result['views'])==10
(root/z/'trial54.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print({k:v['pixelsAbove15'] for k,v in result['views'].items()})
