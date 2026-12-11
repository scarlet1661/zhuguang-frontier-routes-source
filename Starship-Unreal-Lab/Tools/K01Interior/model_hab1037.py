"""Habitat: fit the worktop, transverse bulkheads and reading bank to measured R34 faces. Ship cm."""
from pathlib import Path
import os
src14=(Path(__file__).resolve().parent/'model_hab1036.py').read_text(encoding='utf8')
# Reuse H14's verified fabrication library without recreating any H14 object.
exec(src14[:src14.index('retire +=')].replace('K01-HAB-H08R3D','K01-HAB-H08R3DHab14F').replace("'H14 | '","'H18 | '"))
exec(src14[src14.index('deck,linen,'):src14.index('# H09.')])
probe=root/'probe37-M02R2-H08R3DHab14F-C02/geometry.json'
for it in json.loads(probe.read_bytes())['items']:
    if it.get('visible') and it.get('lod0Indices'):
        refs[it['queryId']]=(transforms(it),np.array(it['lod0Indices']).reshape(-1,3))
assert abs(refs['part_02652'][0][:,1].max()-287.5)<.01
assert abs(refs['part_02440'][0][:,1].min()-314.5)<.01
assert abs(refs['part_02303'][0][:,0].max()+190.8)<.01
# Remove the H14 blank that sat over the actual flight deck room sign.
obscuring=[r for r in parts if r['zone']=='Passage' and r['boundsMin'][0]>390 and -160<r['boundsMin'][1]<-110 and 165<r['boundsMin'][2]<210]
assert len(obscuring)==13
handrails=[r for r in parts if r['object'].startswith('H02') and 'grab handle' in r['object'] and 'bulkhead' in r['object']]
assert len(handrails)==4
slings=[r for r in parts if r['zone']=='Bunk soft stowage']
assert len(slings)>60
for r in obscuring+handrails+slings:
    bpy.data.objects.remove(bpy.data.objects[r['object']],do_unlink=True)
    parts.remove(r)
kept=len(parts)
skin='Liner1037'
cork='Tread1037'
lampmat='Frost1037'
prior=emit
reverse=False
def emit(label,mat,bm,bevel=0,smooth=False):
    if reverse:
        for v in bm.verts:v.co.y*=-1
        # Mirror flips winding. Bevel on an inside-out shell grows past its design envelope.
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.normal_update()
        if bm.calc_volume(signed=True)<0:
            bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
            bm.normal_update()
    prior(label,mat,bm,bevel,smooth)
    if mat not in (skin,cork):return
    mesh=coll.objects[-1].data
    uv=mesh.uv_layers.new(name='Rolled sheet')
    period=112 if mat==skin else 29
    for f in mesh.polygons:
        for i in f.loop_indices:
            x,y,z=mesh.vertices[mesh.loops[i].vertex_index].co
            uv.data[i].uv=((x if abs(f.normal.x)<.73 else y)/period,(z if abs(f.normal.z)<.73 else y)/period)
def stud(x,y,z,r=.61):
    pipe('captive head',satin,[(x,y+d,z) for d in (0,.07,.13,.16)],[r,r,r*.92,r*.68],20)
    pin('hex recess',ink,(x,y+.16,z),(x,y+.174,z),r*.46,6)
def insert(x,y,z,w,h,r,mat,depth):
    # A one-piece radiused pressing. Shallow face sits below the rolled high point.
    g=min(1.,r/3,w/9,h/9)
    form('formed recess',mat,x,y,z,w,h,r,[(a*g,b*depth) for a,b in
         ((.27,0),(0,.20),(0,.37),(.12,.67),(.46,.94),(.76,1),(1.28,1),
          (1.52,.96),(1.78,.74),(2.12,.49),(2.52,.42))],solid=True)
def box37(x,y,z,w,h):
    rim('flush seal',oxide,x,y,z,w,h,2.1,.29,.31)
    panel('clip cover',skin,x,y,z,w-.81,h-.81,1.69,.46)
    for u in (-1,1): stud(x+u*(w/2-2.1),y+.46,z,.47)
def clasp(x,y,z):
    panel('latch bed',seal,x,y,z,3.48,8.6,1.38,.47)
    panel('release lever',satin,x,y+.47,z+.33,2.7,7.1,.94,.97)
    panel('thumb pad',oxide,x,y+1.44,z-.86,2.26,3.67,.56,.31)
    for j in (-1,0,1):panel('grip land',steel,x,y+1.75,z-.86+j*.73,1.68,.29,.13,.14)
    stud(x,y+1.44,z+2.46,.62)
