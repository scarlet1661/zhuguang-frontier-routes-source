"""Red Kestrel galley. All coordinates are measured in the isolated client's ship space, cm."""
from pathlib import Path
import sys,json,math,bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
from surface1030 import transforms,load_meshes
source=(folder/'model_h03.py').read_text(encoding='utf8')
exec(source.split("zone='Mess trusses'")[0].replace('K01-HAB-H02','K01-HAB-H06R3').replace('H03 | ','H07 | '))
root=out.parents[1]
refs=load_meshes(root.with_name('K01Interior1030'))
for f in [root.with_name('K01Interior1031')/(s+'/geometry.json') for s in ['probe-M02R2-H03R2-C02','proberail-M02R2-H05R2-C02']]+[root/'utensil-M02R2-H06R3-C02/geometry.json']:
    for it in json.loads(f.read_bytes())['items']:
        if it.get('visible') and it.get('lod0Indices'):
            refs[it['queryId']]=(transforms(it),np.array(it['lod0Indices']).reshape(-1,3))
retire=old['retire']+['part_%05d'%k for k in (179,1332,1333,1343,1344,1348)]
assert all(k in refs for k in retire)
old['retire']=retire
def measured():return {k:v for k,v in refs.items() if k not in retire}
def cut(r):
    label=r['object'].split(' | ')[-1]
    if r['zone']=='Galley dry dock':
        return not label.startswith(('renewable','hanging','silicone foot','carrier pan','drip liner','spring end','swage','protected grip','safety rail','retaining cup','cup seal'))
    if r['zone']=='Basin roll mat':return label.startswith(('drain bar','end button','rail socket'))
    if r['zone']=='Wash station':return label.startswith(('collar','seal','piston','push button','bent outlet','nozzle recess'))
    return False
old['superseded']=[r['object'] for r in parts if cut(r)]
for name in old['superseded']:bpy.data.objects.remove(bpy.data.objects[name],do_unlink=True)
parts[:]=[r for r in parts if not cut(r)]
kept=len(parts)
assert kept==765-len(old['superseded'])
satin='Satin1033'
bronze='mat_0012'
ink='mat_0230'
cream='fine'
pi=math.pi
cs,sn=math.cos,math.sin
original_emit=emit
def emit(label,mat,bm,bevel=0,smooth=False):
    original_emit(label,mat,bm,bevel,smooth)
    m=coll.objects[-1].data
    if mat==satin:
        uv=m.uv_layers.new(name='Turned steel')
        for p in m.polygons:
            for i in p.loop_indices:
                x,y,z=m.vertices[m.loops[i].vertex_index].co
                # A tube gets one continuous UV chart. No diagonal grain crossing a highlight.
                if label in ('drawn cross tube','support','swaged sleeve'):
                    uv.data[i].uv=(x/13.5,z/13.5)
                elif label in ('drawn pan','mixing cartridge','pressed skirt','rolled cap','lid skirt'):
                    uv.data[i].uv=((x*.82+y*.56)/16,z/16)
                else:
                    uv.data[i].uv=((x*.82+y*.56)/18,(z if abs(p.normal.z)<.75 else y*.8-x*.2)/18)
def turn(n,m,x,y,profile,N=64):
    pipe(n,m,[(x,y,z) for z,r in profile],[r for z,r in profile],N)
def loop(n,m,x,y,profile,N=48):
    bm=bmesh.new()
    rings=[[bm.verts.new((x+r*cs(j*2*pi/N),y+r*sn(j*2*pi/N),z)) for j in range(N)] for z,r in profile]
    for a,b in zip(rings,rings[1:]+rings[:1]):
        for j in range(N):bm.faces.new((a[j-1],a[j],b[j],b[j-1]))
    emit(n,m,bm,0,True)
def bead(n,m,x,y,z,r,t,N=48):
    loop(n,m,x,y,[(z+t*sn(k*pi/5),r+t*cs(k*pi/5)) for k in range(10)],N)
def sweep(n,m,pts,r,N=24):
    pipe(n,m,[Vector(p) for p in pts],r,N)
