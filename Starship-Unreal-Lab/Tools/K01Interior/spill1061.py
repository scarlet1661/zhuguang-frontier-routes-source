"""Measure indirect-light changes across bulkheads and underneath the galley."""
import json
import sys

import numpy as np
from accept1038 import root,take
from verify_lamp1060 import photo


def run(zone, profile='d'):
    off, keys, exe, _ = take('spill61off', zone)
    shadow, keys_c, exe_c, _ = take('spill61c', zone)
    broad, keys_d, exe_d, _ = take('spill61'+profile, zone)
    assert keys == keys_c == keys_d and exe == exe_c == exe_d and len(keys) == 6
    data = {}
    for name, *_ in keys:
        a,b,c=(photo(p,name) for p in (off,shadow,broad))
        # The cargo door is open. Exclude the direct sight line into the living deck.
        roi={'cargo-bulkhead':(10,100,226,920),'helm-bulkhead':(840,140,1470,540),
             'airlock':(220,100,875,455),'bunk-pillow':(280,590,890,905),
             'counter-under':(530,300,1280,555),'behind-table':(850,378,1340,648)}[name]
        x0,y0,x1,y1=roi
        row={'region':roi}
        for label,before,after in [('withShadows',a,b),('variant',a,c),('differenceFromC',b,c)]:
            d=abs(after-before).max(2)
            row[label]=dict(mean=float(d.mean()),p95=float(np.percentile(d,95)),over8=int((d>8).sum()),
                            over20=int((d>20).sum()),meanRGBChange=float((after-before).mean()))
            region=d[y0:y1,x0:x1]
            row[label]['roiOver8']=int((region>8).sum())
            row[label]['roiMean']=float(region.mean())
        data[name]=row
        print(name, profile,'over20',row['differenceFromC']['over20'],'ROI over8',row['differenceFromC']['roiOver8'])
    (root/zone/('spill61-'+profile+'.json')).write_text(json.dumps(dict(client=exe,cameras=data),indent=1),encoding='utf8')


if __name__=='__main__':
    run(*sys.argv[1:])