# Fixed mounting bay below the equipment drawer. Its slides travel toward -Y.
zone='Exchange cradle';support='C02 service worktop, bolted to part_02440, forward of side return'
reverse=True
panel('isolation pad',seal,-145,-314.50,94,48.3,91.7,5.1,.52)
insert(-145,-313.98,94,47.7,91.1,4.8,skin,2.4)
for x in (-163.5,-126.5):
    for z in (55,133):stud(x,-312.972,z,.91)
# Folded cheeks bridge the former 27 cm gap. Closed web at the rear, relieved leading edge.
for x in (-161,-129):
    panel('root shoe',oxide,x,-312.972,74.52,8,42,2,1.9)
    for z in (57.8,90.8):stud(x,-311.072,z,.86)
    cheek('pressed knee',x,4.81,[(-311.072,60),(-311.072,87.98),(-287.56,87.98),(-287.56,82.41),
        (-289.8,80.4),(-293.5,77.7),(-296.2,74.9),(-300.1,69.7),(-304.2,63.3),(-307.4,60)],oxide,.52)
    for s in [-1,1]:
        cheek('gusset flange',x+s*2.76,.71,[(-311.07,61),(-311.07,82),(-290,82),(-295,79),(-300,74),(-306,64)],oxide,.26)
    pin('swaged boss',steel,(x-3.22,-306,75),(x+3.22,-306,75),2.76,40)
    for s in (-1,1):
        pin('locking recess',ink,(x+s*3.22,-306,75),(x+s*3.36,-306,75),1.26,6)
block('rear ledge',oxide,(-145,-300.266,91.96),(43.9,25.412,7.96),.69)
panel('drip insert',cork,-145,-300.25,95.94,40,21,2,.33,True)
for x in [-161,-129]:
    block('tray stop',satin,(x,-309.4,96.78),(5.2,1.3,1.02),.39)
# Standby cover protects the closed diagnostic interface.
panel('service socket',oxide,-145,-312.972,117,32,17.4,2.58,1.46)
for x in (-152,-138):
    pin('receptacle',steel,(x,-311.512,117),(x,-310.27,117),5.22,40)
    pin('gaiter',cork,(x,-310.27,117),(x,-307.75,117),4.71,40)
    panel('tab',satin,x,-307.75,117,6.21,1.8,.82,.68)
    pipe('tether',ink,curve((x+3.8,-309,117),(x+6.8,-308,112),(x+2.1,-307,108),(x,-311.51,110)),.31,12)
reverse=False
# Service spine brings the shelf into the same plane as the nearby rescue equipment.
frame=(-190.8,1)
zone='Locker spine';support='aft transverse wall part_02303 and service unit end at X -167.5'
insert(-252,0,142,63,161,5.8,skin,1.63)
for u in (-278,-226):
    for z in (69,214):stud(u,.6846,z,.8)
# One returned console skirt, with visible stainless lip under the stationary rim.
block('bridge flange',oxide,(-254,11.9923,90),(51,22.6154,7.08),.74)
block('end extrusion',satin,(-254,11.9923,93.97),(51,22.6154,.86),.31)
for u in (-274,-234):
    block('isolator foot',oxide,(u,1.78,72),(8,2.19,27),.76)
    for z in (61,82):stud(u,2.875,z)
    # A pair of webs connects the bottom rail to the folded skirt.
    for off in (-2.22,2.22):
        cheek('skirt web',u+off,1.24,[(2.875,64),(2.875,86.46),(22.9,86.46),(22.9,82.7),(17.1,80.9),(12.9,78),(9.2,74),(5.2,64)],oxide,.36)
# Thin vertical wall track stays clear of the screen and jar.
for u in (-274.9,-229.1):
    panel('retaining channel',oxide,u,.6846,147,3.86,97,1.64,.89)
    panel('inset',seal,u,1.5746,147,1.62,93,.71,.15)
    for z in (106,186):stud(u,1.7246,z,.66)
insert(-252,.6846,145,36,78,3.4,ivory,1.13)
grille(-252,1.1592,117,30,12,5)
for u in (-264,-240):stud(u,1.1592,147)
# Clamp the display to a ball-ended cast arm. Probe returns 25 degrees about +Z, cm.
sideprobe=root/'probeside-M02R2-H08R3DHab14F18A-C02/geometry.json'
for it in json.loads(sideprobe.read_bytes())['items']:
    if it.get('visible') and it.get('lod0Indices'):
        refs[it['queryId']]=(transforms(it),np.array(it['lod0Indices']).reshape(-1,3))
angle=math.radians(25)
def monitor(u,d,h):
    return Vector((-140+u*cs(angle)-d*sn(angle),245+d*cs(angle)+u*sn(angle),165+h))
