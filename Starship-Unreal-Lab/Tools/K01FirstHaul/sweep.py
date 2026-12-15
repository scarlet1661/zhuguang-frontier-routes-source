"""Full-length architecture pass. The service envelope is expressed in hull cm.
The same sections drive both the web stand and release geometry.
"""
from pinion import rail,aerofoil,sides
from press_die import *
from rib_loft import stand,frames,stays
from functools import lru_cache

# Landed: z=0 is the boarding threshold. Both bows start on the dry side
# of the access corridor; lower webs leave the original RCS cups untouched.
def bowframe(wide):
    yield rail('Sheer',[
        [422,323,16,170,42,12,1],[501,351,40,183,25,19,7],
        [682,352,69,154,-18,24,12],[761,330,92,147,-35,32,9],
        [850,319,98,101,-57,37,6],[945,290,75,70,-63,25,5],
        [1022,252,57,50,-58,18,6],[1087,234,41,23,-46,16,2]],
        'rim','jade','deep',edge=3,cut=17)
    if not wide:
        yield rail('SplitForebody',[
           [455,344,27,142,33,17,3],[553,380,72,167,-34,41,16],
           [733,397,129,161,-64,59,6],[830,399,156,119,-73,52,17],
           [910,403,157,83,-81,46,12],[1023,400,152,54,-94,37,9],
           [1117,394,146,29,-100,48,6],[1209,379,133,23,-102,42,7],
           [1390,340,103,19,-96,29,4],[1489,315,77,14,-77,26,3],
           [1512,309,61,8,-66,21,2]],'primer','primer','rim',edge=4.1,cut=18)
        yield rail('BufferShoe',[
           [1020,404,101,-10,-63,27,2],[1221,386,132,-20,-109,36,9],
           [1410,343,105,-13,-105,28,7],[1534,310,71,-11,-83,18,4],
           [1550,303,51,-24,-70,10,2]],'deep','rim','deep',cut=12,edge=2.6)
    else:
        yield rail('Clipper',[
           [438,339,18,123,51,13,2],[519,350,105,178,-10,43,17],
           [667,315,135,162,-46,52,8],[807,272,130,132,-62,58,7],
           [931,218,133,90,-79,47,4],[1072,164,115,68,-89,45,7],
           [1182,123,96,47,-73,40,3],[1276,97,75,27,-57,37,3],
           [1306,89,59,20,-45,27,1]],'jade','primer','rim',edge=4.1,cut=13)

def beak():
    yield rail('Whaleback',[
       [920,0,131,28,-52,43,10],[1024,0,180,72,-72,31,8],
       [1060,0,187,79,-75,33,8],[1163,0,189,58,-80,37,10],
       [1314,0,151,26,-56,35,2],[1347,0,118,12,-39,24,4]],
       'rim','primer','deep',edge=4,cut=10)

# Folded sections flank a common aft keel. The lower opening is cast
# around the existing two engine beds, not a pair of thrusters on a wing.
def apron():
    yield rail('AftLoadBridge',[
       [-1234,0,93,305,267,31,0],[-1165,0,145,366,249,43,8],
       [-1015,0,193,418,260,53,11],[-693,0,236,451,290,72,8],
       [-558,0,241,440,314,57,8],[-469,0,199,407,344,48,4],
       [-410,0,154,367,329,30,4]],'web','jade','rim',edge=4,cut=16)
def cupped():
    q=D('CastEngineYoke')
    shape=q.stamp(rail('AftCarapace',[
      [-1392,475,102,258,189,41,10],[-1337,479,143,304,109,60,15],
      [-1180,479,188,374,45,58,21],[-1050,465,216,417,12,73,30],
      [-869,433,246,451,41,73,30],[-679,404,219,447,218,63,21],
      [-521,391,181,413,247,62,11],[-363,398,95,358,251,37,9],
      [-227,377,45,325,262,24,4],[-158,354,23,313,280,17,4]],
      'web','primer','rim',edge=4.2,cut=14))
    # No material in the bell, lateral exhaust or top vernier keep-outs.
    X=align((0,470,78),(0,1,0),(0,0,1),(1,0,0))
    side=align((0,0,0),(1,0,0),(0,0,1),(0,1,0))
    shop=q.die(X(prism(disc(0,0,151,84),-1510,-780)),'rim')
    top=prism(disc(-981,265,56,32),305,552)
    slit=side(prism(poly([(-1119,73),(-1073,229),(-936,251),(-793,133),(-707,-40),(-1158,-40)]),576,1003))
    shape=shape-shop-q.die(top+slit,'deep')
    q.land(shape)
    yield q.result()

