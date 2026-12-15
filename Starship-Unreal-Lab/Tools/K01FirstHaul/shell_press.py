"""K-01 service finish. Keep visible hardware, not a second set printed on the hull.
Same fixed shells, position/roughness/stamp projection and pivots as carrier99.
"""
from contextlib import contextmanager
import numpy as np
from kiln import HERE,OUT,issue,digest
import carrier_cook
import hullpaint as h
from hullpaint import (SILT,SAGE,REED,CLAY,BONE,IVORY,MILK,SEAL,IRON,ALLOY,SLATE,GRIP,INK,WELL,
                       RAIN,EDGE,GOLD,HONEY)
def row(d,start,end,interval=53,r=.86):
    # Heads are confined to edge flanges. Large covers retain physical clasps.
    d.studline(start,end,interval,r)
def land(d,trace,f=.67):
    # A hem runs beside a lap, avoiding a black line through the shoulder.
    d.stroke([(x,y-1.4*f) for x,y in trace],SILT,2.9*f,132)
    d.stroke(trace,(112,111,102,157),1.19*f,88)
def label(d,x,z,word,width=19,height=4,tone=INK):
    d.code(word,x,z,width,height,tone)
def body(d):
    port=d.view==1
    # The wear rail is replaceable in lengths. No catch printed on a moving flap.
    d.poly([(-1210,-19),(-146,-19),(-101,12),(613,12),(638,-10),(876,-10),
            (926,9),(1100,10),(1100,-152),(-1210,-152)],SLATE)
    for a,b in ((-956,-773),(-767,-603),(-597,-410),(-404,-207)):
        d.stroke([(a,-13),(a+9,-6),(b,-6)],CLAY,19)
        for x in [a+18,b-15]:d.coin(x,-6,1.51)
    d.stroke([(149,7),(258,7),(275,-10),(523,-10),(548,7),(852,7)],IRON,6.8,108)
    for x,z in [(270,42),(517,42),(637,32),(853,33)]:
        d.seam([(x,z-16),(x,z+10),(x+11,z+18)],scale=.67)
        for a in [-9,10]:d.coin(x+a,z,1.18)
    # Service division at the forward frame and nose skid. The RCS nozzle and
    # pressure window have their own machined rims; do not cap them in paint.
    land(d,[(655,58),(655,177),(666,188),(690,188)],1.18)
    row(d,(709,82),(790,82),36)
    d.stroke([(707,72),(818,72)],SILT,5.1)
    land(d,[(695,163),(720,163),(865,91)],.81)
    d.poly([(638,59),(660,59),(699,41),(839,41),(851,30),(706,30),(668,46),(638,46)],BONE)
    # Cool-to-hot break on the metallic exhaust shroud.
    d.stroke([(-946,17),(-946,172),(-922,196)],RAIN,8)
    land(d,[(-939,17),(-939,166),(-917,188)],1.14)
    for z in (62,146):d.coin(-951,z,1.56,True)
    label(d,-980,168,'高温',15,6)
    # The pressure cell is inside the stepped aft apron. Below its lip the
    # pump and external ladder hatch already have real seams, no painted lock.
    land(d,[(-901,220),(-831,220),(-810,235),(-744,235)],.94)
    land(d,[(-746,235),(-477,235),(-443,253)],.78)
    row(d,(-711,241),(-517,241),61,.92)
    land(d,[(-397,244),(-377,228),(-269,228),(-229,183),(-229,52),(-205,26),(-176,26)],1.)
    if port:
        # Mark the fixed sill below the real fluid connection.
        label(d,-777,34,'冷却',14,5,SEAL)
        d.stroke([(-833,31),(-800,31)],GOLD,4)
    else:
        # Keep the circular pump surround, pickup and centre lever readable.
        land(d,[(-176,5),(-176,199),(-164,227)],.91)
        d.stroke([(-201,132),(-201,154)],BONE,4)
    # Glazing ends at 638. The forward bulkhead and real pressure jamb
    # locate the sheets, at fixed ship X. The ship ID is readable from a pier.
    land(d,[(638,70),(638,205),(650,221),(650,310)],1.12)
    d.stroke([(634,75),(634,182)],BONE,5)
    if not port:
        # No invented service door. Keep the amber rail uninterrupted over
        # the passenger accommodation and stop clear of the nozzle surround.
        d.poly([(156,247),(172,267),(193,267),(193,144),(176,122),(156,122)],BONE)
        land(d,[(164,88),(164,249),(188,277),(390,277),(421,308),(421,339)],.97)
        row(d,(208,270),(366,270),54)
        d.code('K-01',254,195,86,31,(67,72,69,147))
        d.poly([(177,150),(201,150),(225,136),(611,136),(611,126),(222,126),(198,140),(177,140)],GOLD)
        land(d,[(171,95),(198,95),(222,110),(550,110),(575,89),(632,89)],.92)
        row(d,(249,104),(532,104),62)
        land(d,[(-110,302),(-96,311),(88,311),(112,295)],.85)
        # The outer handle sees glove contact at the finger pocket, not at the lintel.
        land(d,[(421,306),(421,169),(397,146),(397,136)],.94)
        row(d,(427,182),(427,264),51)
    else:
        land(d,[(-147,95),(-147,258),(-121,280),(292,280),(313,261),(313,104)],1.04)
        land(d,[(151,104),(151,246),(174,267),(174,337)],.9)
        row(d,(-99,273),(106,273),66)
        d.code('K-01',234,195,86,31,(67,72,69,147))
        d.poly([(-150,109),(126,109),(159,126),(304,126),(304,136),(154,136),(124,119),(-150,119)],GOLD)
        land(d,[(-138,80),(131,80),(165,101),(303,101)],.94)
        row(d,(170,94),(294,94),50)
        # Only this side has the fixed ladder slot X326..404.
        d.stroke([(415,132),(558,132),(602,111),(633,111)],GOLD,9)
        land(d,[(412,270),(440,282),(534,282),(549,299)],.9)
        row(d,(426,114),(543,114),51)
        d.stroke([(308,280),(399,280)],SILT,6)
        d.box(-25,46,180,14,BONE,cut=5)
        for x in [-98,48]:d.coin(x,46,1.35)
    # Lap at the shoulder flanks, clear of all moving hatches and bevels.
    for x in [465,610]:d.coin(x,83,1.04)