v=refs['part_02596'][0]-[-140,245,165]
assert abs((v@np.array([-sn(angle),cs(angle),0])).max()-4.33)<.01
zone='Monitor hinge';support='C02 monitor rear shell and clevis, 25 degree yaw'
frame=None
normal_emit=emit
def inDisplay(label,mat,bm,bevel=0,smooth=False):
    for v in bm.verts:v.co=monitor(*v.co)
    normal_emit(label,mat,bm,bevel,smooth)
emit=inDisplay
# Wrap the three exterior faces, keeping both keys and the entire illuminated area exposed.
form('boot',oxide,0,0,0,48.26,32.95,1.89,[(.37,-4.78),(.11,-4.54),(0,-3.98),(0,3.78),(.32,4.39),(.52,4.39),(.52,3.74),(.52,-3.96),(.72,-4.46),(2.54,-4.46),(2.54,-4.78)])
rim('lip',satin,0,-4.95,0,46.66,31.32,1.4,.33,.17)
for x in (-22,22):
    for z in (-14,14):stud(x,-5.05,z,.5)
# Two-piece case with a service split and a heat path on the returned side.
form('perimeter gasket',seal,0,0,0,48.32,33.01,1.92,[(.08,-2.33),(0,-2.29),(0,-2.07),(.08,-2.03)])
for u in (-1,1):
    cheek('extractor lip',u*24.182,.104,[(-.54,-8.8),(2.58,-8.8),(2.58,8.8),(-.54,8.8)],seal,.048)
    for i in range(-5,6):
        block('heat fin',oxide,(u*24.34,.98,i*1.45),(.22,3.05,.58),.105,-.18)
    for z in (-12,12):
        pin('bezel stud',satin,(u*24.13,.97,z),(u*24.29,.97,z),.58,24)
        pin('torx',ink,(u*24.29,.97,z),(u*24.303,.97,z),.3,6)
# Rear gland has a ribbed strain relief and a second outlet on the wall bracket.
pin('cable nut',satin,(-16,4.33,-10),(-16,5.56,-10),1.75,6)
pipe('boot ferrule',cork,[(-16,j,-10) for j in (5.56,5.96,6.9,7.3,8.45)],[1.45,1.5,1.45,1.1,.99],24)
panel('hinge heel',oxide,0,4.33,0,26,21,3.2,1.82)
for x in [-9,9]:
    for z in [-7,7]:stud(x,6.15,z,.78)
for z in [-4.65,4.65]:
    panel('cheek',satin,0,6.15,z,10,1.72,.76,6.44)
    turn('end washer',steel,0,11.27,[(z-.85,3.36),(z-.65,3.6),(z+.65,3.6),(z+.85,3.36)],36)
emit=normal_emit
tip=monitor(0,11.27,0)
for x,y in [(-181.23,252),tuple(tip[:2])]:
    turn('pivot',oxide,x,y,[(159,2.47),(159.46,2.83),(160.56,2.83),(161.24,3.62),(168.76,3.62),(169.44,2.83),(170.54,2.83),(171,2.47)])
    pin('torque cap',satin,(x,y,171),(x,y,171.54),2.12,32)
    pin('key',ink,(x,y,171.54),(x,y,171.67),1.26,6)
lo=Vector((-181.23,252,165));v=(tip-lo).normalized()
for j in [-1,1]:
    path=[lo.lerp(tip,t)+Vector((0,0,2.14*j)) for t in [.064,.12,.22,.54,.79,.91,.939]]
    pipe('casting',oxide,path,[1.63,1.65,1.39,1.24,1.36,1.69,1.63],24)
plug=monitor(-16,8.45,-10)
pipe('display loom',cork,curve(plug,plug+Vector((-4.1,8.79,0)),(-171,260,141),(-184.44,252,145),32),.85,24)
frame=(-190.8,1)
panel('feed cover',oxide,-252,1.1692,145,10,6,1.2,.93)
pin('wall gland',satin,(-252,2.0992,145),(-252,3.44,145),2.22,6)
pin('grommet',cork,(-252,3.44,145),(-252,6.36,145),1.42,32)
panel('base',oxide,-252,1.1692,165,19,20,3.4,2.03)
for x in (-259,-245):
    for z in (158,172):stud(x,3.1992,z,.88)
for z in (160.35,169.65):
    block('clevis',satin,(-252,6.38,z),(8.1,6.36,1.71),.46)
    pin('boss',satin,(-252,9.57,z-.855),(-252,9.57,z+.855),3.5,36)
frame=None

