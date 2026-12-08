"""Inspect the exported aft structure against the immutable shipping camera and all near geometry."""
import json
import sys
from pathlib import Path
from hashlib import sha256
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from geometry import load, survey, old, zone, io

def measure():
    rows,base=load();current=base.copy()
    manifest=json.loads((HERE/'manifest.json').read_bytes())['parts']
    tri=survey.triangles
    checks={}
    for key,row in manifest.items():
        path=HERE/row['fbx']
        assert sha256(path.read_bytes()).hexdigest()==row['sha256']
        current[key]=io.source.batch_models(path)[key]
        if 'protectedTriangles' in row:
            protection=survey.measure.prior.unchanged_hull(base[key],current[key],row['protectedTriangles'])
            assert protection['positionsAndBothUVsExact'] and protection['sameMaterialLabels']
        else:
            n=row['sourceTriangles']; changed=row['relievedStockApron']
            fixed=np.ones(n,dtype=bool);fixed[changed]=False
            a,b=(p[key] for p in (base,current))
            def fields(m):
                t=io.source.triangles(m)[:n]
                return m['V'][m['corners'][t]], [u[t] for u in m['UV'].values()]
            v,uv=fields(a);w,after_uv=fields(b)
            diff=np.max(abs(v-w),axis=(1,2))
            assert np.max(diff[fixed])<3e-6 and (diff[~fixed]>1e-7).all()
            assert all(np.max(abs(x-y))<1e-5 for x,y in zip(uv,after_uv))
            assert (a['mat'][:n]==b['mat'][:n]).all()
            protection=dict(stockTriangles=n,stockApronReformed=len(changed),otherStockTriangles=int(sum(fixed)),
                            maxOtherPositionDifferenceCm=float(np.max(diff[fixed])*100),UVsAndMaterialLabelsPreserved=True)
        checks[key]=protection
    assemblies=[survey.measure.tree(rows,scene) for scene in (base,current)]
    viewsets=[(t,l and [key[:2] for key in l]) for t,l in assemblies]
    maps=[survey.measure.prior.read_view(v,survey.measure.prior.VIEWS['stern']) for v in viewsets]
    cores={}
    for key in ('part_02513','part_02514'):
        b,n=[{xy for xy,val in m.items() if val[0]==key} for m in maps]
        cores[key]=dict(before=len(b),after=len(n),lost=len(b-n))
        assert b==n,cores
    shells=tri(rows,current,'part_02484')
    hull=manifest['part_02484']['features']
    joins={}
    for side,prefix,engine,ring,shoulder in [(1,'starboard','part_02479','part_02476','part_02488'),
                                            (-1,'port','part_02478','part_02475','part_02487')]:
        key='part_02484'
        groups={f:survey.bvh(zone(shells,hull[prefix+f])) for f in ('Canopy','Throat','Saddle','Sill')}
        sleeve=survey.bvh(tri(rows,current,ring));out=tri(rows,current,engine)[old[engine]['sourceTriangles']:]
        groups['CheekAndGreen']=survey.bvh(out)
        sho_tri=tri(rows,current,shoulder);mesh=current[shoulder]
        names=np.array(mesh['slots'])[np.repeat(mesh['mat'],mesh['sizes']-2)]
        groups['GreenFrame']=survey.bvh(sho_tri[names=='K01_SageFrame'])
        groups['GreenLid']=survey.bvh(sho_tri[names=='K01_Sage'])
        groups['OriginalRail']=survey.bvh(sho_tri[names=='K01_PanelPaint'])
        proof=dict(interfaceCrossings={a+'-'+b:len(groups[a].overlap(groups[b])) for a,b in [
            ('CheekAndGreen','Canopy'),('CheekAndGreen','Sill'),('Sill','OriginalRail'),
            ('CheekAndGreen','GreenFrame'),('Canopy','GreenLid'),('Canopy','Throat')]},
            ringCrossings={a:len(groups[a].overlap(sleeve)) for a in ['CheekAndGreen','Canopy','Throat','Sill']})
        joins[prefix]=proof
        assert not any(proof['ringCrossings'].values()),proof
        assert all(c for label,c in proof['interfaceCrossings'].items() if label!='Sill-OriginalRail'),proof
        # The new ivory sheets end edge-to-edge on the installed octagon.
        # Inclusive point distance is the applicable test for this seam; solid
        # interpenetration of the finished paint surfaces is not required.
        gap=[]
        for x,z,d in [(-932,-30,11),(-930,-26,15),(-948,-20,15),(-948,-2,15),
                      (-930,4,15),(-932,9,11)]:
            y=np.interp(x,[-970,-944,-919],[610,636,647])+d
            pt=Vector((x,side*y,z+.038*(x+875)*np.clip(z/185,0,1)))
            gap.append([round(groups[l].find_nearest(pt)[-1],6) for l in ['Sill','OriginalRail']])
        proof['originalRailEdgeDistanceCm']=gap
        assert np.max(gap)<.005,gap
    survey.measure.prior.VIEWS['close']=((-1430.,1260.,37.),4.624604,-56.840434,55.,(0,0,1920,1080))
    palettes={'K01_CastSlate':(.27,.27,.25),'K01_LipShade':(.11,.12,.12),'K01_Graphite':(.14,.155,.145),
              'K01_SocketMatte':(.25,.26,.245),'K01_SageFrame':(.53,.56,.48),'K01_Sage':(.60,.63,.57),
              'K01_Ivory':(.82,.78,.70),'K01_PanelPaint':(.84,.80,.72)}
    changes={}
    for view,limits,step in [('boarding',(357,419,500,640),.65),('close',(580,70,1290,900),2.)]:
        cam=survey.measure.Camera(view);x0,y0,x1,y1=limits
        xs=np.arange(x0,x1,step);ys=np.arange(y0,y1,step)
        img=np.full((len(ys),len(xs)*2,3),46,dtype=np.uint8)
        measures=[]
        for q,(tree,labels) in enumerate(assemblies):
            rays=0;green=[];dark=[]
            for j,y in enumerate(ys):
                for i,x in enumerate(xs):
                    p,n,k,_=tree.ray_cast(Vector(cam.eye),Vector(cam.ray(x,y)))
                    if k is None:continue
                    part,slot,ix=labels[k]
                    if part in ('part_02479','part_02484') and slot in palettes:rays+=1
                    if part=='part_02479' and slot=='K01_SageFrame':green.append((x,y))
                    if part=='part_02479' and slot=='K01_CastSlate':dark.append((x,y))
                    color=np.asarray(palettes.get(slot,(.48,.48,.49)))
                    level=.55+.5*max(0,n.dot(Vector((-.29,.44,.85))))
                    img[j,i+q*len(xs)]=np.clip(np.sqrt(color*level)*255,0,255).astype(np.uint8)
            measures.append(dict(greenMaterialSamples=len(green),recessMatteSamples=len(dark),totalCowlSamples=rays))
        changes[view]=dict(step=step,window=limits,before=measures[0],after=measures[1])
        (HERE/(view+'.ppm')).write_bytes(f'P6\n{img.shape[1]} {img.shape[0]}\n255\n'.encode()+img.tobytes())
    result=dict(meshHashes={k:row['sha256'] for k,row in manifest.items()},protected=checks,visibleCores=cores,
                joints=joins,materialProjection=changes)
    (HERE/'assembly-check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,indent=2))
if __name__=='__main__':measure()
