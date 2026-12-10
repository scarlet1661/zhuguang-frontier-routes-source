"""K-01 living deck. Run against the editable H08R3D blend, ship centimetres."""
from pathlib import Path
r2=(Path(__file__).resolve().parent/'model_h08.py').read_text(encoding='utf8')
exec(r2[:r2.index("\nretire=old")].replace("K01-HAB-H07R2","K01-HAB-H08R3D").replace("'H08 | '","'H14 | '"))
retire=old['retire']
def measured():return {k:v for k,v in refs.items() if k not in retire}
exec(r2[r2.index('exec(base7[base7.index("satin='):r2.index("zone='Kitchen frame'")])

retire += ['part_%05d'%v for v in (160,161,1296,1297,1298,1307,1308,1309,1310,1360,1361)]
assert set(retire)<=set(refs)
# White floor cover and its four captive heads. Check the source positions before substitution.
covers={r['id']:r for r in json.loads((folder.parents[1]/'SourceData/import-manifest.json').read_bytes())['parts']}
for i in range(1937,1942):
    key='part_%05d'%i
    lo,hi=(np.array(covers[key][q]) for q in ['boundsMin','boundsMax'])
    assert (lo>=[5.9,-39.1,2.1]).all() and (hi<=[54.1,39.1,3.8]).all()
    retire.append(key)
for r in parts[:]:
    if 'fire extinguisher on bracket' in r['object']:
        bpy.data.objects.remove(bpy.data.objects[r['object']],do_unlink=True);parts.remove(r)
kept=len(parts)
deck,linen,twill,ivory,oxide='Deck1036','Canvas1036','Twill1036','Ivory1036','Anodic1036'
frame=None
baseemit=emit
def emit(label,mat,bm,bevel=0,smooth=False):
    if frame:
        x0,sign=frame
        for v in bm.verts:
            u,d,h=v.co;v.co=(x0+sign*d,-sign*u,h)
    baseemit(label,mat,bm,bevel,smooth)
    if mat not in (deck,linen,twill,ivory,oxide):return
    m=coll.objects[-1].data
    uv=m.uv_layers.new(name='Surface')
    scale={deck:38,linen:42,twill:26,ivory:30,oxide:20}[mat]
    for f in m.polygons:
        for i in f.loop_indices:
            x,y,z=m.vertices[m.loops[i].vertex_index].co
            uv.data[i].uv=((x if abs(f.normal.x)<.74 else y)/scale,(z if abs(f.normal.z)<.74 else y)/scale)
def bay(n,m,x,y,z,w,h,r,t):
    panel(n,m,x,y,z,w,h,r,t)
def fast(x,y,z,r=.52):
    pin('captive flange',satin,(x,y,z),(x,y+.12,z),r,20)
    pin('socket',seal,(x,y+.12,z),(x,y+.135,z),r*.47,6)
def grille(x,y,z,w,h,count):
    panel('return shadow',seal,x,y,z,w,h,1.1,.21)
    rim('pressed lip',satin,x,y+.21,z,w,h,1.1,.59,.42)
    for j in range(count):
        block('rolled baffle',oxide,(x,y+.55,z+(h-2.4)*((j+.5)/count-.5)),(w-1.34,.69,.34),.145,-.46)
# H09. Deep door reveals and low decontamination grilles on the inner liner.
for x0,side in [(-190.8,1),(406.5,-1)]:
    zone='Passage';support='inner transverse bulkhead, clear of sliding door pockets'
    frame=(x0,side)
    for s in [-1,1]:
        u=s*99
        panel('reveal extrusion',oxide,u,0,113,3.36,211,1.36,.93)
        panel('weather lip',satin,u-s*.97,.93,113,.66,208,.32,.24)
        for z in (27,195):
            panel('strike keeper',steel,u+s*.24,.93,z,2.65,11,1,.61)
            for dz in (-3.8,3.8):fast(u+s*.24,1.54,z+dz,.41)
        grille(s*134,0,42.8,43,12.6,6)
        for z in (180,194):
            for dx in (0,37):fast(s*(113+dx),0,z,.72)
        rim('service jamb',ivory,s*130.5,0,187,44,21.5,3,1.07,.68)
        panel('liner recess',oxide,s*130.5,0,187,41.7,19.2,2,.26)
        panel('clipped service face',shell,s*130.5,.26,187,40.8,18.3,1.76,.36)
        panel('recess pull',seal,s*130.5,.62,183,10,1.72,.81,.12)
        panel('return lip',satin,s*130.5,.74,183.4,8.9,.63,.29,.22)
    grille(0,0,234.1,90,10,5)
    for s in [-1,1]:
        panel('header transition',ivory,s*71,0,234.1,48,11,2.48,.86)
        for dx in (-18,18):fast(s*71+dx,.86,234.1)
