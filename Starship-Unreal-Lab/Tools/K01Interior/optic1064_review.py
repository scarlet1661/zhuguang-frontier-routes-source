"""Verify matched real player frames, and measure the trim, lens and ceiling in ship coordinates."""
import json,re,sys
import numpy as np
from PIL import Image
from accept1038 import root,take
from materials_drape1063_review import comparison


def coordinates(frame,z,centre=(100,-140)):
    name,origin,rot,fov=frame
    number=r'[-+]?[0-9]*\.?[0-9]+'
    eye=np.array([float(v) for v in re.findall(number,origin)])
    pitch,yaw,roll=np.deg2rad([float(v) for v in re.findall(number,rot)])
    assert abs(roll)<1.e-5
    front=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
    right=np.array([-np.sin(yaw),np.cos(yaw),0])
    up=np.cross(front,right)
    yp,xp=np.ogrid[:1080,:1920]
    scale=np.tan(np.deg2rad(fov/2))/960
    x=(xp+.5-960)*scale;y=(540-yp-.5)*scale
    dz=front[2]+x*right[2]+y*up[2]
    t=(z-eye[2])/dz
    return eye[0]+t*(front[0]+x*right[0]+y*up[0])-centre[0],eye[1]+t*(front[1]+x*right[1]+y*up[1])-centre[1]


def survey(tag,zone):
    path,keys,client,stats=take(tag,zone)
    measurements={}
    for frame in keys:
        key=frame[0]
        img=np.asarray(Image.open(path/(key+'.png')).convert('RGB'),dtype=float)
        lum=img@np.array([.2126,.7152,.0722])
        if key=='work-on':
            area=img[450:920,345:1630]
            measurements[key]=dict(mean=float(area.mean()),white=int((area.min(2)>=245).sum()))
            continue
        if key.startswith('wide'):continue
        x,y=coordinates(frame,253.89);r=np.hypot(x,y)
        masks={'core':r<1.60,'shoulder':(r>2.6)&(r<3.12)}
        x,y=coordinates(frame,252.32);r=np.hypot(x,y)
        masks.update(trim=(r>4.83)&(r<5.59),adjacent=(r>7.6)&(r<10.6))
        for deg in (-90,30,150):
            a=np.deg2rad(deg)
            ds=np.hypot(x-5.23*np.cos(a),y+5.23*np.sin(a))
            masks['head'+str(deg)]=(ds>.16)&(ds<.25)
        measurements[key]={k:round(float(lum[m].mean()),2) for k,m in masks.items() if m.any()}
    return keys,client,measurements


if __name__=='__main__':
    old,new,tag=sys.argv[1:]
    keys,client,base=survey('optic64base',old)
    k,c,updated=survey(tag,new)
    assert keys==k and c==client
    compare=[('service-on',(340,60,1580,1040),(570,190,1320,885),'近看灯圈 · 检查螺钉座和发光面从中心到边缘的变化。'),
             ('oblique-on',(470,220,1450,810),(730,355,1190,710),'斜看灯口 · 检查透镜、遮光环及外法兰的实际层次。'),
             ('work-on',(0,130,1920,1070),(380,460,1610,915),'备餐位 · 用同一曝光看台面、水槽和备餐板。')]
    comparison(tag,'optic64base',old,new,compare)
    result=dict(client=client,baseline=base,candidate=updated,zone=new,tag=tag)
    (root/'review/H19-H22'/(tag+'-light.json')).write_text(json.dumps(result,indent=1))
    for key in ('service-on','oblique-on','work-on'):
        print(key,base[key],updated[key])
