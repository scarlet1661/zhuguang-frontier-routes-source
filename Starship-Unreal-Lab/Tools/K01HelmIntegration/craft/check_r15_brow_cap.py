"""Render the exact demist player-camera crop and inspect both real elastomer seats."""
from pathlib import Path
import sys,math,json
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_r13_console_wall import object_tree
from r15_brow_cap import apply,face
EV=HERE.parents[2]/'Automation/Evidence/K01HelmIntegration'
OUT=EV/'craft-r15/inspection'
OUT.mkdir(parents=True,exist_ok=True)

def shoot(phase):
    dg=bpy.context.evaluated_depsgraph_get()
    rows=json.loads((EV/'native-r14/source-map.json').read_bytes())['objects']
    sets=[]
    other=[]
    for row in rows:
        ob=bpy.data.objects.get(row['object'])
        if not ob or ob.type not in {'FONT','MESH','CURVE','SURFACE'}:continue
        a,b=np.asarray(row['nativeBounds'])
        if a[0]>895 or b[0]<841 or a[1]>114 or b[1]<45 or a[2]>170 or b[2]<110:
            continue
        t,tr=object_tree(ob,dg)
        if len(tr):
            sets.append(tr)
            other.extend([ob.name]*len(tr))
    tr=np.concatenate(sets).reshape(-1,3)
    tree=BVHTree.FromPolygons(tr,np.arange(len(tr)).reshape(-1,3).tolist(),all_triangles=True)
    eye=Vector((833,105,178))
    pit=math.radians(-29.623655);yaw=math.radians(-2.642539)
    f=Vector((math.cos(pit)*math.cos(yaw),-math.cos(pit)*math.sin(yaw),math.sin(pit)))
    right=f.cross(Vector((0,0,1))).normalized();up=right.cross(f)
    w,h=270,190;x0,y0=1530,850
    im=np.zeros((h,w,3),dtype='uint8')
    mask=np.zeros((h,w),dtype='uint8')
    points={}
    for j in range(h):
        for i in range(w):
            x,y=x0+i,y0+j
            ray=(f+math.tan(math.radians(33))*((x+.5-960)*right+(540-y-.5)*up)/960).normalized()
            pt,n,k,depth=tree.ray_cast(eye,ray,400)
            if pt is None:continue
            name=other[k]
            cap=name.startswith('Binnacle | moulded brow end return')
            rubber=cap or 'rolled impact edge' in name
            col=(48,60,56) if rubber else (193,191,173) if 'curved end casting' in name else (107,124,113)
            lit=.50+.48*min(1,abs(n.dot(Vector((-.5,.26,.83)))))
            im[j,i]=[int(c*lit) for c in col]
            if cap:mask[j,i]=255
            if (x,y) in {(1678,946),(1680,950),(1695,948),(1700,954),(1714,966),(1727,980),(1737,999),(1740,1006)}:
                points[str((x,y))]={'first':name,'depthCm':round(depth,3),'pointBlenderCm':[round(c,2) for c in pt]}
    (OUT/f'cap-mesh-{phase}.ppm').write_bytes(f'P6\n{w} {h}\n255\n'.encode()+im.tobytes())
    (OUT/f'cap-mask-{phase}.pgm').write_bytes(f'P5\n{w} {h}\n255\n'.encode()+mask.tobytes())
    (OUT/f'cap-contacts-{phase}.json').write_text(json.dumps(points,indent=2))
    print(phase,points)
    return points

def physical():
    result={}
    dg=bpy.context.evaluated_depsgraph_get()
    for sign,suf,side in ((1,'','flight'),(-1,'.001','berth')):
        cap=bpy.data.objects['Binnacle | moulded brow end return'+suf]
        steel=bpy.data.objects['K01 selector | instrument cluster curved end casting'+suf]
        adjacent=bpy.data.objects[f'Binnacle | {side} top casting rolled impact edge']
        ct,tr=object_tree(cap,dg);st,_=object_tree(steel,dg);at,_=object_tree(adjacent,dg)
        root=[]
        for v in list(cap.data.vertices)[:15]:root.append(at.find_nearest(v.co)[3])
        result[cap.name]={'vertices':len(cap.data.vertices),'firstRingToOriginalWeltCm':max(root),
                          'castingContactTrianglePairs':len(ct.overlap(st)),'rootContactTrianglePairs':len(ct.overlap(at))}
        if sign>0:
            flat=[]
            # Lands use the 3 central vertices of the underside profile.
            for r in (2,3,4,5):
                for j in (9,10,11):
                    v=cap.data.vertices[r*15+j].co;flat.append(v.z-face(steel,(v.x,v.y,160),(0,0,-1)).z)
            result[cap.name]['soleHeightOverCastingCm']=[min(flat),max(flat)]
        else:
            end=[]
            for v in list(cap.data.vertices)[-15:]:
                q=v.co;end.append(q.y-face(steel,(q.x,-78,q.z),(0,-1,0)).y)
            result[cap.name]['terminationRelativeToSidewallCm']=[min(end),max(end)]
    (OUT/'cap-fitting-source.json').write_text(json.dumps(result,indent=2))
    print(result)

if __name__=='__main__':
    shoot('r14')
    apply()
    shoot('r15')
    physical()