frame=None
zone='Deck cassettes';support='bonded top course, deck plate; clear of yellow edge lines'
for i,(lo,hi) in enumerate([(-101,-18),(-17.5,66),(66.5,165),(165.5,253),(253.5,348)]):
    x=(lo+hi)/2;w=hi-lo
    panel('vibration bed',seal,x,0,1.62,w,123,3.3,.19,True)
    rim('chamfered seat',oxide,x,0,1.81,w-.22,122.8,3.1,1.55,.36,True)
    panel('tread insert',deck,x,0,1.81,w-3.55,119.4,1.63,.31,True)
    if i in [0,1,3]:
        if i==1:x=30
        rim('hatch witness',satin,x,0,2.12,49,78,4,.82,.18,True)
        panel('grip field',oxide,x,0,2.12,46.65,75.65,2.96,.16,True)
        for s in [-1,1]:
            panel('finger well',seal,x,s*27,2.28,16,5,2,.09,True)
            pin('lift bar',satin,(x-7.8,s*27,2.52),(x+7.8,s*27,2.52),.34,16)
            for j in [-1,1]:pin('pivot',steel,(x+j*7.69,s*27,2.28),(x+j*7.69,s*27,2.82),.76,20)
    for k in (-1,1):
        for s in (-1,1):
            turn('quarter turn',satin,x+k*(w/2-5),s*55,[(2.12,1.36),(2.24,1.36),(2.31,1.11)],24)
            block('driver slot',seal,(x+k*(w/2-5),s*55,2.319),(1.26,.22,.03),.012)
for x,z in [(-125,2.12),(373,2.05)]:
    for s in (-1,1):
        panel('sill shoe',satin,x+s*19.6,0,z,2.45,126,1,.32,True)
        for j in range(3):panel('sill grip',deck,x+s*(4+j*5),0,z,2.28,117,.9,.16,True)
zone='Overhead';support='forward and aft liner access returns at station frames'
for x,y in [(-80,225),(363,224),(84,-224),(218,221)]:
    rim('air return bezel',ivory,x,y,252.98,61,44,5.2,2.2,1.4,True)
    panel('absorption backing',seal,x,y,253.89,56.6,39.6,3,.49,True)
    for j in range(-6,7):
        block('rounded slat',oxide,(x,y+j*2.9,253.28),(55.4,1.12,1.21),.38,.21)
    for j in (-1,1):block('comb',satin,(x+j*19,y,252.52),(.98,38,.35),.15)
for side in (-1,1):
    for u in ((43,312) if side>0 else (312,)):
        panel('liner clamp',oxide,u,side*144,253.77,3.8,65,1.6,.61,True)
        for j in [-1,1]:pin('button head',satin,(u,side*144+j*29,253.5),(u,side*144+j*29,253.77),.77,20)

# H10. Leave original screens, meals, cushion, thermal warning and slab in place.
zone='Dining';support='satin edge, tabletop service rail and folding seat'
# Two legacy tubes run into the old 303 cm skin, offset from these brackets.
# Re-seat their replacements on the same 185/274 webs and close both ends.
for x in (185,274):
    panel('stud plate',oxide,x,290.0,36.5,10.8,14.6,2.1,3.4)
    for dx in [-3.48,3.48]:
        pin('stud head',satin,(x+dx,289.61,32.6),(x+dx,290,32.6),.85,24)
    block('socket pad',oxide,(x,216,82.34),(12.6,10.06,3.12),.91)
    lo=Vector((x,284.45,36.5));hi=Vector((x,216,76.92))
    for p,bottom in [(lo,True),(hi,False)]:
        u,y,z=p
        for dx in [-2.24,2.24]:
            block('folded ear',satin,(x+dx,y+3.17 if bottom else y,z if bottom else z+2.14),
                  (1.19,7.69 if bottom else 6.37,6.37 if bottom else 6.94),.55)
            pin('pivot cheek',satin,(x+dx-.59,y,z),(x+dx+.59,y,z),3.16,36)
        pin('rod eye',oxide,(x-1.74,y,z),(x+1.74,y,z),2.93,36)
        pin('clevis pin',steel,(x-3.21,y,z),(x+3.21,y,z),1.51,32)
        for sg in (-1,1):
            pin('retainer',bronze,(x+3.21*sg,y,z),(x+3.59*sg,y,z),1.39,32)
            pin('key',seal,(x+3.59*sg,y,z),(x+3.63*sg,y,z),.69,6)
    axis=(hi-lo).normalized()
    pin('brace',oxide,lo+axis*3,hi-axis*3,1.49,32)
    for p,v in [(lo,axis),(hi,-axis)]:
        pipe('swivel ferrule',satin,[p+v*t for t in (2.04,3.38,4,7,7.55,8)],[1.43,1.6,1.94,1.94,1.77,1.49],32)
