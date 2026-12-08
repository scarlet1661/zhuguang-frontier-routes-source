import numpy as np
def pose(n,s,q):
    L=s['ladder'];e=lambda a,b:q.ease(L,a,b);c=e(.40,.62)
    mix=lambda a,b,t:a+(b-a)*t
    vec=lambda x:np.array(x,dtype=float)
    unit=vec([1]*3);angle=9*e(.62,.77);rot=vec([0,0,angle]);R=q.ue_rot_matrix(*rot)
    origin=vec([365,mix(-342.3,-376,c),200])
    def rod(a,b,w):
        d=vec(b)-a;size=np.linalg.norm(d);yaw=np.degrees(np.arctan2(d[1],d[0]));pitch=np.degrees(np.arctan2(d[2],np.hypot(*d[:2])))
        return vec(a),vec([pitch,yaw,0]),vec([size,w,w])
    if n=='Cover':return vec([-83*e(.09,.38),1.25*e(0,.09),0]),vec([0]*3),unit
    if n.startswith('Flight'):
        i=int(n[-1]);stride=sum(89.446*e(.69+.08*j,.84+.08*j) for j in range(i))
        return origin+R@vec([0,-i*mix(2.85,3.9,c),-stride]),rot,vec([1,.64,1])
    if n.startswith('Standoff'):
        i=int(n[-1]);x=(336,394)[i%2];z=196 if i<2 else 107
        return rod(vec([x,-340.7,z]),origin+R@vec([x-365,0,z-200]),.82)
    if n.startswith('Step'):
        j=int(n[-1]);pin=n.startswith('StepPin');i=j//2 if pin else j
        y=mix([-344.0,-345.2,-343.5,-329][i],[-358.588,-358.392,-358.195,-341.829][i],c)
        h=[220,247,274,300][i];z=h+(2.5*(1-c) if i==0 else 0)
        if pin:
            x=(339,391)[j%2];return rod(vec([x,[-340.7,-340.7,-336.9,-321.7][i],h]),[x,y,z],.58)
        return vec([365,y,z]),vec([0,0,mix(41 if i==3 else 15 if i==0 else 0,91,e(.62,.82))]),unit
    if n.startswith('GripStem'):
        j=int(n[-1]);i=j//2;x=(329,401)[i];y=(-309,-266)[j%2];z=(306.6,305.37)[i]+6.9*(j%2)
        return rod(vec([x,y,z-3.1]),[x,y,z+3.25+73*e(.49,.84)],1.08)
    if n in ('HandL','HandR'):
        i=n=='HandR'
        return vec([(329,401)[i],-309,(306.6,305.37)[i]+73*e(.49,.84)]),vec([0]*3),unit
    return None
