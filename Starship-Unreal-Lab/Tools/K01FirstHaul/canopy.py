"""Primary outboard canopy members for the freighter. Manufacturing datum is
the glazing and leading bumper, not an idealised box around the flight deck.
"""
from forming import *
from brow import crown,blend,cheek

def sill():
    """A swept panel. Sections cross the quarterlight, follow the two
    sides of the corner and turn onto the slope of the bonnet. The
    corner is a developed face, not a fillet placed over two ends."""
    # Back to front. Glass cut             brake        knuckle on hull return
    a=[
    # station x     y    z             x     y     z             x     y    z
    [ -35, 643,316,176,    644,321,161,    645,323,144,   313,48],
    [ -17, 655,322,179,    657,325,162,    657,325,150,   308,47],
    [   0, 674,318,188,    679,323,166,    683,323,146,   311,47],
    [  14, 695,314,191,    698,321.3,177,    706,321,146,   311,47],
    [  33, 720,312,193,    722,318.8,187,    731,320,144,   315,49],
    [  51, 737,310,191,    738,315.5,187,    749,319,139,   314,48],
    [  78, 764,305,190,    763,310.4,185.6,    767,317,134,   313,47],
    [  99, 785,296,190,    783,306.3,185.5,    786,315,126,   311,44],
    [ 114, 798,288,189,    794,304,185.1,    803,313,116,   310,43],
    [ 122, 804,287,185.8,  800,303,183,    815,312,112,   309,43],
    [ 134, 817,286,175.7,  813,301,173,    830,310,105,   308,43],
    [ 150, 832,283,165.6,  828,300,163,    849,307,100,   306,43],
    [ 165, 847,282,156.1,  843,298,153.5,  869,305,95,    304,43],
    [ 179, 860,281,147.6,  857,296,144,    888,303,89,    300,43],
    [ 194, 874,278,138.8,  872,295,135.5,  899,301,87,    298,44],
    [ 207, 887,275,130.9,  886,293,127,    908,298,86,    296,45],
    [ 217, 897,273,124.5,  897,292,120,    914,295,85,    293,46],
    [ 225, 905,269,118.2,   905,291,113,    920,290,85,    289,46],
    [ 233, 912,264.5,112.5,    913,287,107,    927,284,85,    283,45],
    [ 249, 916,252,115.4,    925,270,108,    933,278,83,    278,44],
    [ 277, 917,225,128,    931,247,113,    942,269,80,    270,44],
    [ 308, 917,195,141,    934,226,119,    949,263,77,    264,43],
    [ 332, 917,171,148,    938,212,120,    956,256,75,    257,43],
    [ 344, 923,164,147,    944,206,118,    962,250,72,    251,43],
    [ 359, 937,156,140,    955,200,112,    969,244,69,    246,42],
    [ 380, 956,146,130,    969,193,105,    981,232,65,    235,42],
    [ 405, 979,135,118,    986,181,96,    996,218,62,     222,42],
    [ 436,1009,119,101.8, 1013,165,83.2,  1018,199,58,     201,41],
    [ 461,1034,106,88.3,  1037,144,73.5,  1039,177,53,     179,41],
    [ 481,1053,93,77.4,   1055,131,66.2,  1056,161,48,     163,40],
    [ 494,1066,77,67.0,   1066,118,60.1,  1066,145,44,     148,39],
    [ 502,1074,74,49.9,   1074,108,46.9,  1074,130,42.9,   131,38]]

    # The sill carries the lower glazing lip. The large pressure cheek spans
    # from that land to the crash rail. Its return is pressed in the blank:
    # a separate rib laid over the bonnet would cast a second edge.
    # The curved seal meets the front return at a tee. Beyond the last
    # shoulder the nose is a single wrap with no painted line across it.
    cuts=[228.5,455.]
    stations=corner(a,9.,6)
    # Ease the two rails that were kinked where the end of the side glazing
    # meets the diagonal nose. Keep all running board and glass contact points.
    support=np.array(a,float)
    for i,x in enumerate(stations[:,0]):
        if x<96 or x>491:continue
        t=np.linspace(-21.,21.,29)
        near=np.maximum(0,1.-(t/22.)**2)**2
        for k in (4,5,6,7,8,9,10):
            r=np.interp(x+t,support[:,0],support[:,k])
            amount=blend(96,157,x)*(1.-blend(449,491,x))
            stations[i,k]+=(np.average(r,weights=near)-stations[i,k])*amount
    sections=[]
    for u,x,i,t,b,k,z,q,o,h,y,l in stations:
        # The long side is pressed on the same die as the reveal.
        k+=(cheek(b,z)-k)*blend(34,58,u)*(1-blend(176,225,u))
        # Return the sill below the pressure flange, including the aft
        # knuckle. Keep its edge beneath the flange right up to the seal.
        sweep=1.-blend(102.,120.,u)
        shoulder=np.interp(b,[640,683,704,723,744,787,801],[324.,321.5,319.1,317.1,315.,305.2,303.])
        k-=max(0.,k-shoulder)*sweep
        j=blend(102,122,u)*(1.-blend(225,240,u))
        edge=np.array([x,i,t])
        brake=np.array([b,k,z])
        elbow=np.array([q,o,h])
        side=np.array([q,y,l])
        under=np.array([x,i-6,t-10])
        band=(brake-edge)/np.linalg.norm(brake-edge)
        # Step the sheet back just under the sill. Real 8 mm reveal at
        # the top of a removable impact panel. The return narrows as it
        # comes into the front and rear shoulders, clear of the rubber.
        along=unit(elbow-brake)
        # Offset vectors in the local section, not in camera space.
        ray=unit(np.array([blend(203,490,u)*.64,1.-blend(188,481,u)*.65,.14+blend(217,440,u)]))
        normal=unit(ray-along*np.dot(ray,along))
        length=np.linalg.norm(elbow-brake)
        seam=brake+along*min(6.8,.48*length)
        gap=min(.36,.073*length)
        fade=blend(0,35,u)*(1.-blend(cuts[1]-.85,cuts[1]+2.,u))
        depth=min(.57,.79*gap)*fade+.018
        sections.append([under,edge-np.array([0,0,j*.87]),edge+band*(.6+j*1.05),
           brake,seam-gap*1.63*along,seam-gap*.88*along-normal*depth,
           seam+gap*.88*along-normal*depth,seam+gap*1.92*along,
           elbow,side,side-[0,5,6],elbow-[0,9,8],brake-[0,6,10]])
    # Move the joint into the thickness of the plate where it wraps into
    # the sill. Two removable quarters. No strip on the window gasket.
    section=np.asarray(sections)
    axis=stations[:,0]
    def evaluate(u):
        r=np.searchsorted(axis,u).clip(1,len(axis)-1)
        return section[r-1]+(section[r]-section[r-1])*((u-axis[r-1])/(axis[r]-axis[r-1]))
    rail=np.sort(np.concatenate(([x for x in axis if min(abs(x-i)for i in cuts)>1.16],
               [c+u for c in cuts for u in (-.79,-.31,.31,.79)])))
    folded=[]
    for u in rail:
        sec=evaluate(u)
        if min(abs(u-i)for i in cuts)<.45:
            q=unit(np.array([blend(210,446,u)*.71,1.,.45+blend(209,422,u)*.88]))
            sec[2:10]-=q*.38
        folded.append(sec)
    coats=['web','rim','primer','primer','primer','toolGrip',
           'primer','primer','primer','primer','web','web','web']
    panel=loft('WindowSill',folded,coats,
               rad=[.46,.22,.27,.91,.17,.06,.06,.17,1.17,.67,.44,.65,.51])
    ct=panel.center
    mat=panel.mat.copy()
    mat[((ct[:,0]>909.8)|(ct[:,0]<796.5))&(mat==panel.slots.index('rim'))]=panel.slots.index('primer')
    step=len(coats)*4
    assert len(panel.p)==step*len(rail)
    for c in cuts:
        j=np.searchsorted(rail,c)-1
        mask=(panel.idx.min(1)>=j*step)&(panel.idx.max(1)<(j+2)*step)
        j0=panel.idx%step
        mat[mask&(j0.min(1)>=8)&(j0.max(1)<=36)]=panel.slots.index('toolGrip')
    # The first / last short intervals tuck under the original adjoining plate.
    for j in np.flatnonzero((rail[:-1]<12)|(rail[:-1]>cuts[1])):
        mask=(panel.idx.min(1)>=j*step)&(panel.idx.max(1)<(j+2)*step)
        mat[mask&(mat==panel.slots.index('toolGrip'))]=panel.slots.index('primer')
    from dataclasses import replace
    return replace(panel,mat=mat)

