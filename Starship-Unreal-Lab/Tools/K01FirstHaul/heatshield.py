"""Kestrel drive service access, actual Y/Z section on the 1156 frame.

Keep the forward flange and whole measured hood. The heat exchanger hangs
inside the hood. Two independently liftable metal shields face the crew
platform at the back. A removable insulating sill shields the rear seal.
"""
from forming import *

def close(d,m,T):
    # 1.0 cm shadow clearance. Each rear shield comes off axially; the reach
    # of the fasteners stays above the rolled arch, within the same end web.
    high=[(323,306),(335,313),(399,330),(475,331),(530,319),(601,258),
          (610,243),(610,224)]
    low=[(605,220),(584,232),(532,264),(455,269),(375,246),(329,220),(323,225)]
    cut=poly(high+low)
    face=-.64
    m-=d.die(T(prism(cut,-6.17,1.25)),'toolGrip')
    land=inset(cut,.78)
    d.land(T(prism(land,-6.17,-5.42)),'toolCast')
    # The step stiffens the sheet over the larger inspection opening. A
    # slanting separation lets either half pass the lower fixing in service.
    inside=inset(land,.46)
    for i,(zone,studs) in enumerate([
        (poly([(280,172),(392,172),(469,340),(468,370),(280,370)]),
         [(332.,240.),(332.,302.),(421.,316.),(415.,270.)]),
        (poly([(394,172),(471,340),(471,370),(628,370),(628,172)]),
         [(472.,319.),(457.,279.),(523.,309.),(530.,275.),(599.,236.),(594.,253.)])
    ]):
        cap=inside^zone
        folded=d.die(T(spun(cap,-5.42,face,1.02)),'primer')
        for y,z in studs:
            assert (disc(y,z,2.25)-cap).area()<1e-6,(i,y,z)
            folded=quarter(d,folded,T,y,z,2.17,face,tone='toolSteel',flat=True)
        # A recessed grip approached from below. Finger clearance is in the
        # die itself, with a thin back wall and a folded upper flange.
        grip=(378.,289.) if i==0 else (497.,291.)
        folded=paddle(d,folded,T,*grip,face,23.,9.5)
        d.land(folded)
    # The recessed sill catches the hot lower edge of the two access panels.
    # The same contour stays above the measured arch across all four bends.
    edge=poly([(332,213),(377,238),(456,261.5),(529,256.5),(588,222.5),
               (596,213),(587,217),(527,251.8),(458.5,256.3),(377,233.4),(332,207)])
    m-=d.die(T(prism(edge,-2.1,.88)),'toolGrip')
    pad=inset(edge,.72)
    d.land(T(prism(pad,-2.1,-.31)),'toolBand')
    return m