def loft(n,m,sections,N=24,axis=0):
    # Smooth, slightly squared oval cross-sections on a longitudinal core.
    bm=bmesh.new()
    def oval(a):
        return math.copysign(abs(a)**.73,a)
    rings=[]
    for x,y,z,w,h in sections:
        row=[]
        for j in range(N):
            a=2*pi*j/N
            row.append(bm.verts.new((x,y+w*oval(cs(a)),z+h*oval(sn(a))) if axis==0 else (x+w*oval(cs(a)),y+h*oval(sn(a)),z)))
        rings.append(row)
    bm.faces.new(rings[0]);bm.faces.new(rings[-1])
    for a,b in zip(rings,rings[1:]):
        for j in range(N):bm.faces.new((a[j-1],a[j],b[j],b[j-1]))
    emit(n,m,bm,0,True)
def px(n,m,x,y,z,L,r,N=28):
    pin(n,m,(x,y,z),(x+L,y,z),r,N)

# Short swing mixer. Keep the original inlet and clear the roll mat at the outlet.
zone='Mixer';support='part_00167 sink deck Z108.19; inlet (-22,-290)'
x,y=-22,-290
turn('isolation gasket',ink,x,y,[(108.192,4.72),(108.25,4.82),(108.45,4.79)],72)
turn('pressed skirt',satin,x,y,[(108.45,4.83),(108.58,4.88),(108.74,4.82),(108.82,4.67),(109.07,3.75),(109.2,3.52)],80)
turn('mixing cartridge',satin,x,y,[(109.2,3.52),(109.37,3.44),(109.61,3.37),(115.72,3.37),(116.35,3.31),(116.84,3.13),(117.57,2.68),(117.73,2.53)],72)
turn('bearing land',rail,x,y,[(117.73,2.51),(117.98,2.51)],64)
turn('swivel ferrule',bright,x,y,[(117.98,2.49),(118.13,2.59),(118.47,2.59),(118.62,2.49),(118.74,2.14)],64)
turn('packing',seal,x,y,[(118.74,2.1),(118.92,2.1)])
# Tangent straight runs and true quarter circles. Leave an open bore behind the diffuser.
dx,dy=-.338,.94115
def P(s,z):return (x+dx*s,y+dy*s,z)
arc=[P(0,118.92),P(0,119.42),P(0,121),P(0,131.65)]
arc+=[P(7.2*(1-cs(k*pi/40)),131.65+7.2*sn(k*pi/40)) for k in range(1,21)]
arc+=[P(16,138.85),P(25.5,138.85)]
arc+=[P(25.5+5.85*sn(k*pi/36),133+5.85*cs(k*pi/36)) for k in range(1,19)]
arc+=[P(31.35,132.20)]
sweep('drawn spout',satin,arc,[2.04,2.01,1.89,1.78]+[1.78-.24*(k+1)/(len(arc)-4) for k in range(len(arc)-4)],48)
u,v,_=arc[-1]
turn('aerator seal',seal,u,v,[(132.01,1.56),(132.20,1.56)])
loop('serviceable aerator',satin,u,v,[(129.17,1.51),(129.31,1.68),(129.67,1.7),(129.78,1.63),(131.62,1.63),(131.79,1.70),(131.92,1.69),(132.01,1.57),(132.01,1.25),(129.29,1.25)])
sleeve('knurled collar',steel,u,v,129.8,1.76,1.66,1.623,64)
for j in range(32):
    t=pi*j/16
    pin('finger grip',metal,(u+1.655*cs(t),v+1.655*sn(t),130.06),(u+1.655*cs(t),v+1.655*sn(t),131.29),.039,8)
turn('filter backing',seal,u,v,[(129.56,1.24),(129.81,1.24)])
for j in range(-4,5):
    a=j*.253;b=math.sqrt(1.245**2-a*a)
    pin('mesh warp',steel,(u+a,v-b,129.49),(u+a,v+b,129.49),.034,8)
    pin('mesh weft',steel,(u-b,v+a,129.414),(u+b,v+a,129.414),.034,8)
