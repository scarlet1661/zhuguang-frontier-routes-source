"""Measure real rear contact and the visibility of the continuous rail inside its channel."""
import json
import re
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
from math import radians,tan

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from r14_liners import rail_height,RAIL
from check_r13_console_wall import object_tree
OUT=HERE.parents[2]/'Automation/Evidence/K01HelmIntegration/craft-r14/inspection'

def check(phase):
    dg=bpy.context.evaluated_depsgraph_get()
    result={}
    for side in (-1,1):
        tag='starboard' if side<0 else 'port'
        host=bpy.data.objects['Side console | formed cabin return'+('.001' if side>0 else '')]
        def objs(base,n):
            return [bpy.data.objects[base+('.%03d'%j if j else '')]
                    for j in range(0 if side<0 else n,n if side<0 else 2*n)]
        pads=objs('Sidewall | inset acoustic lining',3)
        rails=objs('Sidewall | kick strip',5)
        trees={o.name:object_tree(o,dg)[0] for o in [host,*pads,*rails]}
        def surfaces(name,x,z):
            tree=trees[name]
            p=tree.ray_cast(Vector((x,side*95,z)),Vector((0,side,0)))[0]
            q=tree.ray_cast(Vector((x,side*302,z)),Vector((0,-side,0)))[0]
            return abs(p.y) if p else None,abs(q.y) if q else None
        cover={}
        for item,ctr in zip(pads,(716,769,822)):
            peaks=[];field=[];channel=[];feet=[]
            missed={'field':0,'channel':0}
            for x in np.linspace(ctr-23.9,ctr+23.9,65):
                center=rail_height(x)-30
                for kind,dz in [('channel',-.8),('channel',0.),('channel',.8),
                                ('field',-5.),('field',3.8),('field',7.1)]:
                    z=center+dz
                    a,b=surfaces(item.name,x,z)
                    c,d=surfaces(host.name,x,z)
                    if a is None or c is None:
                        missed[kind]+=1
                        continue
                    rr=[r for o in rails if (r:=surfaces(o.name,x,z)[0]) is not None]
                    if kind=='channel':
                        if rr:
                            channel.append(round(a-min(rr),4))
                    else:
                        field.append(round(c-a,4))
                        if rr and min(rr)<a: peaks.append((float(x),float(z),float(a-min(rr))))
                lo=50
                hi=min(104,rail_height(x)-15.-.88)
                for z in [lo+.32,lo+.45,hi-.34,hi-.45]:
                    a,b=surfaces(item.name,x,z)
                    c,d=surfaces(host.name,x,z)
                    if b is not None and c is not None:
                        feet.append(round(b-c,4))
            def span(v):
                return [round(float(min(v)),3),round(float(max(v)),3)] if v else []
            cover[item.name]={'skinFrontProudCm':span(field),'railOverChannelCm':span(channel),
                              'backEngagesShellAtLandsCm':span(feet),'stripeOverTheFelt':peaks[:4],
                              'normalFeltSamples':len(field),'railFaceSamples':len(channel),'missing':missed,
                              'shellContactTriangles':len(trees[item.name].overlap(trees[host.name]))}
        result[tag]=cover
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/f'liner-fit-{phase}.json').write_text(json.dumps(result,indent=1),encoding='utf8')
    print('LINER-FIT',phase,json.dumps(result))

