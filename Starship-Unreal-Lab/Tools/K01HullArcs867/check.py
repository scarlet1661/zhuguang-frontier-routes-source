"""Compare the two mounted hulls in ship space and render the final inspection clay views."""
import json, sys
from pathlib import Path
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'K01HullJoints866'))
import survey as s
import clay
def main():
    old,piv=s.assembly('K01HullJoints866')
    old.update(s.fbx.batch_models(s.LAB/'SourceData/FBX/batch_013.fbx',{'part_02511','part_02512'}))
    new=dict(old)
    model=HERE/'model'
    case=s.LAB/'Automation/Evidence'/HERE.name
    initial=case/'assets/491bb499e2c7'
    identical={};changed={}
    latest=json.loads((model/'manifest.json').read_bytes())['parts']
    from hashlib import sha256
    for name,row in json.loads((model/'manifest.json').read_bytes())['parts'].items():
        key=name[-10:] if name.startswith('batch_') else name
        native=s.fbx.batch_models(model/row['fbx'],{name})[name]
        assert np.allclose(row['pivotCm'],piv[key]) and native['slots']==old[key]['slots']
        new[key]=native
        if initial.exists():
            prev=s.fbx.batch_models(initial/'input'/row['fbx'],{name})[name]
            same=all(np.array_equal(prev[f],native[f]) for f in ('V','corners','sizes','mat'))
            same=same and np.allclose(prev['N'],native['N'],atol=2e-5,rtol=0)
            same=same and prev['slots']==native['slots'] and prev['UV'].keys()==native['UV'].keys()
            same=same and all(np.array_equal(prev['UV'][u],native['UV'][u]) for u in prev['UV'])
            (identical if same else changed)[name]=row['sha256']
    if identical:
        extras=set(json.loads((initial/'recipe.json').read_bytes())['rows'])-set(latest)
        restore={}
        if extras:
            source=HERE.parent/'K01Recess854/model'
            src=json.loads((source/'manifest.json').read_bytes())['parts']
            for name in extras:
                row=dict(src[name]); row['fbx']=str(source/row['fbx'])
                assert sha256(Path(row['fbx']).read_bytes()).hexdigest()==row['sha256']
                restore[name]=row
        (case/'reuse-other-meshes.json').write_text(json.dumps(dict(directory=initial.name,identical=identical,changed=changed,restore=restore,
            parentBundle=sha256((initial/'mounted/files.json').read_bytes()).hexdigest())),encoding='utf8')
    out=s.LAB/'Automation/Evidence'/HERE.name/'review';out.mkdir(exist_ok=True,parents=True)
    trees=[s.make_tree(p,piv) for p in (old,new)]
    record={}
    for view,box in [('boarding',(370,370,1570,750)),('stern',(338,370,1264,849))]:
        cam=s.measure.Camera(view);eye=Vector(cam.eye)
        hull_depth=[];old_core=0;lost=0;sky=0
        for y in range(box[1],box[3],3):
            for x in range(box[0],box[2],3):
                ray=Vector(cam.ray(x+.5,y+.5));hits=[]
                for tree,labels in trees:
                    point,normal,i,d=tree.ray_cast(eye,ray)
                    hits.append((labels[i][0],d) if i is not None else (None,0.))
                (a,da),(b,db)=hits
                if a in ('part_02513','part_02514'):
                    old_core+=1;lost+=a!=b
                if bool(a)!=bool(b):sky+=1
                if a==b and a and abs(da-db)>.02:hull_depth.append(abs(da-db))
        assert lost==0
        record[view]=dict(sampleStepPx=3,viewBox=box,coreSamples=old_core,lostCore=lost,
                          outlineSamplesChanged=sky,depthSamplesChanged=len(hull_depth),
                          medianChangedDepthCm=round(float(np.median(hull_depth)),3))
    # Sample the installed surface section independently from the authoring
    # stations. A polygonal arch concentrates most of its turn at one edge.
    profiles={}
    for side,label in [(1,'starboard'),(-1,'port')]:
        measured=[]
        for parts in [old,new]:
            tree,_=s.make_tree({'part_02484':parts['part_02484']},piv)
            zz=[]
            for off in np.arange(27.,90.1,2.):
                hit=tree.ray_cast((-1121.,side*(470.+off),550.),(0.,0.,-1.))[0]
                assert hit is not None
                zz.append(hit.z)
            degrees=np.degrees(np.arctan(np.diff(zz)/2.))
            measured.append(dict(zCm=zz,peakTangentStepDeg=round(float(max(abs(np.diff(degrees)))),2)))
        profiles[label]=measured
    record['shroudSections']=profiles
    (out/'assembly-check.json').write_text(json.dumps(record,indent=2),encoding='utf8')
    clay.main((new,piv),out)
if __name__=='__main__':main()

