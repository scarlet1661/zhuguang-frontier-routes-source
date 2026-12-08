"""Sweep one folded brow across the two shoulders; retain the installed jamb ends."""
import numpy as np
from K01Canopy851.model import build as old
frame=old.door.frame

def position851(pt):
    sign=np.array([1.,1 if pt[1]>=0 else -1,1.])
    u,v,d=old.inverse@(pt*sign-old.origin)
    if not (old.us[0]<u<old.us[-1] and old.vs[0]<v<old.vs[-1] and old.depth_knots[0]<d<old.depth_knots[-1]):
        return pt
    i=np.searchsorted(old.us,u)-1;j=np.searchsorted(old.vs,v)-1
    a=(u-old.us[i])/(old.us[i+1]-old.us[i])
    b=(v-old.vs[j])/(old.vs[j+1]-old.vs[j])
    if b<a:
        offset=(1-a)*old.delta[i,j]+(a-b)*old.delta[i+1,j]+b*old.delta[i+1,j+1]
    else:
        offset=(1-b)*old.delta[i,j]+(b-a)*old.delta[i,j+1]+a*old.delta[i+1,j+1]
    fade=np.interp(d,old.depth_knots,[0,1,1,0])*np.clip((pt[2]+.862*pt[0]-187.4-.862*799+30)/26,0,1)
    return pt+sign*offset*fade

def sections(configuration, support):
    instance=frame.Windshield()
    rings=[]
    instance.formed_sweep=lambda points,slots,side:rings.extend([np.array(points),slots,side])
    instance.brow()
    source,slots,side=rings
    out=source.copy()
    for i,section in enumerate(source):
        for j,p in enumerate(section):
            pt=position851(p)
            span=abs(pt[1])+.16*(pt[0]-799)
            h=np.interp(pt[2],[configuration.ZMIN,198,212,283,configuration.ZMAX],[0,.42,1,1,0])
            x0=np.interp(span,configuration.stations,configuration.old_x)
            a=np.interp(pt[0]-x0,[-70,-13,3,105],[0,1,1,0])
            out[i,j]=pt+a*h*np.array([np.interp(span,configuration.stations,configuration.dx),0,np.interp(span,configuration.stations,configuration.dz)])
    # Fair the lip and all folds from the central crown into the jamb. The
    # inner and outer corners use the same span parameter, so the painted
    # fascia keeps its section where the glazing bar meets its underside.
    y=source[:,0,1]
    fair=out.copy()
    for side_sign in [-1,1]:
        section=np.where((y*side_sign>=-.01)&(y*side_sign<=261))[0]
        order=section[np.argsort(y[section]*side_sign)]
        q=y[order]*side_sign
        anchors=[np.argmin(abs(q-n)) for n in [0,110,242,260]]
        for j in range(10,17):
            for axis in (0,2):
                fair[order,j,axis]=np.interp(q,q[anchors],out[order[anchors],j,axis])
            # The leading fold overlaps the existing seal; the mullion dies
            # into its underside. The dark roof-side return stays bedded.
            depth=np.interp(j,[0,9,11,15,16,17],[0,0,.8,1,1,0])
            amount=np.interp(q,[0,110,165,205,242,260],[2,2,9,12,6,0])*depth
            fair[order,j,0]+=amount
            fair[order,j,2]-=.64*amount
        # Bed the entire painted crown above the existing cowl. A fair
        # curve through free space alone can dive under the white hood
        # at the return. Sample each crest across the width of the cap.
        for j in range(10,12):
            lifts=[]
            for row in order:
                x,y0,z=fair[row,j]
                hit=support.ray_cast((x,y0,340),(0,0,-1),170)[0]
                lifts.append(max(0.,hit.z+1.6-z) if hit is not None else 0.)
            lifts=np.array(lifts)
            envelope=np.max(lifts[:,None]-.13*abs(q[:,None]-q[None,:]),axis=0)
            fair[order,j,2]+=np.maximum(envelope,0.)*np.interp(q,[0,240,260],[1,1,0])
        # Define the entire exposed front return off the actual glass crown.
        # This keeps the thickness of the fold constant at the junction. A
        # lip derived from the old hood's scallop still casts a kink here.
        for j,forward,rise in [(11,-8.,13.),(12,1.,9.),(13,7.,4.),
                                (14,9.,1.),(15,9.2,-3.8),(16,8.8,-5.6)]:
            lateral=abs(out[order,15,1])
            crown=np.maximum(0.,1.-(lateral/242.8)**2)
            blend=np.interp(q,[0.,232.,242.,260.],[1.,1.,.78,0.])
            desired=out[order,j].copy()
            desired[:,0]=770.1+20.*crown+forward
            desired[:,2]=239.6+10.*crown+rise
            fair[order,j]+=(desired-fair[order,j])*blend[:,None]
    slots=list(slots)
    slots[14]=frame.PRESS
    return fair,slots,side

def create(configuration, support):
    fair,slots,side=sections(configuration,support)
    instance=frame.Windshield()
    instance.mesh=old.io.Surface()
    frame.Windshield.formed_sweep(instance,fair,slots,side)
    return instance.mesh
