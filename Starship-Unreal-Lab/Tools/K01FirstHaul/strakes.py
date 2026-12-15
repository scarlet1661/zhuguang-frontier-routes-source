"""Red Kestrel design studies. Same interface to the pressure vessel,
side hatch, nose glass, landing cassette, service ladder and drive mouths.
"""
from rib_loft import *
from presswork import *
# x, root Y, crest Y, crest Z, outer chine Y/Z, inboard seat Z.
# The full width of an access bay is left between the movable dog and the rib.
SWEEP=[
[-168,330,353,313,374,286,304],
[-203,328,376,328,407,286,314],
[-290,326,409,347,455,286,317],
[-534,320,484,375,569,281,336],
[-765,310,532,388,648,276,343],
[-932,304,554,391,665,275,348],
[-1044,309,543,384,651,275,343],
[-1092,330,516,362,619,271,329],
[-1126,361,475,332,575,271,291]]
SEPARATE=[
[-171,331,353,312,374,288,303],
[-205,333,376,338,422,275,311],
[-315,335,443,382,518,265,310],
[-432,331,522,409,604,263,314],
[-533,330,557,422,635,266,322],
[-785,324,574,426,657,261,330],
[-1018,315,578,420,664,249,337],
[-1093,329,552,405,643,241,326],
[-1148,357,521,354,588,221,282]]
def shoulders(kind,hand):
    air=kind=='tern'
    lines=SWEEP if air else SEPARATE
    # The inside lip receives the centre service gallery. Both skins fold
    # over a darker heat jacket. Its lower return meets the fixed shroud.
    def yoke(i,h,z,o,q,a):
        reach=h-i
        out=o-h
        return [(i,a-41),(i,a-1),(i+reach*.065,a+3),(i+reach*.18,z-9),
            (i+reach*.30,z-2),(h,z),(h+out*.26,z-(z-q)*.13),
            (o,q),(o-1,q-6),(o-.24*out,q-12),(o-.37*out,q-28),
            (i+.36*reach,q-43)]
    yield right('Return',lines,yoke,['rim','deep','rim','web','primer','primer','primer','web','deep','rim','rim','rim'],hand,31,[1,1,1,2.5,3,3.6,3.2,2.1,1,.8,1,1.8],['web','rim'])
    # Lift-out thermal leaf. It stays below the highest crown. Gas jets
    # are mounted in the parent skin inboard of this gallery.
    pairs=([[-267,-362,-627,-697],[-705,-777,-899,-1006]] if air
           else [[-275,-390,-518,-602],[-610,-692,-980,-1051]])
    arr=corner(lines,31)
    for j,bounds in enumerate(pairs):
        pts=[]
        for ix,x in enumerate(bounds):
            i,h,z,o,q,a=interp(arr[::-1],x)
            d=h-i
            cen=i+d*(.57 if air else .59)
            span=d*(.29 if air else .315)*([.31,.97,1.,.83] if j==0 else [.83,1,.97,.55])[ix]
            pts.append([x,cen-span,cen+span,z,span])
        # Pins on the inner and outer press flanges sit in the channel
        # between the leaf and the saddle.
        def face(left,right,z,w):
            return [(left,z-14),(left,z+2),(left+w*.13,z+5),
                    (right-w*.13,z+6),(right,z+1),(right,z-12)]
        c='jade' if air else ('web' if not j else 'jade')
        yield right('Exchanger'+str(j),pts,face,['rim',c,c,c,'rim','rim'],hand,13,.85,['rim','rim'])

# Pressure wall to the turned lower bow. Both side rails stop outside
# the actual pocket of the boarding steps and the small service hatch.
FWD=[
[148,352,377,22,64],
[206,344,395,9,96],
[364,336,407,4,103],
[496,327,397,4,122],
[597,316,386,2,121],
[678,305,370,0,117],
[804,277,343,-6,106],
[884,258,319,-9,98],
[946,220,294,-14,85],
[1056,124,209,-18,67],
[1102,92,163,-14,48]]
WORK=[
[149,352,377,22,64],
[195,346,394,10,87],
[369,335,399,-16,96],
[523,320,388,-25,97],
[658,310,368,-30,93],
[815,274,343,-39,83],
[924,236,319,-48,78],
[1070,118,232,-48,57],
[1128,82,177,-43,48]]
def forward(kind,hand):
    air=kind=='tern'
    guide=FWD if air else WORK
    if hand==-1:guide=guide[3:]
    def chine(i,o,k,z):
        w=o-i;h=z-k
        return [(i,k+2),(i,z-3),(i+.30*w,z),(i+.67*w,z-h*.15),(o,z-h*.40),
            (o,z-h*.74),(o-.21*w,k),(i+.27*w,k-10)]
    yield right('HeadRail',guide,chine,['rim','primer','primer','primer','primer' if air else 'jade','web' if air else 'jade','rim','rim'],hand,21,2.,['web','web'])
    # Stepped hull immediately under the pressure window, upper face stays
    # below the clear aperture. B keeps a darker forged curb.
    if hand>0:
        wall=[[162,346,361,70,173],[214,343,372,66,241],[435,323,370,70,181],[510,315,358,76,143],[553,313,343,75,105]]
        def side(i,o,k,z):
            w=o-i;h=z-k
            return [(i,k-8),(i,z-5),(i+.6*w,z),(o,z-h*.17),(o,k),(i+.6*w,k-7)]
        yield right('Cradle',wall,side,['web','web','web','jade'if air else 'primer','rim','rim'],hand,20,2.,['web','web'])
    # The undercarriage guard is segmented at the mid-deck lift.
    if hand<0:
        sidecar=[[164,347,387,-12,45],[219,337,398,-22,48],[366,320,398,-19,63],[502,310,369,-11,83]]
        yield right('PortRail',sidecar,chine,['rim','web','primer','primer','primer','rim','rim','rim'],hand,19,1.8,['web','web'])

def brow(kind):
    air=kind=='tern'
    rows=[[938,149,131,50],[996,136,104,16],[1062,111,77,-14],[1091,99,59,-14],[1103,94,52,-9]] if air else [
           [931,159,134,59],[975,169,113,9],[1082,164,74,-42],[1128,141,57,-37]]
    def turn(xs,i,t,b):
        a=[(0,t),(i*.76,t-1),(i,t-15),(i,b+8),(i*.93,b)]
        return [(xs,y,z)for y,z in a]+[(xs,-y,z)for y,z in a[:0:-1]]
    yield loft('Brow',[turn(*r)for r in corner(rows,5)],
                ['jade','web','primer','rim','rim','rim','primer','web','jade'],1.4,['rim','rim'])

def build(kind,frameset):
    yield from frameset.values()
    for side in [-1,1]:
        yield from shoulders(kind,side)
        yield from forward(kind,side)
    yield from brow(kind)

def study():
    fixed=frames()
    return dict(base=fixed.values(),hardware=stays(),**{k:build(k,fixed)for k in ('tern','kite')})
if __name__=='__main__':stand(study())