frame=(-190.8,1)
# Equipment at the door is on four separate pads with a removable back lip.
zone='Aft fixtures';support='near-side skin of part_02303; existing boxes retained'
for x,z,w,h in [(-140,142,38.7,28.3),(-140,92,32.9,34.5)]:
    rim('damped mount',oxide,x,0,z,w,h,3.03,1.11,.51)
    for side in (-1,1):
        for dz in (-h/2+1.05,h/2-1.05):stud(x+side*(w*.5-4),.51,z+dz,.55)
# Uses the existing box faces, no second shell over the lid.
for x in (-149.9,-130.1):clasp(x,10.7,84.5)
panel('breather rib',oxide,-140,10.7,81.65,12.4,1.68,.72,.45)
for x in (-140,):
    panel('medical kit pull land',oxide,x,9.6,136.13,16.46,3.8,1.79,.46)
    panel('shaped pull',satin,x,10.06,136.47,14,1.42,.63,1.28)
# Align the lower kick returns to the original door strips.
for x0,sign in [(-190.8,1),(406.5,-1)]:
    frame=(x0,sign)
    zone='Transit casings';support='return and removable lower liner of transverse bulkhead'
    for s in (-1,1):
        # A stepped reveal with a replaceable bumper. It lies outside the 180 cm opening.
        u=s*101.98
        panel('carrier',oxide,u,.4,112,1.77,211,.84,.57)
        panel('carrier backing',seal,u,0,123,1.67,116,.81,.4)
        panel('rubber cushion',cork,u,.97,112,1.67,206,.77,.68)
        for z in (14,65,156,208):stud(u,1.65,z,.46)
        # A hand must fit behind the bar. The formed tube returns to two real saddle feet.
        t=s*(109 if sign>0 else 106)
        for z in (87,123):
            panel('saddle',oxide,t,0,z,5.5,7.9,1.65,.64)
            for h in (z-2.82,z+2.82):stud(t,.64,h,.59)
            pin('root ferrule',satin,(t,.64,z),(t,2.48,z),1.96,36)
        path=[(t,2.48,87),(t,4.96,87)]
        path.extend((t,4.96+2.85*sn(q),89.85-2.85*cs(q)) for q in np.linspace(.12,pi/2,14))
        path+= [(t,7.81,120.15)]+[(t,4.96+2.85*cs(q),120.15+2.85*sn(q)) for q in np.linspace(.12,pi/2,14)]
        path.append((t,2.48,123))
        pipe('mandrel return',satin,path,1.46,32)
        turn('soft grip',cork,t,7.81,[(92,1.45),(92.23,1.78),(92.5,1.89),(93.1,1.89),(93.4,1.75),(97,1.69),(105,1.76),(113,1.69),(116.6,1.75),(116.9,1.89),(117.5,1.89),(117.77,1.78),(118,1.45)],40)
        for z in (91.45,118.15):
            turn('grip collar',steel,t,7.81,[(z,1.46),(z+.07,1.65),(z+.32,1.65),(z+.4,1.46)],36)
        for z in (66,):
            panel('collar',oxide,s*108,0,z,7.1,8,1.78,.4)
            stud(s*108,.4,z)
        h=24 if sign>0 else 21
        insert(s*130,.45 if sign<0 else 0,17,39,h,3.61,oxide,1.24)
        for x in (116,144): stud(s*x,.9208 if sign<0 else .5208,17,.85)
        # Bump strips have a clipped endcap at the floor rather than an abrupt UV line.
        for x in (s*132,):
            panel('toe rail',satin,x,0,3.69,56,1.83,.84,.94)
        if sign>0:
            panel('flashing',oxide,s*161.6,0,125,2.72,127,1.31,.36)
            panel('snap trim',ivory,s*161.6,.36,125,1.65,125,.78,.64)
            for z in (70,167):stud(s*161.6,1,z,.43)
        else:
            insert(s*180.5,0,87.5,33.5,54.4,3.95,oxide,1.36)
            grille(s*180.5,.5712,76,27,12,6)
            for x in (166,190):stud(s*x,.5712,106,.57)
        # Recessed edge above the doorway, inboard of the ceiling skin.
        panel('header seat',oxide,s*124,0,221,43,2.22,.98,.56)
    if sign<0:
        for u in (120,148):clasp(u,9,132)
        frame=None
    else:
        for u in (-253,-193):
            insert(u,0,31,57,47.6,4.2,oxide,1.66)
            for x in (u-20,u+20):stud(x,.6972,46,.82)
            for j in range(3):panel('toe press',rail,u,.6972,18+j*3.23,42,1.54,.7,.39)
