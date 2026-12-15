"""Change the silhouette of the hull itself, preserving the pressure datum,
visor, hatch, aft engine axes, jets, stowed lift and landing mechanism.
Nearly developable skins are split along the true bend before being formed.
"""
from rib_loft import *
from presswork import *
from dataclasses import replace
CONTROLLED=PARTS+HARD[:2]
def bend(P,style):
    x,y,z=P.T
    l=np.abs(y)
    d=-x
    slim=style=='tern'
    def ramp(a,b,t):return smooth((t-a)/(b-a))
    def ease(r,a,b,c,d):return ramp(a,b,r)*ramp(d,c,r)
    # Pull the whole die beyond the glazing. No change at the brace or
    # at a panel seam. All stand-off, seals and embedded rub strips follow.
    nr=np.clip((x-922.)/148.,0,1.08)
    mid=ease(x,411,718,840,1018)*ramp(236,316,l)*ramp(146,67,z)
    cheek=ease(x,420,507,555,752)*ramp(303,342,l)*ramp(236,167,z)*ramp(-40,36,z)
    dy=mid*(24. if slim else 45.)+cheek*(16. if slim else 32.)
    dy+=nr*(l/160.)*(4. if slim else 47.)
    dx=nr*(113. if slim else 39.)+mid*(10. if slim else 6.)
    dz=nr*((-35. if slim else 17.)*ramp(115,-68,z)+(-12 if slim else 1))
    # A pressure skin beneath the service rail. Stop short of the ladder
    # recess on port. The inboard section never enters the personnel route.
    dx+=0.
    # Vertical displacement at a section is measured from the engine bed.
    # Move the attached returns and joints by the same function.
    free=ease(d,157,468,663,986)
    edge=ramp(333,425,l)
    shoulder=free*edge
    flank=ramp(250,485,l)*ease(d,189,389,718,955)
    h=ramp(48,287,z)
    swell=ramp(175,350,z)
    vy=shoulder*(1. if slim else 1.65)*(38.*h+11.)
    ankle=free*ramp(311,471,l)*ramp(-74,24,z)*ramp(228,130,z)
    vy+=ankle*(8. if slim else 34.)
    dy+=vy
    if slim:
        dz+=31.*ease(d,231,489,706,1048)*ramp(315,476,l)*swell
        dz+=18.*ease(d,430,723,857,1108)*ramp(330,491,l)*swell
    else:
        dz+=99.*ease(d,237,595,802,1130)*ramp(326,459,l)*swell
        dz+=26.*ease(d,250,489,930,1139)*ramp(338,543,l)*ramp(151,303,z)
    return P+np.column_stack([dx,dy*np.sign(y),dz])

def transformed(p,n,style):
    # The cofactor handles nonuniform scale and shear on the surface.
    delta=.025
    a,b,c=[(bend(p+d,style)-bend(p-d,style))/(2*delta) for d in np.eye(3)*delta]
    return unit(n[:,:1]*np.cross(b,c)+n[:,1:2]*np.cross(c,a)+n[:,2:]*np.cross(a,b))

def shape(s,style):
    p=bend(s.p,style)
    touched=np.any(p!=s.p,axis=1)[s.idx].any(axis=1)
    if not touched.any():return s
    n=s.n.copy()
    n[touched]=transformed(s.xyz[touched,::-1].reshape(-1,3),n[touched].reshape(-1,3),style).reshape(-1,3,3)
    return replace(s,p=p,n=n)

def fixed():
    return {k.name:k for k in [*frames().values(),*stays()]}

def study():
    all=fixed()
    common={s.name for s in all.values() if all_equal(s.p)}
    main=[s for s in all.values() if s.name not in common or s.name in CONTROLLED]
    print("Forming:",[s.name for s in main])
    return {'base':main,'hardware':[s for s in all.values()if s.name in common and s.name not in CONTROLLED],
        **{kind:[shape(s,kind)for s in main]for kind in ['tern','kite']}}
def all_equal(p):return np.array_equal(p,bend(p,'kite'))
if __name__=='__main__':stand(study())
