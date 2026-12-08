"""Compare the two formed surfaces using rays on actual exported FBX meshes."""
import json
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01EngineReturn873.return_scene import assembly, site, prior
from K01HullJoints866 import clay
from K01CowlBlend874.model.build import bounds,X0,X1,OUT

def slope_turn(grid):
    # Chord-to-chord turn along the shoulder, sampled at the same five-cm spacing.
    slopes=np.rad2deg(np.arctan(np.diff(grid,axis=0)/(np.sqrt(2)*5.)))
    delta=abs(np.diff(slopes,axis=0))
    return [round(float(np.percentile(delta,p)),2) for p in (95,100)]

def run():
    models,piv=assembly()
    latest=json.loads((HERE/'model/manifest.json').read_bytes())['parts']
    affected={k:models[k] for k in latest}
    baseline,_=site.make_tree(affected,piv)
    for k,row in latest.items():
        models[k]=site.fbx.batch_models(HERE/'model'/row['fbx'],{k})[k]
    current,_=site.make_tree({k:models[k] for k in latest},piv)
    result={}
    for side in (1,-1):
        def ray(tree,x,v):
            p=tree.ray_cast((x,side*(740+v/2),740-v/2),(0,-side,-1))[0]
            if p is None: raise ValueError(('skin missed',side,x,v))
            return abs(p.y)+p.z
        # Cover whole edit and adjacent original border at two-cm spacing.
        moves=[]
        for x in np.arange(X0-.5,X1+1.,2.):
            a,b=bounds(x)
            for v in np.arange(a-.33,b+.7,2.):
                h=ray(baseline,x,v)
                n=ray(current,x,v)
                moves.append((n-h)/np.sqrt(2))
        assert min(moves)>-23 and max(moves)<12,(side,min(moves),max(moves))
        # Original pinch on the upper jamb is at x=-900..-815 and v=340..393.
        turns=[]
        for shell in (baseline,current):
            g=np.array([[ray(shell,x,v) for v in range(340,394,2)] for x in range(-910,-809,5)])
            turns.append(slope_turn(g))
        rotor={k:m for k,m in models.items() if ('K01_NozzleSilver' in m['slots'] or k in ('part_02511','part_02512')) and
               side*np.mean((m['V']*[100,-100,100]+piv[k])[:,1])>0}
        nozzle,_=site.make_tree(rotor,piv)
        from K01CowlBlend874.contact import groups
        fixed_contacts=[]
        for case in ('K01EngineReturn873',HERE.name):
            touching=set()
            for (k,material),faces in groups(case,latest,side).items():
                for i,j in prior.tree(faces).overlap(nozzle):
                    points=tuple(sorted(tuple(p) for p in np.round(faces[i,:,:3],2)))
                    touching.add((k,str(material),points,j))
            fixed_contacts.append(touching)
        baseline_contacts, candidate_contacts=fixed_contacts
        assert candidate_contacts==baseline_contacts,(side,len(candidate_contacts-baseline_contacts),len(baseline_contacts-candidate_contacts))
        assert all(t[1] in ('mat_0237','mat_0239') for t in candidate_contacts)
        result[str(side)]={'sampleCount':len(moves),'inwardCm':round(-min(moves),2),'outwardCm':round(max(moves),2),'fiveCmSlopeTurn95AndMaxDeg':turns,'reshapedSkinNozzleIntersections':0,'existingInnerContacts':len(candidate_contacts)}
    (OUT/'mesh-check.json').write_text(json.dumps(result,indent=2))
    print('exported sheet checks',result,flush=True)
    review=OUT/'review';review.mkdir(exist_ok=True)
    clay.main((models,piv),review,solid=True,views=[('near',(-8.9,-6.,2.05),(-1,-.79,.56),6.1),
                                                 ('far',(-8.9,6.,2.05),(-1,.87,.42),6.1)])
if __name__=='__main__':run()