frame=None
# The wall-mounted dining light is tied into the raceway above its two hangers.
reverse=True
zone='Mess plenum';support='part_00197 mounted forward face at Y 293.4. No loose decorative plates.'
insert(199.9,-293.39,210.45,170.2,50.1,5.7,skin,2.22)
for x in [120.9,278.9]:
    for z in (191,229.9):stud(x,-292.4576,z,.82)
# Access lid and a deep, lipped, dust baffle. Matched folds, asymmetric function.
for x,w in [(151,53),(232.2,89.5)]:
    rim('joint rubber',oxide,x,-292.4576,210.15,w,32.8,3.51,.52,.29)
    if x==151:
        insert(x,-292.4576,210.15,w-1.45,31.35,3,ivory,1.52)
        panel('pull seat',seal,x,-291.8192,202.45,14,3,1.44,.23)
        panel('folded tab',satin,x,-291.5892,202.85,12,1.51,.73,.54)
        for dx in [-19,19]:stud(x+dx,-291.8192,219,.78)
    else:
        panel('damper pad',ivory,x,-292.4576,210.15,w-1.52,31.28,2.76,.51)
        grille(x,-291.9476,210.15,74,16.8,8)
        for dx in (-22.6,22.6):
            panel('anti-buzz comb',satin,x+dx,-290.96,210.15,1,15,.41,.49)
        for dx in [-40,40]:stud(x+dx,-291.9476,210.15,.86)
# The lamp hangs on the original wall cleats. Leave a real gap below the return grille.
# Downward facing cover with diffusing lens and two sprung stops.
panel('lamp diffuser',lampmat,204.5,-284,174.019,104,7.16,2.2,.046,True)

# The photos had a clip at the top but floated off the bulkhead by 2.95 mm.
# Fit a fabric board behind the existing prints; leave the image area and caption clear.
zone='Postcard rail';support='part_00197 near Y293.40, photos in front of Y293.105'
panel('felt backing',twill,153.2,-293.39,114.64,64.51,27.66,2.75,.267)
rim('cloth edging',oxide,153.2,-293.39,118.1,65.41,35.51,3.12,.75,.5)
for x in (125,181.4):
    for z in (103.4,126.5):stud(x,-293.123,z,.47)
# Four-panel underside with replaceable kick strip and cable clips.
for x in [229.4,]:
    insert(x,-293.39,43,46 if x<150 else 65,46,4.7,skin,1.64)
    for k in (-16,16):stud(x+k,-292.7012,58,.63)
# The existing footrest is retained. Use a replaceable corner cap and sill above the door.
zone='Airlock returns';support='fixed jamb between the 321 cm plane and side liner, leaves run at 326 cm'
for side in [-1,1]:
    x=side*109.1
    panel('hard return',satin,x,-320.5,133,3.1,219,1.46,1.48)
    panel('resilient seal',cork,x,-319.02,133,2.27,216,1.11,1.43)
    for z in (34,95,183,231):stud(x,-317.59,z,.76)
    for z in (72,175):
        panel('wiper bridge',steel,side*99.26,-320.5,z,12.2,2,.85,.75)
reverse=False
# The small light rectangle at the foot of the berth is part of a shared cabin mesh.
# Reuse its four exposed factory screws and the actual X405.21 plane as a grip carrier.
zone='Berth kick pad';support='part_00199 X405.21, foot of port berth, keep the existing four bolts accessible'
frame=(406.5,-1)
panel('scuff insert',oxide,-179.8,1.30,13.8,30.3,16.38,4.61,.45)
panel('heel rubber',cork,-179.8,1.75,13.8,29.0,15.2,4.14,.38)
for j in (-1,0,1):
    panel('raised tread',oxide,-179.8,2.13,13.8+j*3.55,26.8 if j==0 else 24.2,1.92,.91,.48)
frame=None
# Berth. A removable organizer with unequal loads on one common mounting channel.
zone='Berth organizer';support='part_01301 at Y -305.84, pockets sewn into a continuous backing'
panel('felt pad',cork,211,-305.84,177.6,109,26.5,2.43,.8)
panel('canvas lining',twill,211,-305.04,177.6,108.3,25.82,2.19,.47)
for z in (165.84,189.36):
    panel('rolled stay',oxide,211,-304.57,z,107.4,1.47,.68,.97)
    for x in (159.46,189.6,227.1,263.2):stud(x,-303.6,z,.58)