# Machined right side valve and returned thumb lever
yy=-290;zz=113.61
pipe('valve neck',satin,[(i,yy,zz) for i in (-19.48,-18.43,-18.18,-17.90)],[2.22,2.19,2.11,1.93],48)
px('valve seal',seal,-17.9,yy,zz,.22,1.87)
px('cartridge retainer',bright,-17.68,yy,zz,.58,1.94)
px('coupling',rail,-17.10,yy,zz,.18,1.77)
pipe('lever pivot',satin,[(i,yy,zz) for i in (-16.92,-16.66,-15.72,-15.42)],[1.79,1.92,1.92,1.66],48)
px('inset',ink,-15.42,yy,zz,.09,1.22)
px('valve cap',metal,-15.33,yy,zz,.09,1.02)
px('recess',rail,-15.24,yy,zz,.04,.34,6)
# The valve turns about X. The paddle rises toward the user and offsets to the outside.
sweep('lever neck',bright,[(-16.18,-288.91,114.60),(-16.06,-288.18,115.29),(-15.80,-287.56,115.93),(-15.46,-287.03,116.56)],[.77,.69,.625,.71],32)
def paddle(t):
    return Vector((-15.46+.34*t,-287.03+.67*t,116.56+.66*t))
def blade_grip():
    bm=bmesh.new();rows=[]
    d=(paddle(1)-paddle(0)).normalized()
    u=Vector((1,0,0));u=(u-d*u.dot(d)).normalized();v=d.cross(u)
    for t,w,h in [(0,.77,.71),(.14,.91,.76),(.51,.96,.73),(2.1,.94,.64),(4.9,1.08,.59),(6.7,1.31,.62),(7.31,1.31,.62),(7.65,1.21,.59),(7.94,.94,.53),(8.12,.51,.39),(8.18,.26,.21)]:
        rows.append([bm.verts.new(paddle(t)+u*w*cs(j*pi/16)+v*h*sn(j*pi/16)) for j in range(32)])
    bm.faces.new(rows[0]);bm.faces.new(rows[-1])
    for a,b in zip(rows,rows[1:]):
        for j in range(32):bm.faces.new((a[j-1],a[j],b[j],b[j-1]))
    emit('thermoset paddle',blue,bm,0,True)
    pin('temperature index',amber,paddle(6.7)+v*.56,paddle(6.7)+v*.654,.32,24)
blade_grip()
# 23 cm saucepan on the marked ring. A thick base supports the drawn wall and spun lip.
zone='Cookware';support='part_00178 induction glass; ring (-131.5,-226), Z109.0100'
x,y=-131.5,-226
turn('impact bonded base',steel,x,y,[(109.013,9.52),(109.08,9.88),(109.29,10.15),(109.57,10.38),(109.78,10.43)],88)
turn('copper core witness',bronze,x,y,[(109.78,10.43),(109.935,10.47)],88)
turn('drawn pan',satin,x,y,[(109.935,10.47),(110.14,10.71),(110.61,10.98),(111.08,11.09),(111.61,11.14),(119.13,11.32),(120.55,11.37),(120.93,11.50),(121.13,11.83),(121.26,11.92)],96)
bead('rolled edge',bright,x,y,121.26,11.72,.227,88)
turn('lid seat shadow',seal,x,y,[(121.26,11.41),(121.56,11.39)],80)
turn('lid skirt',satin,x,y,[(121.56,11.37),(121.68,11.73),(121.82,11.8),(122.01,11.72),(122.16,11.32),(122.20,10.99),(122.16,10.83),(122.27,10.32)],88)
turn('vitreous lid',blue,x,y,[(122.27,10.32),(122.59,9.59),(122.92,8.52),(123.28,7.14),(123.60,5.8),(123.89,4.1),(124.03,2.5),(124.11,1.0)],88)
for s in (-1,1):
    x1=x+s*4.74
    turn('handle seat',seal,x1,y,[(123.58,1.06),(123.99,1.04)],32)
    turn('lid boss',satin,x1,y,[(123.99,1.16),(124.12,1.22),(124.23,1.18),(124.54,.75),(124.85,.62)],32)
    arc=curve((x1,y,124.85),(x1+.18*s,y,126.44),(x1-.16*s,y,127.52),(x+3.54*s,y,127.52),14)
    pipe('formed bridge',satin,arc,.62,24)
