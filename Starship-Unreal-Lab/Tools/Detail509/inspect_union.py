"""Resolve the P16 merged-cabinet boundary flags using polygon/solid clipping."""
import json
import sys
from pathlib import Path
sys.dont_write_bytecode=True
import numpy as np
import check_candidate as c
from verify_preparation import ray_hit

def clip(poly,axis,edge,positive):
    out=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        da=(a[axis]-edge)*(1 if positive else -1)
        db=(b[axis]-edge)*(1 if positive else -1)
        ina,inb=da>=-1e-8,db>=-1e-8
        if ina:out.append(a)
        if ina!=inb:out.append(a+(b-a)*da/(da-db))
    return np.array(out)

def outside_box(poly,lo,hi):
    remaining=[]
    for axis in range(3):
        for edge,positive in ((lo[axis],True),(hi[axis],False)):
            if len(poly)<3:return remaining
            outside=clip(poly,axis,edge,not positive)
            # A face lying on the box boundary belongs to the box, not its exterior.
            signed=(poly[:,axis]-edge)*(1 if positive else -1)
            if np.any(signed < -1e-8) and len(outside)>=3:remaining.append(outside)
            poly=clip(poly,axis,edge,positive)
    return remaining

def area(poly):
    return sum(np.linalg.norm(np.cross(poly[i]-poly[0],poly[i+1]-poly[0]))*.5 for i in range(1,len(poly)-1))

def uncovered(poly,boxes):
    pieces=[poly]
    for lo,hi in boxes:pieces=[q for p in pieces for q in outside_box(p,lo,hi) if area(q)>1e-8]
    return sum(map(area,pieces))

def main():
    contract,b,old=c.sources();p=Path(contract['output']);guard=c.prepare.read(c.prepare.OUT/'candidate-guards.json')
    # A polygon spanning a real gap must not be accepted just because its corners are inside boxes.
    square=np.array([[0.,0.,0.],[3,0,0],[3,1,0],[0,1,0]])
    gap=[(np.array([0,-1,-1]),np.array([1,2,1])),(np.array([2,-1,-1]),np.array([3,2,1]))]
    assert abs(uncovered(square,gap)-1)<1e-8
    rows={}
    for name,r in guard['meshes'].items():
        mesh=c.load_mesh(p/'fbx'/f'{name}.fbx');parts=b['meshInventory'][name]['parts']
        boxes=[(np.array(x['minUECm']),np.array(x['maxUECm'])) for x in parts if x['editable']]
        missed={str(i):uncovered(mesh['faces'][i]['position'],boxes) for i in r['envelopeReviewFaces']}
        assert all(a<1e-6 for a in missed.values()),missed
        row=dict(flaggedFaces=len(missed),uncoveredAreaCm2=sum(missed.values()))
        if name.startswith('SM_C03_Cooling'):
            tris=np.array([[f['position'][0],f['position'][j],f['position'][j+1]] for f in mesh['faces'] for j in range(1,len(f['position'])-1)])
            dx=0 if name.endswith('_A') else -520
            samples=[(-271.2+dx+x,120+z) for x in np.linspace(-27,27,5) for z in np.linspace(-13.5,13.5,3)]
            samples += [(-351.2+dx+10*np.cos(a),93.45+10*np.sin(a)) for a in np.linspace(0,2*np.pi,32,endpoint=False)]
            samples += [(-351.2+dx,93.45)]
            for x,z in samples:
                _,distance=ray_hit(tris,np.array([x,276.9,z]),np.array([0.,1.,0.]))
                assert abs(distance-.1)<1e-5,(name,x,z,distance)
            row['screenAndContactSamplesAtY277']=len(samples)
        rows[name]=row
    result=dict(passed=True,geometryOnly=True,meshes=rows,gapCounterexample=True,
                scope='Exact flagged-face subtraction against original solid union; screen/contact rays are finite samples, not continuous coverage proof.',
                nativePending=True,visualPending=True)
    (c.prepare.OUT/'union-review.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(result))

if __name__=='__main__':main()
