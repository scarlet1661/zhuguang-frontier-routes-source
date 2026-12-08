"""Compare all original triangles and render the marked assembly from three sides."""
import json,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parent
sys.path.insert(0,str(TOOLS/'K01HullJoints866'))
import survey,clay

def main():
    target=survey.LAB/'Automation/Evidence'/HERE.name/'review'
    target.mkdir(exist_ok=True,parents=True)
    whole,pivots=survey.assembly('K01HullJoints866')
    whole.update(survey.fbx.batch_models(survey.LAB/'SourceData/FBX/batch_013.fbx',{'part_02511','part_02512'}))
    stock=TOOLS/'K01HullArcs867/model'
    for name,row in json.loads((stock/'manifest.json').read_bytes())['parts'].items():
        short=name[-10:] if name.startswith('batch_') else name
        whole[short]=survey.fbx.batch_models(stock/row['fbx'],{name})[name]
    metrics={}
    for name,row in json.loads((HERE/'model/manifest.json').read_bytes())['parts'].items():
        base=whole[name]
        new=survey.fbx.batch_models(HERE/'model'/row['fbx'],{name})[name]
        n=row['baseTriangles'];a,b=[survey.fbx.triangles(m)[:n] for m in [base,new]]
        p,q=[m['V'][m['corners'][ix]] for m,ix in [(base,a),(new,b)]]
        order=np.linalg.norm(q[:,:,None,:]-p[:,None,:,:],axis=-1).argmin(2)
        err=np.max(abs(np.take_along_axis(p,order[:,:,None],axis=1)-q))*100
        assert err<.003 and base['slots']==new['slots'] and np.array_equal(base['mat'],new['mat'][:n]),name
        assert all(np.allclose(np.take_along_axis(base['UV'][key][a],order[:,:,None],axis=1), new['UV'][key][b],atol=2e-6,rtol=0) for key in base['UV'])
        metrics[name]=dict(originalTriangles=n,maxOriginalCornerErrorCm=float(err),paintTriangles=row['triangles']-n)
        whole[name]=new
    (target/'original-shell.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8')
    clay.main((whole,pivots),target)
if __name__=='__main__':main()