for x in [209.4,246.6]:
    turn('elastomer foot',deck,x,158.1,[(1.7,3.12),(2,3.32),(2.9,3.32),(3.55,2.64),(4.7,2.54)],32)
    for z in [5,38]:
        turn('swage',satin,x,158.1,[(z,1.92),(z+.2,2.16),(z+2.3,2.16),(z+2.56,1.94)],32)
    pin('pivot shoulder',oxide,(x-3.4,158.1,42),(x+3.4,158.1,42),2.98,32)
    for sign in [-1,1]:
        pin('pivot retainer',satin,(x+sign*3.4,158.1,42),(x+sign*3.89,158.1,42),2.16,32)
        pin('pivot hex',seal,(x+sign*3.89,158.1,42),(x+sign*3.97,158.1,42),.92,6)
    block('fold hinge',oxide,(x,160.4,44.6),(4.92,10,2.86),.62)
    pin('locking link',steel,(x,158.1,26),(x,179,45),.83,18)
    pin('link transverse',satin,(x-2.6,158.1,26),(x+2.6,158.1,26),1.31,24)
pin('shoe rest',oxide,(210,158,14),(246,158,14),1.64,24)
pin('rubber sleeve',deck,(215,158,14),(241,158,14),1.87,32)
for x in [215,241]:
    pin('foot stop',satin,(x-.7,158,14),(x+.7,158,14),2.13,28)
rim('seat rim',oxide,228,173.65,45.21,52.6,41.36,6.22,2.37,1.04,True)
rim('upholstery welt',twill,228,173.65,46.25,52.4,41.16,6.21,.73,.67,True)
for x0,x1 in [(172,272),(284,384)]:
    panel('table apron',oxide,(x0+x1)/2,200,82.95,x1-x0,4.66,1.78,3)
    panel('hand hold',seal,(x0+x1)/2,199.68,82.56,x1-x0-11,1.42,.61,.32)
    for x in [x0+3,x1-3]:pin('through bolt',steel,(x,199.71,82.68),(x,200,82.68),.83,20)
rim('heating recess',oxide,333,241.2,88,103.82,66.94,5.6,1.14,.49,True)
rim('ceramic gasket',seal,333,241.2,88,101.36,64.46,2.46,.32,.33,True)
for x in [300,372]:
    for j in range(4):panel('hot plate vent',oxide,x+2*j,278,88,1,6,.47,.15,True)
for x in [221.6,254.4]:
    block('tablet heel',deck,(x,225.73,88.69),(5,1.41,1.38),.47)
    block('dock guide',satin,(x,225.34,89.5),(4,1.09,.67),.31)
    pin('stand hinge',oxide,(x-2,247.4,89.4),(x+2,247.4,89.4),1.4,32)
    pin('angle stay',satin,(x,247.4,89.4),(x,246.8,94.27),.71,20)