def caprail():
    # Smoothly rolled over the roof; the chute follows the measured double
    # curvature, tapering as it goes around the corners to the lower return.
    # y     rear x    rear z      front x   front z
    right=np.array([
       [0,743,267.8,785,254.8],[48,743,267.6,785,254.5],
       [89,742,267.1,785,253.4],[125,741,266.7,783,251.9],
       [148,740,266.4,782,250.5],[169,739,266.1,780,249.3],
       [196,738,265.8,778,248.4],[214,738,264.4,777,246.4],
       [230,738,262.4,776,243.8],[244,739,256.3,775,239.4],
       [256,741,247.8,775,233.4],[268,744,239.3,777,226.3],
       [277,747,232.3,779,221.0],[286,753,225.6,781,215.6],
       [293,758,217.9,785,206.8],[299,760,211.8,790,197.3],
       [305,767,200.5,795,181.9],[309,769,193.9,792,176.7]],float)
    course=np.vstack((right[:0:-1]*[-1,1,1,1,1],right))
    sec=[]
    for y,x,h,p,k in corner(course,6,3):
        run=p-x
        sag=max(.04,min(1.,(309-abs(y))/31))
        a=max(0.,1.-(abs(y)/260)**6)
        lead=np.array([x,y,h])
        sh=np.array([p-x,0,k-h])
        up=unit(np.array([.17,np.sign(y)*(1.-a)*.85,.62+.4*a]))
        sec.append([lead-9.*up,lead-.1*up,lead+.23*sh+(2.42*sag+.18)*up,
                   lead+.79*sh+(2.95*sag+.1)*up,lead+sh+.41*up,
                   lead+sh-4.12*up,lead+.93*sh-6.5*up])
    return loft('BrowMount',sec,['web','primer','primer','primer','rim','deep','web'],
            [.4,.91,2.3,1.79,.56,.39,.57])
def jamb():
    # Replaceable compression strip over the outer gasket between cabin and
    # quarter glass. X progression follows the actual side of the windscreen.
    sec=[]
    for x,y,z,a in corner([[776,188.1,249.6,.6],[782,188.1,246.0,.9],
            [790,187.8,239.4,1],[795,187.5,237.3,1],[805,186.4,231.3,1],
            [815,184.9,225.7,1],[825,183.1,219.3,1],[838,181.3,210.7,1],
            [851,179.,202.6,1],[863,177.3,194.7,1],[875,175.7,185.1,1],
            [888,174.2,174.4,1],[897,174.0,163.9,1],[905,174.1,157.6,1],[914,174.,151.,.88],[919,174,146.8,.72]],3,3):
        sec.append([(x,y+3.94+b*a*.51,z+c*.471-.014)for b,c in [(-4.2,-5),(-4.2,-1.2),
              (-3.42,.16),(-1.96,1.01),(1.4,1.),(3.39,.07),(4.44,-1.1),(4.44,-5.6)]])
    return loft('Retainer',sec,['rim','deep','rail','web','web','rim','deep','rim'],rad=.52,parts=2)
def wind():
    return [crown(),*mate(sill()),*mate(jamb())]