def roof(d):
    for sign in (-1,1):
        def edge(points,g=.91):land(d,[(x,y*sign) for x,y in points],g)
        # The paired hot surrounds and the centre access cover keep their real
        # flush fasteners. The clear land between ducts is the access route.
        edge([(-1102,311),(-1091,364),(-1094,514),(-1074,536),(-1074,623)])
        edge([(-923,626),(-904,603),(-904,412),(-869,376),(-855,313)])
        row(d,(-912,435*sign),(-912,569*sign),57,1.46)
        label(d,-1013,558*sign,'高温',17,7)
        edge([(-854,264),(-851,306),(-427,302),(-408,282)])
        edge([(-779,375),(-757,505),(-724,530),(-521,464),(-483,420)])
        row(d,(-712,514*sign),(-552,454*sign),51,1.24)
        edge([(-794,0),(-793,169),(-769,203),(-620,203),(-561,186),(-507,126)])
        row(d,(-737,213*sign),(-621,213*sign),43,1.12)
        edge([(-425,0),(-425,132),(-460,165),(-480,210),(-603,261),(-651,338)])
        edge([(-148,0),(-148,105),(-128,126),(-128,295),(-110,311)])
        # Keep the real louvre frame as the legible edge. No fake slots on it.
        for x in (-412,-141):row(d,(x,157*sign),(x,274*sign),42,1.11)
        # The recessed side cover has a hot nozzle and two *actual* latches.
        # No nested service hatch, stripe or footsteps inside the hot zone.
        edge([(164,347),(164,318),(123,272),(123,155),(159,121),(427,121),(464,109),(617,109)])
        row(d,(222,319*sign),(420,319*sign),56)
        edge([(590,22),(590,170),(606,186),(606,284),(637,319)])
        label(d,404,153*sign,'喷口',14,5)
        # The real ladder walkway lives near -Y, below. Never print a second ladder exit.
        edge([(123,155),(150,93),(557,93),(590,71)])
    land(d,[(391,-93),(391,-34),(405,-20),(405,20),(391,34),(391,93)],.82)
    row(d,(401,-45),(401,45),45,1.09)

def stern(d):
    # The inset rear service panel and hardware are real. Frame their lands
    # without drawing a smaller fake panel around the identification text.
    land(d,[(-151,212),(-139,225),(139,225),(151,212)],.78)
    land(d,[(-151,93),(-139,80),(139,80),(151,93)],.78)
    for side in (-1,1):
        d.stroke([(side*196,94),(side*196,211)],EDGE,5.4,132)
        row(d,(side*163,91),(side*163,208),49,1.33)
        label(d,side*133,286,'高温',16,6,SEAL)
        d.stroke([(side*219,261),(side*254,278),(side*315,283)],CLAY,5)
        land(d,[(side*205,235),(side*240,251),(side*312,256)])
    # Visible to the team approaching from behind. Capacity is not live free space.
    label(d,0,151,'K-01',79,27,SILT)
    d.stroke([(-58,105),(58,105)],(174,137,74,143),2.6)