def forks():
    # Dual-girder ship. Paired shoulders broaden behind the boarding jamb
    # and return into the engine arches. The open channel is the lateral jet.
    yield rail('UpperSponson',[
      [-1482,617,34,235,166,26,0],[-1394,636,68,314,147,39,4],
      [-1212,637,102,392,189,44,18],[-1074,632,125,424,259,52,29],
      [-889,586,149,439,256,63,28],[-727,536,142,412,217,51,21],
      [-588,484,118,399,233,47,15],[-394,413,87,356,247,46,6],
      [-143,356,26,305,261,22,4]],'jade','jade','rim',edge=4.4,cut=19)
    yield rail('LowerSponson',[
      [-1445,606,22,72,-41,21,1],[-1306,649,68,107,-86,47,11],
      [-1174,675,71,158,-107,39,18],[-1089,684,71,129,-100,36,17],
      [-978,685,66,77,-84,34,15],[-871,656,61,76,-67,31,14],
      [-789,603,47,61,-53,23,11],[-664,543,26,41,2,19,8]],
      'rim','primer','deep',edge=4.4,cut=9)
def wing():
    yield aerofoil('DeltaShell',[
        [307,-368,-801,323,103,188,122,14],
        [392,-148,-1032,270,127,296,121,34],
        [484,-232,-1131,199,155,322,127,43],
        [582,-338,-1165,178,161,334,169,51],
        [689,-440,-1194,207,121,306,185,35],
        [884,-670,-1242,216,92,247,176,30],
        [990,-820,-1264,215,68,177,136,16],
        [1153,-1041,-1344,186,68,129,79,9],
        [1235,-1155,-1361,158,54,82,61,7],
        [1263,-1219,-1346,152,36,46,36,6]
        ],['rim','web','primer','primer','jade','rim','deep','rim','deep','rim'],edge=3.7,cut=16)
    yield rail('DeltaTip',[
       [-1495,1218,19,263,189,16,8],[-1424,1219,39,264,144,19,12],
       [-1325,1221,51,251,122,26,9],[-1164,1210,63,235,134,33,12],
       [-1079,1178,43,222,173,28,12],[-984,1113,18,217,191,10,4]],
       'jade','jade','rim',edge=3,cut=10)

def cabin(wide):
    q=D('Crown')
    bar=q.stamp(rail('DoorLintel',[
       [-415,399,53,361,253,26,4],[-253,371,47,339,254,21,11],
       [-176,352,46,327,260,22,12],[-110,346,49,320,276,22,9],
       [99,345,46,316,276,24,9],[190,340,44,321,217,18,16],
       [292,335,33,315,219,14,12],[443,332,26,306,193,13,8],
       [525,314,25,290,193,17,7],[567,309,15,271,208,13,3]],
       'primer','primer','rim',edge=2.6,cut=17))
    q.land(bar)
    yield q.result()
    yield rail('CabinFlank',[
       [146,347,10,226,56,9,1],[194,358,43,288,34,24,9],
       [347,355,57,293,18,33,16],[493,349,67,272,-3,51,16],
       [554,342,59,188,-21,32,19],[666,352,57,144,-31,34,11],
       [793,322,48,96,-38,26,8],[892,288,31,59,-32,19,4]],
       'jade','primer','rim',edge=3.5,cut=12)
def backbone(wide):
    # Exhaust-free bridge running between roof hatches.
    yield rail('Keel',[
      [-392,0,45,365,335,19,1],[-257,0,52,371,324,27,1],
      [-217,0,81,361,301,38,1],[-139,0,92,347,311,42,4],
      [18,0,121,346,292,54,6],[342,0,197,363,297,49,7],
      [471,0,225,362,271,54,8],[594,0,210,329,253,63,7],
      [731,0,197,276,229,66,4],[766,0,156,249,228,34,1]],
      'jade','primer'if wide else 'jade','rim',edge=3.6,cut=9)
def ensemble(wide):
    for part in (*bowframe(wide),*cupped(),*(wing() if wide else forks())):
        yield from mate(part)
    for piece in cabin(wide):yield piece
    yield from apron()
    if wide:yield from beak()
    yield from backbone(wide)

def prows():return list(ensemble(False))
def delta():return list(ensemble(True))
def versions():
    base=list(frames().values())
    return dict(base=base,hardware=stays(),pincer=base+prows(),delta=base+delta())
if __name__=='__main__':stand(versions())
