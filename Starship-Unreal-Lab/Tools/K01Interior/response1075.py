"""Treat path tracing as a relative gradient reference, never as measured irradiance."""
import numpy as np
from PIL import Image
from accept1038 import read,root,take,sha
import json,sys
def compare(zone):
    source=root/zone
    ref=read(source/'indirect-study/path-transfer.json')
    assert ref['model']==read(source/'changes.json')['modelSHA256']
    comparisons={}
    for tag in ('base','a','c','d'):
        path,views,exe,data=take('return75'+tag,zone)
        signature=read(path/'mounted.json')['after']
        if tag=='base':
            original=views,exe,signature
        else:
            assert (views,exe)==original[:2] and len(views)==15
            diff=[k for k,v in signature.items() if v!=original[2][k]]
            assert len(diff)==1 and diff[0].endswith('interior-habitat.json'),diff
        results={}
        for n in data:
            with Image.open(path/(n+'.png')) as frame:
                pixel=np.array(frame.convert('RGB'),np.float32)
            lightness=(pixel@[.2126,.7152,.0722]).astype(np.float32)
            measure=dict(mean=float(lightness.mean()),p01=float(np.percentile(lightness,1)),p99=float(np.percentile(lightness,99)),
                         shadowPct=100*float((lightness<10).mean()),whitePct=100*float((lightness>=248).mean()))
            if n in ref['views']:
                q=np.array(ref['views'][n]['tileMeans'])
                srgb=pixel/255.
                arr=(np.where(srgb>.04045,((srgb+.055)/1.055)**2.4,srgb/12.92)@[.2126,.7152,.0722]).astype('float32')
                a=np.array(Image.fromarray(arr).resize(q.shape[::-1],Image.Resampling.BOX))
                measure.update(logGradientR=float(np.corrcoef(np.log(.002+q.ravel()),np.log(.002+a.ravel()))[0,1]),
                               relativeMidRatio=float(np.median(a)/np.median(q)))
            if n=='approach':
                # Compare the centre of the cushion and its back edge. A hard band appeared in D.
                section=lightness[505:722,935:995].mean(1)
                measure['seatLargestStep']=float(abs(np.diff(section)).max())
            results[n]={k:round(v,5) for k,v in measure.items()}
        comparisons[tag]=dict(inputs=sha(path/'mounted.json'),frames=results)
        print(tag,*[(k,round(v['mean'],1),round(v['logGradientR'],3)) for k,v in results.items() if 'logGradientR' in v])
    json_doc=dict(exe=exe,baseline=zone,reference=ref['purpose'],sameCameras=15,lighting=comparisons,
                  scope="15 identical views, same geometry/EXE. Only the habitat lighting manifest changed; the reference estimates diffuse trends, not UE roughness, brightness or colour.")
    (source/'bounce-measurements.json').write_text(json.dumps(json_doc,ensure_ascii=False,indent=1),encoding='utf8')
if __name__=='__main__':compare(sys.argv[1])