def picture(phase):
    # Retain the actual client photographs separately. This is a correlated
    # layer-identity render made from the editable meshes, not a GPU capture.
    dg=bpy.context.evaluated_depsgraph_get()
    records={}
    prior={}
    source_names={r['object'] for r in json.loads((OUT.parents[1]/'native-r13/source-map.json').read_bytes())['objects']}
    for o in bpy.context.scene.objects:
        if o.type in {'MESH','FONT','CURVE','SURFACE'} and (o.name not in source_names or o.hide_render or not o.visible_camera):
            prior[o.name]=o.hide_get();o.hide_set(True)
    bpy.context.view_layer.update()
    eye=Vector((611,32,174))
    for name,forward,xc,yc in (('look-port',(0,1,0),1390,880),('look-starboard',(0,-1,0),655,815),
                               ('look-forward',(1,0,0),330,834)):
        f=Vector(forward)
        right=f.cross(Vector((0,0,1)))
        up=right.cross(f)
        w,h=340,200
        colors=np.zeros((h,w,3),dtype='uint8')
        hits={}
        for row in range(h):
            for col in range(w):
                x=xc+col-w//2;y=yc+row-h//2
                d=(f+tan(radians(61.5))*((x+.5-960)*right+(540-y-.5)*up)/960.).normalized()
                ok,p,n,i,ob,m=bpy.context.scene.ray_cast(dg,eye,d,distance=720)
                if not ok:continue
                ident=ob.name
                if x==xc and y==yc:hits={'sourceMesh':ident,'pointBlenderCm':[round(c,3) for c in p]}
                rgb=(137,167,151) if ident.startswith('Sidewall | inset acoustic lining') else (221,170,92) if ident.startswith('Sidewall | kick strip') else (101,109,112)
                value=.53+.45*abs(n.dot(Vector((-.35,.3,.89)).normalized()))
                colors[row,col]=[int(c*value) for c in rgb]
        (OUT/(name+'-liner-'+phase+'.ppm')).write_bytes(f'P6\n{w} {h}\n255\n'.encode()+colors.tobytes())
        records[name]={'centerPixel':[xc,yc],'bounds':[xc-w//2,yc-h//2,xc+w//2,yc+h//2],**hits}
    (OUT/('liner-photo-rays-'+phase+'.json')).write_text(json.dumps(records,indent=1))
    for name,hidden in prior.items():bpy.data.objects[name].hide_set(hidden)
    bpy.context.view_layer.update()

def hidden_contacts():
    from door_glass_clearance import intersection
    def numbers(s):return [float(v) for v in re.findall(r'=(-?[0-9.]+)',s)]
    phase_paths=(OUT.parents[1]/'craft-r12/panorama/haven/1080/phase-108.json',
                 OUT.parents[1]/'craft-r13/r13/front/haven/1080/phase-108.json',
                 OUT.parents[1]/'craft-r14/r13/haven/1080/phase-108.json',
                 OUT.parents[1]/'craft-r10/shipping/helm/haven/1080/phase-108.json')
    cameras={}
    for p in phase_paths:
        if not p.exists():continue
        for s in json.loads(p.read_bytes())['presentationMetrics']['samples']:
            x,y,z=numbers(s['eye']);pitch,yaw,_=np.radians(numbers(s['rotation']))
            eye=Vector((x,-y,z))
            f=Vector((np.cos(yaw)*np.cos(pitch),-np.sin(yaw)*np.cos(pitch),np.sin(pitch)))
            right=f.cross(Vector((0,0,1))).normalized();up=right.cross(f).normalized()
            cameras[s['view']]=(eye,f,right,up,tan(radians(s['fov'])*.5))
    dg=bpy.context.evaluated_depsgraph_get()
    pads={o.name:object_tree(o,dg) for o in bpy.data.objects if o.name.startswith('Sidewall | inset acoustic lining')}
    rail={o.name:object_tree(o,dg) for o in bpy.data.objects if o.name.startswith('Sidewall | kick strip')}
    all_trees=[val[0] for val in (*pads.values(),*rail.values())]
    report={cam:{'inFrameContactSamples':0,'coveredBySkinOrStrip':0,'leastCoverCm':None,'visibleContacts':[]} for cam in cameras}
    for pn,(pt,pm) in pads.items():
        for rn,(rt,rm) in rail.items():
            points=[]
            for i,j in pt.overlap(rt):
                ends=intersection(pm[i].astype(float),rm[j].astype(float))
                if len(ends)>1:points.append(np.mean(ends,axis=0))
            for xyz in points:
                p=Vector(xyz)
                for cam,(eye,f,r,u,t) in cameras.items():
                    d=p-eye
                    if d.dot(f)<0 or abs(d.dot(r))>d.dot(f)*t or abs(d.dot(u))>d.dot(f)*t*9/16:continue
                    v=report[cam];v['inFrameContactSamples']+=1
                    ds=[t0.ray_cast(eye,d.normalized())[3] for t0 in all_trees]
                    nearest=min(s for s in ds if s is not None)
                    cover=d.length-nearest
                    if cover<=.012:
                        ok,q,_,_,obj,_=bpy.context.scene.ray_cast(dg,eye,d.normalized(),distance=d.length+.1)
                        if ok:
                            cover=max(cover,d.length-(q-eye).length)
                    if cover>.012:
                        v['coveredBySkinOrStrip']+=1
                        if v['leastCoverCm'] is None or cover<v['leastCoverCm']:v['leastCoverCm']=round(cover,4)
                    elif len(v['visibleContacts'])<7:
                        v['visibleContacts'].append([pn,rn,list(p),round(cover,4)])
    report={cam:v for cam,v in report.items() if v['inFrameContactSamples']}
    (OUT/'liner-contact-rays-frozen-r14.json').write_text(json.dumps(report,indent=1))
    print('HIDDEN',[(k,v['inFrameContactSamples'],v['coveredBySkinOrStrip'],v['leastCoverCm']) for k,v in report.items()])

if __name__=='__main__':
    from r14_liners import apply
    check('r13')
    if '--pictures' in sys.argv:picture('r13')
    apply()
    bpy.context.view_layer.update()
    check('r14')
    if '--pictures' in sys.argv:picture('r14')
