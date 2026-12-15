"""Full-ship silhouette studies, centimetres along the actual K01 decks.
Only the hard points are common.  No second drawing or preview-only model.
"""
from presswork import *
from press_die import mate
from rib_loft import stand,frames,stays

def rail(name,track,broad='primer',roof='primer',skid='rim',*,edge=4,cut=11,parts=4):
    # Longitudinal loft through an offset, shouldered octagonal section.
    # x, centre, halfwidth, deck, soffit, bevel at upper face, outboard rake.
    rows=[]
    for x,y,r,H,F,e,a in corner(track,cut):
        h=H-F
        e=min(r*.79,e)
        v=min(.32*h,e*.76)
        f=min(.28*h,r*.57)
        pts=[(y-r,F+f),(y-r,H-v),(y-r+.84*e,H),(y+r-e,H),
            (y+r+a,H-v),(y+r+a,F+f*1.11),(y+r-.64*e,F),(y-r+.62*e,F)]
        rows.append([(x,p,z)for p,z in pts])
    return loft(name,rows,[broad,roof,roof,roof,broad,skid,skid,skid],
                rad=edge,parts=parts,ends=[skid,broad])

def aerofoil(name,spans,materials,*,edge=3,cut=10):
    # Station coordinate, leading edge, trailing edge, Z, thickness,
    # chord of forward pressure ramp, rear draft, crown rise.
    rows=[]
    for y,u,v,z,h,e,r,c in corner(spans,cut):
        a=u-v;e=min(a*.48,e);r=min(a*.36,r)
        pts=[(v,z+.41*h),(v+r*.26,z+.78*h),(v+r,z+h+c),
          (u-e,z+h),(u-15 if e>28 else u-e*.42,z+.60*h),(u,z+.39*h),(u-e*.19,z+.12*h),
          (u-e*.69,z),(v+r*.75,z+.025*h),(v+r*.16,z+.18*h)]
        rows.append([(x,y,k)for x,k in pts])
    return loft(name,rows,materials,edge,ends=['rim','rim'])
WING=['rim','web','primer','primer','jade','rim','deep','rim','deep','rim']

def sides(geo):
    for g in geo: yield from mate(g)
def gauntlet():
    # Port and starboard anchoring beams. Offset into the cheeks low enough
    # to leave the side jet fully exposed, then fork in front of the glass.
    yield rail('CheekYoke',[
        [434,325,19,174,26,11,0],
        [521,346,39,172,8,21,9],
        [712,362,88,151,-24,38,10],
        [957,301,102,110,-52,32,12],
        [1075,320,69,84,-54,24,5],
        [1157,331,46,60,-36,19,5]],'rim','jade','rim')
    yield rail('FoldingProw',[
        [571,347,37,132,30,16,3],
        [701,393,64,163,-21,28,5],
        [781,414,93,178,-31,36,8],
        [910,411,106,178,-58,38,9],
        [1108,397,107,135,-76,40,14],
        [1271,376,89,81,-75,40,8],
        [1374,364,67,32,-56,30,7],
        [1412,360,55,9,-38,20,2]],'primer','primer','rim',edge=4)
    # A sacrificial length rather than a closed fascia in front of the sensors.
    yield rail('BeakEnd',[
        [1119,380,24,47,16,10,0],[1175,382,52,55,-51,25,5],
        [1408,364,59,15,-51,15,3],[1468,356,46,-10,-44,9,3]],
        'deep','rim','deep',edge=2.6)
def cradles():
    # The outer carriers flank the original circular engine mounts.
    yield rail('DuctTrunk',[
       [-1392,758,32,296,145,24,0],[-1292,759,65,343,77,33,14],[-1121,725,96,393,-18,42,13],
       [-981,668,117,405,-39,39,18],[-846,639,108,420,-26,45,19],
       [-662,580,96,391,81,36,14],[-446,488,86,350,151,35,12],
       [-232,388,39,284,216,23,5],[-194,364,15,261,235,8,2]],'jade','primer','rim',edge=6,cut=22)
    yield rail('ThrustKeel',[
       [-1378,448,71,349,275,34,0],[-1270,446,115,388,248,52,11],
       [-1105,452,189,421,235,75,33],[-985,436,184,436,247,67,27],
       [-748,398,174,431,262,64,25],[-508,373,137,414,269,63,21],
       [-414,366,69,381,281,26,17],[-304,368,48,334,283,22,12],
       [-213,363,14,291,261,11,4]],'primer','primer','rim',edge=5.6,cut=22)
    # Recessed load transfer ridge over both cradles.
    yield rail('CoolerBelt',[
       [-1351,641,46,317,264,19,0],[-1228,644,101,366,238,44,10],
       [-997,601,133,401,290,41,3],[-727,547,103,420,283,39,8],
       [-594,503,70,400,281,26,4],[-431,446,25,355,303,11,2]],
       'rim','rim','deep')