panel('mode membrane',oxide,238,226.19,88.57,7.17,1.04,.44,.27)
for x in [236,238,240]:pin('contact',bronze,(x,226.1,88.56),(x,226.19,88.56),.21,16)
# Built into the monitor's upper backpan with a single low fan strip.
panel('perforated chassis',oxide,242,288.24,154.28,67,9.77,2.01,13.8)
panel('chassis gasket',seal,242,287.86,154.28,62,7.4,1.51,.38)
for i in range(4):block('amplifier vent',metal,(242,287.59,151.9+1.61*i),(60,.65,.67),.28,.29)
for x in [210.65,273.35]:pin('spring retainer',satin,(x,287.87,154.28),(x,288.24,154.28),.71,20)
# H11. Two skins with rolled welt at the equator. Bias and creases taper at the seam.
zone='Sleep';support='mattress cover, curtain track and lower bunk'
def cloth(name,mat,point,n,m,r):
    bm=bmesh.new();rings=[];lookup={}
    for k in (-1,1):
        rows=[]
        for i in range(n+1):
            row=[]
            for j in range(m+1):
                u,v=-cs(pi*i/n),-cs(pi*j/m)
                p=bm.verts.new(point(u,v,k));row.append(p);lookup[p]=(u,v)
            rows.append(row)
        rings.append(rows)
        for i in range(n):
            for j in range(m):bm.faces.new((rows[i][j],rows[i+1][j],rows[i+1][j+1],rows[i][j+1]))
    loop=[(i,0) for i in range(n)]+[(n,j) for j in range(m)]+[(i,m) for i in range(n,0,-1)]+[(0,j) for j in range(m,0,-1)]
    def at(i,k):
        x,y=loop[i];return rings[k][x][y]
    path=[]
    for i in range(len(loop)):
        bm.faces.new((at(i-1,0),at(i,0),at(i,1),at(i-1,1)))
        path.append(tuple((at(i,0).co+at(i,1).co)*.5))
    bm.verts.index_update();tech={v.index:uv for v,uv in lookup.items()}
    emit(name,mat,bm,0,True)
    mesh=coll.objects[-1].data
    for l in mesh.loops:
        u,v=tech[l.vertex_index];mesh.uv_layers.active.data[l.index].uv=(u*r[0],v*r[1])
    # rounded fabric binding
    pipe('piped seam',mat,path,.208 if name=='duvet' else .157,10,True)
def duvet(u,v,k):
    e=math.exp
    x=247.45+80.91*u-2.46*u*abs(v)**16+1.14*sn(3*v+1)*abs(u)**5+.47*sn(8*v)*abs(u)**8
    y=-235.74+56.17*v-2.13*v*abs(u)**16+(.28*sn(u*6.1)+.15*cs(13*u)-1.69*math.exp(-((u-.32)/.39)**2)+.83*math.exp(-((u+.41)/.21)**2))*abs(v)**6
    # Cut on the bias. The last 15 cm roll over the mattress edge;
    # bending around the seam normal keeps the inner and outer skins apart.
    length=max(0,y+184.16+(9.2+2.4*sn(6*u)+2.95*cs(3.8*u+1.4))*max(v,0)**8)
    rad=3.33+.42*sn(6*u)
    angle=min(length/rad,pi/2)
    hang=max(0,length-rad*pi/2)
    if length>0:
        y=-184.16+rad*sn(angle)+(.18+.35*sn(u*9.2)+.55*sn(4*u))*min(1,hang/7)
    z=81.32-rad*(1-cs(angle))-hang
    loft=((1-u*u)*(1-v*v))**.36
    roll=3.72*e(-((u+.881+.036*sn(v*3))/.081)**2)
    wrinkles=0
    for a,b,c,h in [(-.66,.24,.041,1.27),(-.22,-.39,.054,1.1),(.25,.32,.064,1.45),(.65,-.39,.054,.92)]:
        q=(u-a+b*(1-v)+.028*sn(4*v+a*7))/c
        wrinkles+=h*(e(-q*q)-.51*e(-(q-1.6)**2))*e(-((v-.66)/.68)**2)
    face=4.63+.49*sn(6*u+3*v)+.67*cs(9*v-2*u)+roll+wrinkles+.31*sn(23*u+v*8)*cs(13*v)
    fabric=.32*k+(.5+.5*k)*loft*face*(1-.4*sn(angle))
    return x,y+fabric*sn(angle),z+fabric*cs(angle)
def pillow(u,v,k):
    e=math.exp
    x=134.1+25.12*u*(1-.106*v**8)+.92*sn(v*5)+1.38*v
    y=-240.37+40.57*v*(1-.045*u**8)-.71*u
    loft=((1-u*u)*(1-v*v))**.46
    tucks=sum(e(-((v-a+.18*(u-1)*sn(8*a))/.045)**2)*e(-((abs(u)-1)/.32)**2) for a in [-.71,-.55,-.13,.29,.59,.77])
    return x,y,82.57+.34*k+loft*((14.26-2.46*e(-5*(u*u+v*v))-2.55*tucks+.44*sn(10*v+u*4)) if k>0 else -1.68)
