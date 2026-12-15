"""Install a load-bearing hand line and a nested transfer rail. A guard
never needs to swing through the heel pad, and the two guides end before
the stair cartridge when folded. All grip stations keep their prefab pivots.
"""
import sys, hashlib
from kiln import HERE, OUT, load, digest, issue
import numpy as np
import boarding_press as stair
from boarding_press import upright, g, mesh
import handreach
ITEMS=(345,365,426,446,449,452,584,587,590,593,682,685)
ASSETS={f'SM_Recess_{i:05}' for i in ITEMS}

def identity():
    inputs={n:digest(HERE/n) for n in (
        'staircast.py','handreach.py','nested_carriage.py','boarding_press.py','valance_check.py',
        'valance.py','locks_import.py','kiln.py','lookout.py')}
    inputs['rail source']=digest(handreach.NEW/'build/parts/manifest.json')
    assert inputs['rail source']==handreach.LABEL
    for name in ('design.py','live.py','live954.py'):
        inputs[name]=digest(stair.LOT/'source'/name)
    return inputs

def packet():
    meta,obj=handreach.readouts()
    L,_=handreach.pose_parts(obj,meta)
    slots=['mat_0032','mat_0034']
    out=g.File([dict(name=s,pbrMetallicRoughness=dict(baseColorFactor=c,metallicFactor=.52,roughnessFactor=.41))
        for s,c in zip(slots,([.13,.18,.21,1],[.24,.3,.32,1]))])
    plan={};stats={}
    for num in ITEMS:
        name=f'part_{num:05}';key=f'SM_Recess_{num:05}'
        slot=meta[name]['slot']
        assert slot==L.IMPORT[name]['slots'][0],(slot,name,L.IMPORT[name]['slots'])
        tri,shells,f,t=upright(obj[name])
        assert not f and not t and shells>0,(name,f,t,shells)
        v,i=mesh(tri)
        out.attach(key,mesh=out.mesh(key,[(slots.index(slot),v,i)]))
        plan[key]=dict(bounds=[tri.min((0,1)).tolist(),tri.max((0,1)).tolist()],materials=[slot],triangles=len(tri))
        stats[key]=dict(node=L.by_actor[name]['_node'],shells=shells)
    return out.bytes(),plan,stats

def cook():
    before=identity()
    data,plan,stats=packet()
    sha=hashlib.sha256(data).hexdigest()
    def setup(host):
        (host/'wharf.glb').write_bytes(data)
        (host/'wharf.json').write_text(g.js(plan),'utf8')
        task=host/'nested_import.py'
        s=(HERE/'locks_import.py').read_text('utf-8')
        assert s.count('/Game/FirstHaulLocks')==1
        task.write_text(s.replace('/Game/FirstHaulLocks','/Game/FirstHaulRecess'),'utf8')
        return task
    mark='staircast-'+sha[:12]
    assert before==identity()
    issue(mark,975,'FirstHaulRecess','FIRST_HAUL_LOCKS',identity,setup,tuple(plan),dict(assets=plan,glb=sha,sections=stats))
    receipt=load(OUT/mark/'receipt.json')
    assert receipt['inputs']==before and receipt['glb']==sha and receipt['assets']==plan
    g.write(OUT/'recess-current.json',g.js(dict(key=mark,glb=sha,assets=plan)))
    print(mark,len(plan),sum(x['triangles']for x in plan.values()))

if __name__=='__main__':
    if sys.argv[1:]==['cook']:cook()
    else:print(packet()[2])