def prows():
    return list(sides([*gauntlet(),*cradles()]))
def spread():
    # A continuous delta, thick section behind the root and a hollow tail.
    yield aerofoil('BladeRoot',[
        [241,-345,-927,277,91,126,147,15],[334,-188,-1026,247,116,221,146,63],
        [413,-204,-1155,206,150,283,179,84],[577,-305,-1159,144,170,307,141,79],
        [656,-363,-1141,99,170,326,190,88],[806,-521,-1085,65,167,262,133,62],
        [864,-598,-1090,37,136,242,175,50],[1106,-913,-1234,6,82,125,90,28],
        [1216,-1068,-1296,5,51,72,71,12],[1224,-1090,-1284,12,32,44,48,5]
       ],WING,edge=4.8,cut=23)
    yield aerofoil('Spar',[
        [515,-400,-937,20,192,222,118,0],[660,-414,-970,34,205,137,118,5],
        [780,-559,-933,42,197,123,142,7],[1050,-900,-1144,33,51,74,84,14],
        [1185,-1084,-1271,19,48,46,56,4]],['rim','rim','jade','web','rim','deep','rim','deep','deep','rim'])
    yield rail('WingTip',[
      [-1398,1180,11,68,23,10,2],[-1336,1175,39,102,6,16,2],
      [-1224,1163,62,109,-5,22,3],[-1052,1162,52,89,2,24,4],[-936,1159,13,43,22,8,1]
      ],'rim','jade','rim')
    yield rail('ForwardEdge',[
      [416,332,9,125,54,7,2],[448,365,47,153,23,32,4],
      [521,380,79,164,-5,42,3],[672,357,104,155,-33,49,11],
      [865,293,69,104,-42,23,8],[974,239,42,55,-36,17,6],
      [1033,174,20,18,-18,12,3]],'jade','primer','rim',edge=5)
def delta():
    return list(sides(spread()))
def hook():
    # Independent thermal decks sweep *forward* from the engines.
    yield aerofoil('TransferBed',[
       [244,-497,-905,272,113,151,70,62],
       [391,-214,-1033,215,130,223,200,111],
       [547,-278,-1145,60,207,252,169,113],
       [727,-434,-1110,21,184,227,114,115],
       [877,-284,-890,7,201,220,141,116],
       [976,-52,-687,4,152,231,121,106]],
       ['rim','rim','jade','primer','web','rim','deep','rim','deep','rim'],edge=6)
    yield rail('ExternalBundle',[
       [-942,811,38,311,65,19,14],[-840,852,108,372,-22,31,13],
       [-581,916,129,311,-62,42,22],[-241,940,103,261,-50,38,26],
       [206,967,83,192,-30,49,14],[445,975,46,116,-15,28,9],
       [505,968,32,83,12,16,3]],'primer','primer','rim',edge=6,cut=28)
    yield rail('Rib',[
         [150,345,15,151,47,9,0],[172,349,22,223,19,18,7],[444,334,40,240,5,36,2],
         [556,337,43,172,-13,24,9],[789,305,43,137,-26,19,14],
         [915,263,34,85,-41,17,12],[1024,181,27,19,-22,17,5]],
         'web','primer','rim',edge=4)
def prowler():
    return list(sides(hook()))
def versions():
    key=frames()
    return dict(base=key.values(),hardware=stays(),
        **{k:[*key.values(),*v()]for k,v in [('pincer',prows),('delta',delta),('hound',prowler)]})
if __name__=='__main__':stand(versions())