def sling(x,w,h,full,index):
    def xyz(u,v):
        q=sn(pi*u);mid=2*u-1
        bow=(.2+full*(q**.62))*(sn(1.81*v)**.74)
        fold=(.66*sn(17*u+4*v+index)+.17*sn(31*u-1.74*v))*q*(1-v*.79)*sn(pi*v)**.6
        sag=(2.9+.58*index)*q**1.28+.31*sn(8*u+index)*q
        return Vector((x+mid*w*.5,-304.56+bow+fold,167+h*v-sag*v*v+.22*sn(8*u+index)*q*v))
    bm=bmesh.new();N=60;M=26
    for depth in (0,.23):
        grid=[[bm.verts.new(xyz(i/N,j/M)+Vector((0,depth,0))) for i in range(N+1)] for j in range(M+1)]
        for j in range(M):
            for i in range(N):bm.faces.new([grid[j][i],grid[j][i+1],grid[j+1][i+1],grid[j+1][i]])
        loop=grid[0]+[row[-1] for row in grid[1:-1]]+grid[-1][::-1]+[row[0] for row in grid[-2:0:-1]]
        if depth:
            for i in range(len(loop)):bm.faces.new([loop[i-1],loop[i],prev[i],prev[i-1]])
        prev=loop
    emit('bias cut pocket',twill,bm,0,True)
    def track(v,l):return [xyz(i/N,v)+Vector((0,l,0)) for i in range(N+1)]
    pipe('folded rim',cork,track(1,.18),.51,16)
    pipe('welt',linen,track(.948,.225),.113,10)
    pipe('lower fold',twill,track(0,.18),.33,12)
    for u in [0,1]:
        panel('reinforcement',cork,x+(u-.5)*w,-304.57,167+h*.5,1.29,h+.51,.6,.76)
    loc=xyz(.5,.86)
    panel('pull loop',oxide,loc.x,loc.y+.13,loc.z+.42,3.36,4.08,.81,.71)
    stud(loc.x,loc.y+.84,loc.z,.77)
    if index==1:return
    # Folded booklet goes into the mouth, held by the cloth rather than floating above it.
    ww=15.4 if index==0 else 18.4
    top=188.1 if index==0 else 188.47
    block('paper stack',ivory,(x,-302.95,182.44),(ww,1.36,2*(top-182.44)),.26)
    for off in (-.78,.78):
        block('wrap',blue if index else bronze,(x,-302.95+off,182.46),(ww+.42,.2,2*(top-182.34)),.092)
    panel('index strip',satin,x,-302.07,top-1.45,ww*.69,.39,.19,.061)
    panel('page tab',amber,x+ww*.26,-302.04,top-.6,1.9,1.56,.22,.16)
for i,r in enumerate(((174.8,27.64,17.23,6.58),(208.5,35.5,20.31,4.28),(245,33.7,17.18,7.24))):sling(*r,i)
# An annular seat clears the existing recessed lamp body and its internal liner.
zone='Reading lamp';support='bedhead skin part_00156, lens and pool of light retained'
form('isolation ring',cork,113.65,-297.99,128.15,20.85,20.85,10.42,[(.16,0),(.02,.1),(0,.38),(.23,.62),(.91,.62),(.91,0)])
form('cast seat',bronze,113.65,-297.37,128.15,20.12,20.12,10.05,[(.03,0),(0,.2),(.19,.36),(.53,.39),(.53,0)])
panel('dimmer base',oxide,113.65,-297.99,105.4,14.21,6.3,2.45,.84)
rim('switch seal',seal,113.65,-297.15,105.4,13.7,5.88,2,.47,.37)
for x in (110.42,116.88):
    panel('rocker',satin,x,-297.15,105.4,5.58,4.42,1.1,.69)
    panel('engraving',ink,x,-296.46,105.4,2,.34,.14,.06)
    if x>114:panel('up',ink,x,-296.46,105.4,.34,2,.14,.06)
# The shelf retains the four books under acceleration. Stops clear the existing wrist instrument.
zone='Book cradle';support='two bent ends with socket feet on part_00155 top Z105.20'
for x in (299.45,341.72):
    panel('keeper foot',oxide,x,-277.4,105.21,4.56,4.19,1.16,.71,True)
    turn('spigot',satin,x,-277.4,[(105.92,1.6),(106.2,1.6),(106.52,1.42),(107.67,1.16),(107.8,1.09)],32)
pipe('keeper',satin,[(299.45,-277.4,107.8)]+[(301.3-1.85*cs(t),-277.4,111.6+1.85*sn(t)) for t in np.linspace(0,pi/2,13)]+[(339.87+1.85*sn(t),-277.4,111.6+1.85*cs(t)) for t in np.linspace(0,pi/2,13)]+[(341.72,-277.4,107.8)],.77,24)
pipe('bound sleeve',cork,[(x,-277.4,113.45) for x in (302,302.21,303,338.2,338.97,339.17)],[.78,1.08,1.07,1.07,1.08,.78],32)
# Side saddles on the shelf hold the tape clear of the bar and book spines.
zone='Tape cradle';support='part_00155 shelf surface, bottom of part_02638'
for side in (-1,1):
    cx=336.6+side*6.24
    panel('clip foot',oxide,cx,-268.84,105.21,2.03,6.13,.88,.47,True)
    pipe('spring cheek',satin,[(cx,-268.71,105.68),(cx,-268.71,106.2),(cx-side*.41,-268.71,107.73),(cx-side*.41,-268.71,108.39)],.38,18)
    pin('cushion',cork,(cx-side*.41,-270.03,108.36),(cx-side*.41,-267.39,108.36),.88,28)