loft('lid insulator',ink,[(x+dx,y,127.52,wd,ht) for dx,wd,ht in ((-3.54,.72,.72),(-3.32,1,.91),(-3,1.13,.96),(-1.5,1.06,.95),(1.5,1.06,.95),(3,1.13,.96),(3.32,1,.91),(3.54,.72,.72))])
turn('steam vent',steel,x-1,y+7.6,[(122.88,.48),(123.30,.56),(123.49,.47)],24)
turn('bore',seal,x-1,y+7.6,[(123.49,.28),(123.51,.28)],20)
# Riveted clevis with two branches, then a curved thermoset handle.
for side in (-1,1):
    delta=side*2.45
    pipe('rivet plate',satin,[(x+10.74,y+delta,117.53),(x+11.35,y+delta,117.53),(x+11.59,y+delta,117.53)],[1.34,1.4,1.23],36)
    px('round rivet',bright,x+11.59,y+delta,117.53,.19,.62)
    branch=curve((x+11.41,y+delta*.76,117.47),(x+13.62,y+delta*.75,117.81),(x+13.4,y+delta*.35,118.43),(x+15.04,y+delta*.29,118.93),18)
    pipe('forged fork',steel,branch,.62,24)
def grip(n,m,rows):
    loft(n,m,[(x+i,y-.145*(i-15),z,w,h) for i,z,w,h in rows],32)
grip('bolster',satin,[(14.91,118.91,1.36,.79),(15.35,119.08,1.8,1.05),(16.64,119.43,1.93,1.17),(16.92,119.51,1.81,1.09)])
grip('insulating break',bronze,[(16.92,119.51,1.78,1.05),(17.19,119.58,1.78,1.05)])
grip('grip',ink,[(17.19,119.58,1.78,1.05),(17.41,119.62,1.92,1.18),(17.93,119.78,2,1.22),(19,120,1.91,1.20),(21,120.58,1.68,1.24),(25,121.72,1.55,1.25),(28,122.41,1.65,1.35),(30,122.76,1.8,1.32),(31.4,122.95,1.71,1.11),(32,123.02,1.31,.95),(32.40,123.06,.75,.60),(32.49,123.06,.4,.36)])
for i in (18.1,30.4):
    j=120.93 if i==18.1 else 124.02
    turn('grip stud',steel,x+i,y-.145*(i-15),[(j-.17,.37),(j+.13,.38),(j+.19,.29)],20)
# Drainboard, retaining the stepped feet that mate to the drain grooves.
zone='Basin roll mat';support='H05R2 moulded runners over drain rib'
for x,z in [(-49.69,109.296),(.55,109.187)]:
    block('elastomer spine',ink,(x,-238.76,z+.24),(2.41,14.36,.48),.22)
    for k in range(6):
        y=-244.56+k*2.32
        px('flex socket',ink,x-1.24,y,110.33,2.48,.81,32)
        px('end collar',steel,x-1.255,y,110.33,2.51,.596,32)
        px('end seal',rail,x-1.29,y,110.33,2.58,.429,32)
        px('cap button',metal,x-1.298,y,110.33,2.596,.297,24)
        if k!=5:block('flex web',ink,(x,y+1.16,110.09),(2.08,1.18,.69),.21)
for j in range(6):
    y=-244.56+2.32*j
    px('drawn cross tube',satin,-48.39,y,110.33,47.64,.534,36)
    for xx in [-48.39,-1.35]:
        px('swaged sleeve',bright,xx,y,110.33,.60,.608,28)
# Three retained canisters with inset knurled lids, differently proportioned shoulders and fold-down pulls.
zone='Galley dry dock';support='H05R2 carrier liners at Z110.32'
for idx,(x,h,m) in enumerate([(-134.2,23.0,blue),(-119,19.0,cream),(-103.8,15.0,bronze)]):
    y=-275;top=110.32+h
    turn('canister body',m,x,y,[(110.32,5.9),(110.47,6.26),(110.87,6.56),(111.5,6.66),(top-4,6.67),(top-3.53,6.61),(top-3.31,6.56),(top-2.84,6.65),(top-2.42,6.66),(top-1.89,6.51),(top-1.27,6.12),(top-.81,5.43),(top-.35,5.28),(top,5.28)],56)
    bead('formed rib',metal,x,y,top-3.31,6.56,.122,56)
    turn('lid gasket',seal,x,y,[(top,5.48),(top+.39,5.59)],48)
    turn('rolled cap',satin,x,y,[(top+.39,5.6),(top+.57,5.96),(top+.71,6.04),(top+1.73,6.04),(top+1.91,5.92),(top+2,5.68)],56)
    turn('lid well',rail,x,y,[(top+2,5.16),(top+2.09,5.01)],48)
    for k in range(28):
        theta=k*pi/14
        px0,py=x+6.031*cs(theta),y+6.031*sn(theta)
        pin('thumb flute',steel,(px0,py,top+.83),(px0,py,top+1.58),.094,8)
    for sign in (-1,1):
        block('lid hinge',metal,(x+sign*3.26,y,top+2.51),(1.13,1.68,.84),.31)
    pipe('fold flat bail',bright,[(x-3.26,y,top+2.55),(x-3.26,y+1.41,top+2.55),(x-2.94,y+2.03,top+2.55),(x-2.3,y+2.31,top+2.55),(x+2.30,y+2.31,top+2.55),(x+2.94,y+2.03,top+2.55),(x+3.26,y+1.41,top+2.55),(x+3.26,y,top+2.55)],.245,16)
    for j in range(idx+1):
        a=(j-.5*idx)*.185
        pin('tactile dot',bright if idx!=2 else blue,(x+6.65*sn(a),y+6.65*cs(a),top-5.11),(x+6.78*sn(a),y+6.78*cs(a),top-5.11),.367,20)