cloth('duvet',linen,duvet,128,80,(1.96,1.36))
cloth('pillow',twill,pillow,58,74,(1,1.6))
def drape(u,v,k):
    t=math.exp(-((v+.075)/.398)**2)
    w=22.6-14.42*t
    a=4.56*pi*u+.39*sn(v*6+u)+.29*sn(8*u+v*4)*(1-t)
    return (318.43+w*u+.9*sn(4*v),-174.64+(3.38-1.2*t)*sn(a)+.57*sn(a*2+.4)+k*.146,
            162.15+v*72.27+(.44*cs(u*14)+.56*sn(4*u))*v**8)
cloth('gather',twill,drape,110,48,(.88,2.93))
for x in [298,308,318,328,338]:
    block('track shoe',oxide,(x,-174.95,235.13),(3.86,4.33,3.81),.83)
    pin('snap strap',satin,(x,-179,233.36),(x,-170.61,233.36),.58,20)
panel('waist tab',oxide,318.46,-171.1,156.75,20.34,7.9,1.78,1.35)
for x in (309.06,327.88):block('tab return',oxide,(x,-175.08,156.75),(1.55,10.4,7.9),.68)
block('belt back',oxide,(318.46,-180.26,156.75),(20.32,1.1,7.9),.5)
rim('sliding buckle',satin,320,-169.75,156.75,7,6.35,1.4,.84,.61)
pin('toggle',bronze,(320,-169.14,154.17),(320,-169.14,159.33),.49,16)
for x,w,h,m in [(334.7,7.4,24,oxide),(325.15,6.59,22.84,linen),(315.19,7,23.13,blue),(306.4,7.69,23.6,bronze)]:
    box('paper block',ivory,x-w/2+.31,x+w/2-.31,-292.69,-281.3,105.5,105+h,.25)
    for s in [-1,1]:block('binding board',m,(x+s*(w/2-.14),-286.54,105.25+h/2),(.28,12.05,h),.105)
    panel('rounded spine',m,x,-280.55,105.25+h/2,w,h,.73,.93)
    for zz in [108,109,100+h]:panel('foil line',satin,x,-279.62,zz,w-.83,.32,.15,.065)
for z in (11.62,54.22):
    panel('drawer track',oxide,219.66,-182.2,z,224,3.1,1.4,.96)
    panel('running lip',steel,219.66,-181.24,z+.68,223,.83,.41,.3)

# H12. Porthole surrounds belong to their own leaf, never to the fixed mesh.
zone='Airlock';support='leaf faces at 327, 3.8 cm to inner jamb'
for s in [-1,1]:
    start=len(parts);x=s*45
    rim('stamped web',satin,x+s*5,326.27,139.55,65,201,6,1.42,.73)
    rim('secondary step',oxide,x+s*5,326.64,139.55,59.74,194.87,4.1,.48,.36)
    for j in range(2):
        path=[(x+(14.4+j*1.3)*cs(t),326.41,160+(14.4+j*1.3)*sn(t)) for t in np.arange(96)*math.tau/96]
        pipe('compression ring',satin if j==0 else oxide,path,.57,14,True)
    for j in range(8):
        u=x+17.3*cs(j*pi/4);v=160+17.3*sn(j*pi/4)
        pin('flange bolt',satin,(u,326.52,v),(u,327,v),.68,16)
    for zz in [53,60,67]:
        panel('pressed flute',oxide,x,326.52,zz,48,1.54,.74,.48)
    for r in parts[start:]:r['movesWith']='n01115' if s<0 else 'n01127'
zone='Emergency';support='aft bulkhead boss and steel bottle cradle'
frame=(-190.8,1)
panel('mounting plate',oxide,132,0,87,19.8,53.3,3,.92)
for x in (124.3,139.7):
    for z in (64.1,110):fast(x,.92,z)
for z in (71.5,94.3):
    block('bracket',steel,(132,1.77,z),(13,1.73,4.1),.48)