# Only a checksummed library can replace the four original bed meshes. Keep the curtain.
if os.getenv('K01_HAB_TEXTILES'):
    package=Path(os.environ['K01_HAB_TEXTILES'])
    assert package.is_absolute()
    ch=json.loads((package/'changes-h18.json').read_bytes())
    assert ch['ticket']=='ZG-K01-HAB-H18-SOFTGOODS' and ch['installed'] is False
    assert ch['baseline']['modelSHA256']==old['modelSHA256']
    lib=package/'K01-HAB-H18-softgoods.blend'
    assert sha(lib)==ch['librarySHA256']==os.environ['K01_HAB_TEXTILES_SHA256']
    report=json.loads((package/'check.json').read_bytes())
    assert report['librarySHA256']==ch['librarySHA256']
    assert not report['fails'] and not report['crossings'],report['fails']
    expected={'H18 | Sleep | '+k for k in ('duvet','pillowcase','pillow insert','fitted sheet')}
    assert set(ch['append'])==set(report['inventory']['objects'])==expected
    gone={'H14 | Sleep | '+k for k in ['duvet','piped seam','pillow','piped seam.001']}
    assert gone=={q['object'] for q in ch['delete']}
    assert gone<={r['object'] for r in parts[:kept]}
    for key in gone:bpy.data.objects.remove(bpy.data.objects[key],do_unlink=True)
    kept-=len(gone)
    parts[:]=[r for r in parts if r['object'] not in gone]
    items={r['object']:r for r in ch['changes']}
    assert len(items)==len(ch['changes']) and set(items)==set(ch['append'])
    with bpy.data.libraries.load(str(lib),link=False) as (donor,receive):
        assert set(donor.objects)==set(items)
        receive.objects=list(items)
    for o in receive.objects:
        row=items[o.name]
        assert o.type=='MESH' and not o.modifiers and not o.parent and not o.animation_data
        assert row['action']=='add' and row['finish'] in (linen,twill,ivory) and row['zone']=='Sleep'
        mat=o.data.materials[0]
        assert mat.name.split('.')[0]==row['finish'] and len(o.data.materials)==1 and o.data.uv_layers.active
        if any(k in out.name for k in ('19B22B','19B22C')) and o.name in ('H18 | Sleep | fitted sheet','H18 | Sleep | pillow insert'):
            assert row['finish']==ivory
            row['finish']='Percale1041'
            if not bpy.data.materials.get('Percale1041'):
                percale=bpy.data.materials.new('Percale1041')
                percale.diffuse_color=(.725,.698,.628,1)
        o.data.materials[0]=bpy.data.materials[row['finish']]
        if not mat.users:bpy.data.materials.remove(mat)
        coll.objects.link(o)
        o.data.calc_loop_triangles()
        assert len(o.data.loop_triangles)==row['triangles']
        v=np.array([tuple(o.matrix_world@q.co) for q in o.data.vertices])*[1,-1,1]
        assert np.allclose(v.min(0),row['boundsMin'],atol=.001) and np.allclose(v.max(0),row['boundsMax'],atol=.001)
        if '19B22C' in out.name:
            sys.path.insert(0,str(Path(__file__).resolve().parent))
            from loft1041 import settle
            settle(o,row,unfold='21C22D' in out.name)
        parts.append(row)
    old['textileLibrary']=dict(sha256=ch['librarySHA256'],author=ch['author'],ticket=ch['ticket'],added=list(items),removed=sorted(gone))
