"""Read back the exported triangles: measure real folds and show them without the black paint."""
from pathlib import Path
import json,sys
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
TOOLS=HERE.parent
sys.path.insert(0,str(TOOLS/'K01HullJoints866'))
import survey,clay
root=survey.LAB/'Automation/Evidence'/HERE.name
review=root/'review'
def apply_parts(ships,folder):
    for key,row in json.loads((folder/'manifest.json').read_bytes())['parts'].items():
        short=key[-10:] if key.startswith('batch_') else key
        ships[short]=survey.fbx.batch_models(folder/row['fbx'],{key})[key]

def tree(mesh,pivot,side):
    idx=survey.fbx.triangles(mesh)
    t=(mesh['V']*[100.,-100.,100.]+pivot)[mesh['corners'][idx]]
    if side:t=t[:,:,[0,2,1]]*[1.,1.,side]
    b=BVHTree.FromPolygons(t.reshape(-1,3).tolist(),np.arange(t.size//3).reshape(-1,3).tolist(),all_triangles=True)
    slots=np.array(mesh['slots'])[np.repeat(mesh['mat'],mesh['sizes']-2)]
    def hit(xy):
        loc,_,i,_=b.ray_cast((*xy,980.),(0,0,-1))
        return (None,'') if i is None else (float(loc.z),slots[i])
    return hit

def main():
    review.mkdir(exist_ok=True,parents=True)
    stock,piv=survey.assembly('K01HullJoints866')
    stock.update(survey.fbx.batch_models(survey.LAB/'SourceData/FBX/batch_013.fbx',{'part_02511','part_02512'}))
    apply_parts(stock,TOOLS/'K01HullArcs867/model')
    apply_parts(stock,TOOLS/'K01FoldLines868/model')
    new=dict(stock);apply_parts(new,HERE/'model')
    design=json.loads((root/'fold-design.json').read_bytes());out={}
    for key,groups in design.items():
        for label,region in groups.items():
            side=region['projectSide']
            before=tree(stock[key],piv[key],side);after=tree(new[key],piv[key],side)
            dark='K01_Plenum' if side else 'K01_VentWell'
            turns=[];previous=[];widths=[]
            for pos in region['positions']:
                q=np.array(pos['xy']);d=np.array(pos['across'])
                for sample,values in [(before,previous),(after,turns)]:
                    rays=[sample(q+d*t) for t in [-1.,-.1,.1,1.]]
                    if any(z is None for z,_ in rays):continue
                    if sample==after and any(m!=dark for _,m in rays):continue
                    z=[v[0] for v in rays]
                    angle=np.rad2deg(np.arctan((z[1]-z[0])/.9)-np.arctan((z[3]-z[2])/.9))
                    values.append(float(angle))
                center,material=after(q)
                if material!=dark:continue
                ends=[]
                for s in [-1,1]:
                    # Stop at the first edge. The old gasket can be dark again
                    # farther away across a narrow strip of green sheet.
                    lo=0.
                    for hi in np.arange(.25,16.25,.25):
                        if after(q+d*hi*s)[1]!=dark:break
                        lo=hi
                    else:break
                    for _ in range(10):
                        t=(lo+hi)*.5
                        if after(q+d*t*s)[1]==dark:lo=t
                        else:hi=t
                    z,_=after(q+d*lo*s)
                    ends.append(np.hypot(lo,z-center))
                if len(ends)==2:widths.append(sum(ends))
            print(label,'ridge samples',len(turns),len(region['positions']),'before / after median',np.median(previous),np.median(turns),flush=True)
            assert len(turns)==len(region['positions']) and np.median(turns)>13.,label
            assert len(widths)>=5 and np.median(widths)>6.5,(label,widths)
            out[label]=dict(tested=len(region['positions']),visibleBlackRidges=len(turns),beforeMedianDeg=round(float(np.median(previous)),2),afterMedianDeg=round(float(np.median(turns)),2),rangeDeg=np.round([min(turns),max(turns)],2).tolist())
            out[label]['medianSectionWidthCm']=round(float(np.median(widths)),2)
    (review/'mesh-sections.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
    if '--measure' in sys.argv:return
    views=[('aft',(-10.72,0,3.13),(-1,-.53,.65),6.6),
           ('shoulder',(-5.9,-5.5,2.3),(-.40,-1,.34),8.1),
           ('roof',(3.3,-2.4,3.15),(.33,-.9,.50),6.5)]
    for name,parts in [('before',stock),('after',new)]:
        path=review/name;path.mkdir(exist_ok=True)
        if name=='before' and all((path/('clay-'+v[0]+'.png')).exists() for v in views):continue
        clay.main((parts,piv),path,views=views,solid=True)
if __name__=='__main__':main()