# Soap piston. Press head is swept and spout terminates in a downturned lip.
zone='Wash station';support='H06R3 retained bottle neck Z131.51'
x,y=5,-300
turn('cap',satin,x,y,[(131.51,1.94),(131.65,2.1),(132.69,2.1),(132.93,1.9),(133.03,1.44)],48)
turn('wiper',seal,x,y,[(133.03,1.28),(133.32,1.22)],40)
turn('piston',bright,x,y,[(133.32,.76),(135.42,.76)],32)
loft('pump head',cream,[(x+i,y,z,w,h) for i,z,w,h in [(-7.82,135.71,.42,.32),(-7.61,136.07,.56,.57),(-7.24,136.32,.62,.56),(-6.82,136.45,.68,.51),(-3.2,136.66,.81,.48),(-1.93,136.62,1.33,.79),(-.8,136.38,1.78,1.10),(.64,136.30,1.86,1.17),(1.74,136.36,1.41,1.02),(2.03,136.41,.87,.71)]])
turn('outlet seal',ink,x-7.49,y,[(135.20,.33),(135.6,.34)],20)

# The old vent, rail and utensils shared one draw mesh. Retain the same mounting envelope.
zone='Galley overhead';support='part_00172, filtered inlet underside at 155.10'
block('formed underside',rail,(-117,-253.35,153.99),(52,39,2.19),1.01)
block('seal lip',seal,(-117,-253.35,152.67),(50,36,.46),.22)
block('filter border',steel,(-117,-253.35,152.21),(49.4,35.4,.46),.22)
block('filter bed',rail,(-117,-253.35,151.87),(47.80,33.8,.23),.11)
for i in range(23):block('drain channel',metal,(-139.33+i*2.03,-253.35,151.41),(1.08,32.45,.89),.22)
for x in (-140.37,-93.63):block('return flange',steel,(x,-253.35,151.30),(.84,33.80,1.07),.28)
for x in (-138,-96):
    pin('quarter turn',bright,(x,-233.85,153.90),(x,-233.60,153.90),.45,20)
    pin('drive',seal,(x,-233.60,153.90),(x,-233.57,153.90),.20,6)
zone='Utensils';support='wall return Y-308.14, rail Y-300.2'
for x in [-114.5,-40.6]:
    block('rail backing',seal,(x,-307.90,145.45),(3.88,.46,5.6),.22)
    block('bracket',rail,(x,-307.29,145.45),(3.68,.76,5.36),.355)
    pin('socket',steel,(x,-306.91,145.45),(x,-300.20,145.45),.81,28)
    px('rail end',satin,x-1.12,-300.20,145.45,2.24,1.02,32)
    for z in (143.60,147.30):
        pin('retainer',bright,(x,-306.91,z),(x,-306.78,z),.375,20)