turn('pressure shell',blue,132,8.67,[(63,4.63),(63.5,5.69),(64.2,6.14),(65.5,6.26),(98,6.26),(99.2,6.11),(100.6,5.57),(101.8,4.33),(102.6,2.11),(103.3,1.97)])
for z in (71.5,94.3):
    sleeve('quick band',amber,132,8.67,z-.91,1.82,6.62,6.26,48)
    panel('clasp',satin,132,15.26,z,4,2.83,.56,.83)
turn('cap',satin,132,8.67,[(103.3,2.3),(104.3,2.3),(104.7,1.64),(107.7,1.64),(108,1.36)])
pin('valve',bronze,(129.1,8.67,106),(135.2,8.67,106),1.22,24)
for i in (0,1):
    pipe('squeeze grip',oxide if i else amber,curve((132,8.67,107.4),(133,8.67,108+i*2),(139,8.67,107+i*3),(141,8.67,106+i*4)),.73,16)
pipe('hose',deck,curve((129.1,8.67,106),(120.1,8.67,108),(123.35,8.67,96),(123.35,8.67,84)),.78,16)
turn('hose nozzle',oxide,123.35,8.67,[(75.5,1.41),(76,1.57),(82.6,1.13),(83.1,1.15),(84,.91)],28)
panel('stow bay',ivory,-192,0,150,49.7,79,4,1.6)
rim('retaining rail',steel,-192,1.6,150,46.41,75.61,3,.87,.74)
for z in (119,152.5):
    panel('rear grip liner',oxide,-192,1.6,z+12,41,26.11,2,.69)
    block('shelf',oxide,(-192,8.5,z),(41.6,13.8,1.3),.41)
    for x in (-211.9,-172.1):
        block('shelf cheek',satin,(x,8.5,z+6.66),(1.51,13.8,12.13),.53)
    if z==119:
        # Two rigid latching cases occupy the lower shelf; soft rescue pouches above.
        for x,w,h in [(-199.6,21.16,18.36),(-181.06,14.31,22.52)]:
            m=oxide if w>20 else ivory
            block('rescue case',m,(x,8.49,z+.65+h/2),(w,11.89,h),1.26)
            rim('closure gasket',seal,x,14.43,z+.65+h/2,w-1.82,h-1.82,1.57,.34,.24)
            panel('satin face',m,x,14.43,z+.65+h/2,w-2.68,h-2.68,1.06,.45)
            for a in [-1,1]:
                u=x+a*(w*.5-3.46)
                panel('clamp',satin,u,14.88,z+h-1.61,2.36,4.16,.64,.56)
                panel('release',amber,u,15.44,z+h-2.2,1.61,1.56,.37,.16)
            for i in range(3):
                panel('case bead',steel,x,14.88,z+4.61+i*2.28,w-6.77,.47,.22,.25)
            pipe('bail',deck,curve((x-4.1,8,z+h+.57),(x-4,8,z+h+5.43),(x+4,8,z+h+5.43),(x+4.1,8,z+h+.57)),.73,18)
    for i in (range(3) if z>120 else ()):
        x=-203.5+11.5*i;h=19+2*((i+int(z))%3)
        block('utility pouch',twill if i!=1 else oxide,(x,8.48,z+.65+h/2),(10.78,11.81,h),1.83)
        panel('fold over flap',oxide,x,14.38,z+h-4.2,10.37,7.68,1.7,.85)
        rim('bound flap',satin,x,15.23,z+h-4.2,9.79,7.3,1.46,.32,.21)
        panel('webbing tongue',deck,x,15.23,z+h-6.8,3.22,7.82,.85,.36)
        fast(x,15.59,z+h-7.4,.68)
        for s in [-1,1]:
            panel('gusset',oxide,x+s*4.47,14.33,z+6,1.04,10.4,.48,.31)
        pipe('tab loop',deck,curve((x-2,7,z+h+.44),(x-2,7,z+h+3.55),(x+2,7,z+h+3.55),(x+2,7,z+h+.44)),.45,14)
    for x in (-211.9,-172.1):pin('guard foot',steel,(x,15,z+6.4),(x,16.92,z+6.4),.93,18)
    pin('shelf guard',steel,(-211.9,16.92,z+6.4),(-172.1,16.92,z+6.4),.87,20)
frame=None
exec(base7[base7.index("for row in parts[:kept]:\n    bpy.data.objects"):].replace("print('H07'","print('Hab14'"))