if '22C21' in out.name:
    gal=Path(__file__).resolve().parents[3]/'Starship-Interior/artifacts/gameplay-art/ART-SHIP-K01-interior-detail-v1/candidate-h21-galley-fabrication'
    design=json.loads((gal/'changes-h21.json').read_bytes())
    cert=json.loads((gal/'check.json').read_bytes())
    assert design['ticket']=='ZG-K01-HAB-H21-GALLEY-FABRICATION' and not design['delete'] and not cert['fails']
    original=root/'H08R3DHab14F18K'
    assert sha(original/design['baseline']['model'])==design['baseline']['modelSHA256']
    assert sha(original/'changes.json')==design['baseline']['changesSHA256']
    library=gal/'K01-HAB-H21-galley.blend'
    assert sha(library)==design['librarySHA256']==cert['librarySHA256']=='6e1eb6251f59c0be8d2cb6ca04fc9f165a85bfa1f803abf3ff9009f3e6e20ef3'
    entries={r['object']:r for r in design['changes']}
    assert len(entries)==132 and not set(entries).intersection(bpy.data.objects.keys())
    with bpy.data.libraries.load(str(library),link=False) as (galSource,galSink):
        assert set(galSource.objects)==set(entries)==set(design['append'])
        galSink.objects=list(entries)
    for ob in galSink.objects:
        row=entries[ob.name]
        assert ob.type=='MESH' and not ob.modifiers and not ob.parent and not ob.animation_data
        assert row['action']=='add' and not row.get('movesWith')
        material=ob.data.materials[0]
        assert material.name.split('.')[0]==row['finish'] and len(ob.data.materials)==1
        ob.data.materials[0]=bpy.data.materials[row['finish']]
        if not material.users:bpy.data.materials.remove(material)
        coll.objects.link(ob)
        ob.data.calc_loop_triangles()
        assert len(ob.data.loop_triangles)==row['triangles']
        pts=np.array([tuple(ob.matrix_world@q.co) for q in ob.data.vertices])*[1,-1,1]
        assert np.allclose(pts.min(0),row['boundsMin'],atol=.001) and np.allclose(pts.max(0),row['boundsMax'],atol=.001)
        if ob.name=='H21 | Induction | joint fillet' and '22C21A' not in out.name:
            # Place seal bead outside both contact faces; 0.06 mm fitting allowance.
            world=ob.matrix_world.copy()
            inv=world.inverted()
            from mathutils import Vector
            for vert in ob.data.vertices:
                v=world@vert.co
                dx,dy=v.x+117.275,v.y-221.875
                n=Vector((dx-min(28.245,max(-28.245,dx)),dy-min(26.295,max(-26.295,dy)),0)).normalized()
                vert.co=inv@(v+.006*n+Vector((0,0,.006)))
            ob.data.update()
            pts=np.array([tuple(world@q.co) for q in ob.data.vertices])*[1,-1,1]
            row.update(boundsMin=pts.min(0).tolist(),boundsMax=pts.max(0).tolist(),fitClearanceCm=.006)
        parts.append(row)
    old['kitchenLibrary']=dict(sha256=design['librarySHA256'],author=design['author'],ticket=design['ticket'],count=len(entries))
if '22C21C' in out.name:
    exec((folder/'cold1040.py').read_text(encoding='utf8'))
    if '21C22DE' in out.name:exec((folder/'chilled1040.py').read_text(encoding='utf8'))
    if '21C22DEF' in out.name:exec((folder/'liner1040.py').read_text(encoding='utf8'))
    if '22DEF23' in out.name:exec((folder/'dining1042.py').read_text(encoding='utf8'))
    if '24A' in out.name or '24B' in out.name:
        from passage1043 import add_passage
        old['passageLibrary']=add_passage(dine.parent, root, parts, coll, sha, '24B' in out.name)
if '25A' in out.name:
    from contact_uv1045 import assign
    old['contactMapping']=assign(parts)
if any(k in out.name for k in ('47A','47B','47C')):
    from cloth1047 import append as append_cloth
    old['clothLibrary']=append_cloth(dine.parent/'candidate-h22-cloth-load',root,parts,kept,coll,'47A' not in out.name,'47C' in out.name,.009 if '47CD' in out.name else .032,relax='47CD48B' in out.name and '47CD48B3' not in out.name)
    kept-=len(old['clothLibrary']['deleted'])
    if '47CD48B3' in out.name:
        from drape1049 import warp
        towels={r['object'].split(' | ')[-1]:r for r in parts if r['zone']=='Rail towel'}
        pattern=towels['folded towel']['grid'].copy()
        for i,key in enumerate(('folded towel','overlocked selvedges')):
            row=towels[key]
            ob=bpy.data.objects[row['object']]
            lay=warp(ob,pattern,i)
            if not i:assert lay['maxLengthErrorCm']<.01
            pts=np.array([tuple(ob.matrix_world@v.co) for v in ob.data.vertices])*[1,-1,1]
            row.update(lay=lay,boundsMin=pts.min(0).tolist(),boundsMax=pts.max(0).tolist())
exec(base7[base7.index("for row in parts[:kept]:\n    bpy.data.objects"):].replace("print('H07'","print('Hab18'"))

