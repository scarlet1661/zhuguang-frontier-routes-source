"""File/format checks only. Visual benefit must be judged on same-scale previews."""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
from PIL import Image

def inspect(inp, delivery):
    task=json.loads((inp/'task.json').read_text(encoding='utf-8-sig'))
    manifest=json.loads((delivery/'delivery.json').read_text(encoding='utf-8-sig'))
    errors=[]; stats=[]
    def need(ok, message):
        if not ok:errors.append(message)
    need(manifest.get('task')=='WEB-ART-02','Wrong task identity')
    for name in ['installed','unrealVerified','gpuVerified']:need(manifest.get(name) is False,name+' must be false')
    rows=manifest.get('items',[]);byid={v.get('id'):v for v in rows}
    need(len(byid)==len(rows)==4,'Four unique material records required (candidate or stopped)')
    need(set(byid)=={t['id'] for t in task['textures']},'Unknown/missing material')
    hashes=[]
    for t in task['textures']:
        row=byid.get(t['id'],{})
        need(row.get('status') in ['candidate','stopped'],t['id']+': status')
        if row.get('status')=='stopped':
            need(bool(row.get('reason')),t['id']+': stopped reason missing');continue
        need(row.get('tileCm')==100,t['id']+': physical tile must be 100cm')
        need(row.get('normalConvention')=='DirectX',t['id']+': DirectX required')
        need(row.get('files')==t['files'],t['id']+': filenames differ')
        unchanged=True
        for c,rel in t['files'].items():
            path=delivery/rel; need(path.is_file(),rel+': missing')
            if not path.is_file():continue
            with Image.open(path) as image:
                need(image.format=='PNG' and image.mode=='RGB',rel+': RGB8 PNG required')
                need(image.size==(t['size'],t['size']),rel+': wrong dimensions')
                arr=np.asarray(image.convert('RGB'),dtype=float)/255
            if c=='N':
                lengths=np.linalg.norm(arr*2-1,axis=2)
                need(float(np.quantile(abs(lengths-1),.99))<.08,rel+': normals not normalized')
                need(float(np.quantile(arr[:,:,2],.01))>=.5,rel+': flipped/backward normals')
            baseline=inp/'baseline'/rel
            if baseline.exists():
                unchanged=unchanged and np.array_equal(np.asarray(Image.open(baseline)),np.uint8(np.rint(arr*255)))
            edge=max(float(abs(arr[0]-arr[-1]).mean()),float(abs(arr[:,0]-arr[:,-1]).mean()))*255
            stats.append(dict(file=rel,meanRGB=(arr.mean(axis=(0,1))*255).round(2).tolist(),edgeDifferenceMean=edge,
                edgeNote='diagnostic only; inspect 2x2 repeat, no automatic artistic acceptance'))
            hashes.append(dict(path=rel,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        need(not unchanged,t['id']+': unchanged baseline is not a new candidate')
    need((delivery/'source').is_dir() and any(p.is_file() for p in (delivery/'source').rglob('*')),'Editable source missing')
    for r in ['previews/baseline.png','previews/candidate.png','README.md']:need((delivery/r).is_file(),r+': missing')
    return dict(task='WEB-ART-02',formatPassed=not errors,errors=errors,textureStats=stats,hashes=hashes,
        visualBenefit='not automatically evaluated',installed=False,unrealVerified=False,gpuVerified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--delivery',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
    result=inspect(a.input,a.delivery);a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'formatPassed':result['formatPassed'],'errors':result['errors']},ensure_ascii=False))
    raise SystemExit(0 if result['formatPassed'] else 1)

if __name__=='__main__':main()