px('support',satin,-113.38,-300.2,145.45,71.66,.675,36)
for i,x in enumerate([-97.3,-84.40]):
    # Spring hooks wrap behind the rail, then travel down its face into the grip.
    y=-298.52
    path=[(x,-301.46,143.81),(x,-301.46,145.45)]
    path.extend((x,-300.20-1.26*cs(t*pi/20),145.45+1.26*sn(t*pi/20)) for t in range(1,21))
    path.extend([(x,-298.83,144.32),(x,y,143.57),(x,y,142.33)])
    sweep('bent hook',satin,path,.27,16)
    # Inside leaf spring occupies the radial gap at twelve o'clock.
    pin('rubber stop',seal,(x,-300.2,146.126),(x,-300.2,146.49),.32,24)
    loft('moulded grip',blue if i==0 else rail,[(x,y,z,w,h)for z,w,h in [(131.15,.61,.41),(131.47,.78,.59),(132.31,.92,.7),(135.78,.78,.62),(139.6,.87,.66),(141.71,.99,.72),(142.29,.94,.61),(142.63,.67,.48)]],20,2)
    turn('bolster',bright,x,y,[(130.31,.49),(130.59,.64),(131.15,.66)],24)
    for z in (132.47,141.23):
        pin('flush rivet',steel,(x,y+.61,z),(x,y+.744,z),.211,18)
    sweep('neck',satin,curve((x,y,130.31),(x,y,127.80),(x,y+.73,125.55),(x,y+.58,122.93),18),[.43-.135*sn(pi*k/18) for k in range(19)],20)
    if not i:
        # Double-surface dished ladle, integral rolled perimeter, real concave interior.
        bm=bmesh.new();rings=[]
        for rr,offset in [(0.065,-.13),(.21,-.13),(.39,-.13),(.56,-.13),(.72,-.13),(.86,-.13),(.96,-.13),(1,-.09),(1.012,-.02),(1,.063),(.982,.096),(.961,.062),(.94,.005),(.86,0),(.72,0),(.56,0),(.39,0),(.21,0),(.065,0)]:
            row=[]
            for k in range(48):
                a=k*2*pi/48
                row.append(bm.verts.new((x+rr*3.63*cs(a)*(1-.077*sn(a)),y+.85+2.57*(rr*rr-1)+offset-.30*rr*sn(a),118.53+4.62*rr*sn(a))))
            rings.append(row)
        bm.faces.new(rings[0]);bm.faces.new(rings[-1])
        for a,b in zip(rings,rings[1:]):
            for j in range(48):bm.faces.new((a[j-1],a[j],b[j],b[j-1]))
        emit('deep spoon',satin,bm,0,True)
    else:
        # Slotted turner stamped from one sheet. Shared rims around all three cutouts.
        bm=bmesh.new()
        # Rounded die cuts. A cambered sheet shares one continuous edge around each slot.
        xx=[(-3.74,None),(-3.55,None)]
        for c in (-2.08,0,2.08):
            for j in range(13):
                xx.append((c-.54*cs(j*pi/12),.54*sn(j*pi/12)))
        xx.extend([(3.55,None),(3.74,None)])
        cells={(a,b) for a in range(len(xx)-1) for b in range(6) if not(b==2 and any(i<=a<i+12 for i in (2,15,28)))}
        verts={}
        for side in [0,1]:
            for a,(dx,dz) in enumerate(xx):
                w=abs(dx)/3.74
                for b,z in enumerate([114.54+.49*w**15,115.15+.30*w**9,115.96-(dz or 0),120.47+(dz or 0),121.76-.41*w**6,122.33-.53*w**3,123.23-.12*w]):
                    u=dx*[.94,.995,1,.981,.921,.705,.153][b]
                    v=y+.59+.089*(123.23-z)+.69*((123.23-z)/9)**3-.23*(u/3.74)**2
                    verts[a,b,side]=bm.verts.new((x+u,v+side*(.12 if b==0 else .194),z))
        for a,b in sorted(cells):
            path=[(a,b),(a+1,b),(a+1,b+1),(a,b+1)]
            for side in [0,1]:bm.faces.new([verts[i,j,side] for i,j in path])
            for j,step in enumerate([(0,-1),(1,0),(0,1),(-1,0)]):
                if (a+step[0],b+step[1]) not in cells:
                    i,k=path[j];h,l=path[(j+1)%4]
                    bm.faces.new((verts[i,k,0],verts[i,k,1],verts[h,l,1],verts[h,l,0]))
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.calc_face_angle(0)>.76],offset=.021,segments=2,affect='EDGES',clamp_overlap=True)
        emit('slotted blade',satin,bm,0,True)
# Retain the original perforated drain and mating collar as a single assembly.
# Check moving clearance and retained pieces before saving the author model.
for row in parts[:kept]:
    bpy.data.objects[row['object']].data.calc_loop_triangles()
exec(source[source.index('bpy.context.view_layer.update()'):].replace('load_meshes(out.parents[1])','measured()').replace("print('H03'","print('H07'"))
