"""Read within the real diffuser apertures at identical player eyes and exposure."""
import sys,json
from PIL import Image
import numpy as np
from optic1064_review import coordinates
from accept1038 import root,take
from materials_drape1063_review import comparison


def survey(tag,z):
    p,frames,client,shots=take(tag,z)
    result={}
    for frame in frames:
        k=frame[0]
        if k=='passage':continue
        cx,cy,height,half,width=(300,62,249.25,65.4,3.15) if k=='forward-channel' else (
            (50,-62,249.25,65.4,3.15) if k=='aft-channel' else (0,253,256.76,76.4,5.4))
        x,y=coordinates(frame,height,(cx,cy))
        lum=np.asarray(Image.open(p/(k+'.png')).convert('RGB'))@np.array([.2126,.7152,.0722])
        within=abs(x)<half-3
        ratios=abs(y)/width
        masks={'centre':within&(ratios<.2),'margin':within&(ratios>.73)&(ratios<.88),
               'fixingArea':(abs(x)>half-1.2)&(abs(x)<half+.65)&(ratios<.6),
               'ceilingBeside':within&(abs(y)>width+2.4)&(abs(y)<width+6.)}
        result[k]={n:dict(mean=round(float(lum[m].mean()),2),pixels=int(m.sum()))
                   for n,m in masks.items() if m.any()}
    return result


if __name__=='__main__':
    old,new,tag=sys.argv[1:]
    rows=[('passage',(0,80,1920,1040),(510,185,1318,490),'走廊 · 看四条灯槽在站姿下的亮边和端部。'),
          ('forward-channel',(0,0,1920,1000),(535,287,1360,830),'主通道 · 看灯罩两侧的收光、压花和槽壁。'),
          ('entry-fixing',(0,80,1920,1080),(444,480,1160,977),'入口 · 看灯罩端头、反射边和顶板是否能区分。')]
    comparison(tag,'strip65',old,new,rows)
    before,after=survey('strip65',old),survey(tag,new)
    (root/'review/H19-H22'/(tag+'-light.json')).write_text(json.dumps(dict(before=before,after=after),indent=1))
    for k in after:
        print(k,[(n,before[k][n]['mean'],v['mean']) for n,v in after[k].items() if n in before[k]])
