"""Check the stock roof and removable cover fit, then show the exported model from two angles."""
import sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(HERE.parent))
import importlib.util
spec=importlib.util.spec_from_file_location('shoulder_site',HERE/'site.py')
site=importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)
from K01HullJoints866 import clay
from K01ShoulderLanding870.model.build import islands,KEY,EVIDENCE

def main():
    before=site.assembly()
    after=site.assembly(True)
    trees=[site.survey.make_tree(*pack) for pack in (before,after)]
    def cover(pack):
        raw=pack[0][KEY]
        t=site.survey.fbx.triangles(raw)
        points=raw['V'][raw['corners'][t]]*[100,-100,100]+pack[1][KEY]
        slots=np.array(raw['slots'])[np.repeat(raw['mat'],raw['sizes']-2)]
        island=islands(points)
        return set(np.flatnonzero(np.isin(island,np.unique(island[(slots=='K01_Sage')&(points[:,:,2].max(1)>330)]))))
    covers=[cover(pack) for pack in (before,after)]
    def top(j,x,y):
        tree,labels=trees[j]
        loc,_,i,_=tree.ray_cast((x,y,500.),(0,0,-1))
        if i is None:return None,False
        k,s,face=labels[i]
        return (k,s,loc.z), k==KEY and face in covers[j]
    occluded=[];visible=0
    for x in np.arange(-845.,-318.,2.):
        for y in np.arange(302.,644.,2.):
            a,old=top(0,x,y)
            if not old: continue
            visible+=1
            b,new=top(1,x,y)
            if not new:occluded.append((x,y,b[:2] if b else None))
    check=dict(topViewGridCm=2,visibleSamplesBefore=visible,newBreakthroughSamples=len(occluded),firstExamples=occluded[:8])
    print('FIT',check,flush=True)
    EVIDENCE.mkdir(parents=True,exist_ok=True)
    (EVIDENCE/'cover-fit.json').write_text(json.dumps(check,indent=2))
    assert visible>10000 and not occluded,check
    out=EVIDENCE/'review';out.mkdir(parents=True,exist_ok=True)
    target=(-6.7,-4.65,2.95)
    views=[('near-stern',target,(-1,-.74,.59),6.9),('near-fore',target,(.70,-1,.70),7.2)]
    clay.main(before,out,views=[('original-'+k,at,d,w) for k,at,d,w in views],solid=True)
    clay.main(after,out,views=views,solid=True)
if __name__=='__main__':main()