def nose(d):
    # Wear at the joint of the lower shield. No vent or false hitch.
    for s in (-1,1):
        land(d,[(48*s,-12),(91*s,-12),(113*s,14),(162*s,29),(195*s,56)],.84)
        row(d,(132*s,25),(180*s,46),35,.99)
        d.stroke([(382*s,8),(451*s,16),(564*s,16)],REED,8)
def keel(d):
    # Nominal gear centres x=561 y=+/-180 and x=-802 y=+/-340.
    # Keep the belly's middle clean for the moving cargo platform.
    d.box(-200,0,2500,1360,(65,71,71,167))
    for s in (-1,1):
        for y in (384,501):
            land(d,[(-1108,s*y),(-959,s*y),(-680,s*(y-106)),(-580,s*(y-147))],1.78)
        d.stroke([(-611,s*304),(-441,s*304)],EDGE,17,95)
        land(d,[(-703,s*280),(-630,s*245),(-245,s*245),(-163,s*315),(308,s*315),(380,s*245)],1.8)
        row(d,(-619,s*256),(-255,s*256),81,1.58)
        land(d,[(378,s*245),(378,s*77),(523,s*77)],1.55)
        d.stroke([(399,s*93),(432,s*93)],(102,107,104,134),6)
        d.stroke([(-1061,s*280),(-732,s*182)],GRIP,26)
        row(d,(-1032,s*280),(-748,s*195),68,1.32)
        land(d,[(-1010,0),(-1010,s*58),(-974,s*94),(-886,s*94)],1.45)

def service_finish(painter,ch,view):
    skin,data=painter(ch,view)
    if view not in (1,2):return skin,data
    # At contact points the same coating gets gently polished, not another
    # metal sticker. The grab bar occupies X 134.4..146 and height 109.55..150.45.
    # Paint protection on E2-A is separate from the moving centre lever.
    y,x=np.ogrid[:skin.shape[0],:skin.shape[1]]
    u=x.astype('f')/h.TILES[view][2]+h.PLAN[view][4]
    z=h.PLAN[view][5]-y.astype('f')/h.TILES[view][2]
    cast=np.where((skin[:,:,3]>89)&(data[:,:,3]>0),1.,0.).astype('f')
    areas=[(-383,169,10,8),(-292,171,9,8)] if view==1 else [(140.,130.,10.,31.),(-359,169,10,8),(-268,171,9,8)]
    polish=np.zeros(cast.shape,dtype='f')
    for a,b,c,d in areas:
        polish+=np.clip(1-((u-a)/c)**2-((z-b)/d)**2,0,1)**2
    mask=polish*cast
    rough=skin[:,:,3]
    before=rough.copy()
    rough[:]=np.maximum(rough.astype('f')-mask*34,np.minimum(before,87)).astype('uint8')
    assert not np.any((before<82)&(rough!=before))
    return skin,data

@contextmanager
def sheet_set():
    # The base painter and both of its inputs remain byte-for-byte reproducible
    # for carrier99. Scope the alternate drawings to this offline export only.
    old=h.flank,h.dorsal,h.fore,h.tail,h.belly
    oldpanel=h.panel
    try:
        h.panel=lambda ch,j:service_finish(oldpanel,ch,j)
        h.flank,h.dorsal,h.fore,h.tail,h.belly=body,roof,nose,stern,keel
        yield
    finally:
        h.panel=oldpanel
        h.flank,h.dorsal,h.fore,h.tail,h.belly=old

def inputs():
    return dict(**carrier_cook.inputs(),**{'shell_press.py':digest(HERE/'shell_press.py')})
def prepare(root):
    with sheet_set():return carrier_cook.setup(root)
def cook():
    issue('coat-'+digest(HERE/'shell_press.py')[:12],984,'FirstHaulCarrier','K01_CARRIER',
        inputs,prepare,carrier_cook.ASSETS,dict(plates=carrier_cook.ASSETS,
        asset='/Game/FirstHaulCarrier/M_Carrier',canvas=[4096,4096]))
if __name__=='__main__':cook()
