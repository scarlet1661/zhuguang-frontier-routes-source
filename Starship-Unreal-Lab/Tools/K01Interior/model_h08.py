"""H08 / Red Kestrel. Measured ship coordinates. Moving groups stay in the closed pose."""
from pathlib import Path
base7=(Path(__file__).resolve().parent/'model_h07.py').read_text(encoding='utf8')
exec(base7[:base7.index("retire=old")].replace('K01-HAB-H06R3','K01-HAB-H07R2').replace('H07 | ','H08 | '))
for name in ['cookmap','cookmap2']:
    for it in json.loads((root/(name+'-M02R2-H07R2-C02/geometry.json')).read_bytes())['items']:
        if it.get('visible') and it.get('lod0Indices'):
            refs[it['queryId']]=(transforms(it),np.array(it['lod0Indices']).reshape(-1,3))
retire=old['retire']+['part_%05d'%k for k in (162,168,170,172,173,175,178,202,203,1334,1336,1337,1338,1339,1340,1341,*range(1385,1401),*range(1418,1422))]
assert all(k in refs for k in retire),set(retire)-set(refs)
old['retire']=retire
def measured():return {k:v for k,v in refs.items() if k not in retire}
for r in parts[:]:
    if r['object'].startswith('H06 | Scullery | return skin part_'):
        bpy.data.objects.remove(bpy.data.objects[r['object']],do_unlink=True)
        parts.remove(r)
kept=len(parts)
assert kept==old['parts']-3
exec(base7[base7.index("satin='Satin1033'"):base7.index('# Short swing mixer')])
shell='Enamel1032'
brush=emit
def emit(label,mat,bm,bevel=0,smooth=False):
    brush(label,mat,bm,bevel,smooth)
    if mat==shell:
        m=coll.objects[-1].data
        uv=m.uv_layers.new(name='Powder')
        for f in m.polygons:
            for i in f.loop_indices:
                x,y,z=m.vertices[m.loops[i].vertex_index].co
                uv.data[i].uv=((x if abs(f.normal.x)<.73 else y)/32,(z if abs(f.normal.z)<.73 else y)/32)
def box(n,m,x0,x1,y0,y1,z0,z1,b=.12):
    assert min(x1-x0,y1-y0,z1-z0)>0,n
    block(n,m,((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),b)
def form(n,m,x,y,z,w,h,r,path,flat=False,solid=False):
    # Returns through the folds of one sheet. Straight runs and tangent corner radii.
    bm=bmesh.new();rings=[]
    for d,l in path:
        a=w/2-d;b=h/2-d;t=max(.045,r-d)
        pts=[]
        for k,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for j in range(9):
                ang=(k+j/8)*pi/2
                U=u*(a-t)+t*cs(ang);V=v*(b-t)+t*sn(ang)
                pts.append(bm.verts.new((x+U,y+V,z+l) if flat else (x+U,y+l,z+V)))
        rings.append(pts)
    if solid:
        bm.faces.new(rings[0]);bm.faces.new(rings[-1])
    for a,b in zip(rings,rings[1:] if solid else rings[1:]+rings[:1]):
        for j in range(len(a)):bm.faces.new([a[j-1],a[j],b[j],b[j-1]])
    emit(n,m,bm,0,True)
def rim(n,m,x,y,z,w,h,r,t,depth,flat=False):
    q=min(t*.26,depth*.26)
    form(n,m,x,y,z,w,h,r,[(q,0),(0,q),(0,depth-q),(q,depth),(t-q,depth),(t,depth-q),(t,q),(t-q,0)],flat)
def panel(n,m,x,y,z,w,h,r,d,flat=False):
    t=min(r*.3,d*.28,.22)
    form(n,m,x,y,z,w,h,r,[(t,0),(0,t),(0,d-t),(t,d)],flat,True)
def face(n,m,x,y,z,r,l,N=40):
    pin(n,m,(x,y,z),(x,y+l,z),r,N)
def ring(n,m,x,y,z,r,t,arc=2*pi,start=0,N=56):
    sweep(n,m,[(x+r*sn(start+arc*j/N),y,z+r*cs(start+arc*j/N)) for j in range(N+1)],t,10)
def screw(x,y,z):
    face('captive head',satin,x,y,z,.39,.13,20)
    face('hex socket',ink,x,y+.13,z,.19,.025,6)
zone='Kitchen frame';support='sole at 4.5 / worktop underside at 100 / rail ends at 17.5'
for a,b in [(-147.5,-136.5),(8.6,17.5)]:
    box('radiused cheek',shell,a,b,-307.3,-198.1,4.5,100,1.08)
box('kick return',blue,-136.5,8.6,-307,-205,4.5,10,.6)
box('bottom sill',shell,-136.5,8.6,-307,-200.42,10,19.82,.57)
box('folded worktop spar',shell,-136.5,8.6,-215.8,-198.3,89.12,100,.65)
box('backbone',steel,-136.5,8.6,-307,-304,19.82,100,.4)
box('separator',steel,-70.25,-64.75,-304,-200.52,19.82,89.12,.36)
box('oven cradle',metal,-136.5,-70.25,-304,-242.6,19.82,99.9,.4)
box('lower threshold',ink,-136.5,-70.25,-242.6,-200.54,19.82,25.45,.32)
box('control tunnel',blue,-136.5,-70.25,-242.6,-200.5,68.52,89.12,.3)
# Recess, enamel returns, high temperature gasket, vented fan cover and reflector.
zone='Oven liner';support='left cabinet bay / welded return and twin rails'
x=-101.7
box('fan plenum',ink,-136.5,-70.25,-242.6,-239.7,25.45,68.52,.3)
box('hot hearth',blue,-133.1,-70.3,-239.7,-200.52,25.45,26.22,.28)
box('vault',blue,-133.1,-70.3,-239.7,-200.52,67.66,68.52,.28)
for a,b in [(-136.5,-131.78),(-71.62,-70.25)]:
    box('enamel return',blue,a,b,-239.7,-200.52,26.22,67.66,.25)
rim('folded reveal',satin,x,-200.52,46.9,67.96,50.9,4.4,4.1,.42)
rim('bulb seal',seal,x,-200.1,46.9,63.2,45.4,3.5,.99,.6)
face('inlet well',seal,x,-239.7,47.8,14.7,.65,72)
for j in range(10):
    a=2*pi*j/10
    sweep('swept impeller',steel,[(x+(3.2+9*u)*sn(a+.42*u),-238.4,47.8+(3.2+9*u)*cs(a+.42*u)) for u in np.linspace(0,1,12)],.6,12)
face('impeller hub',satin,x,-239.05,47.8,3.65,1.83)
for a in np.arange(4)*pi/2+.78:
    pin('guard bracket',metal,(x+3.55*sn(a),-237.45,47.8+3.55*cs(a)),(x+14.2*sn(a),-237.45,47.8+14.2*cs(a)),.23)
    face('standoff',metal,x+14.2*sn(a),-239.7,47.8+14.2*cs(a),.69,2.55)
    screw(x+14.2*sn(a),-237.15,47.8+14.2*cs(a))
for r in [4.7,6.4,8.1,9.8,11.5,13.2,14.6]:
    ring('concentric fan guard',satin,x,-237.08,47.8,r,.155,2*pi-.02)
screw(x,-237.22,47.8)
for side in [-1,1]:
    u=x+side*28.62
    for v in [-230,-207]:
        pin('rail stay',satin,(u,v,31.7),(u,v,59.28),.28)
        for z in (32.15,58.9):px('rack mounting spigot',metal,min(u,x+side*30.08),v,z,1.47,.43)
    for z in (34,43.7,53.4):
        sweep('runners',satin,[(u,-233,z),(u-side*.74,-233,z),(u-side*1.18,-232,z),(u-side*1.18,-205,z),(u-side*.74,-204,z),(u,-204,z),(u,-207,z)],.314,16)
for v in [-233.5,-219,-203.75]:px('rack bridge',satin,-130.05,v,54.05,56.7,.336)
for u in np.linspace(-129.24,-74.16,21):
    pin('shelf wire',satin,(u,-233.82,54.59),(u,-203.45,54.59),.206,12)
for u in [-130,-73.4]:pin('selvedge',satin,(u,-233.75,54.7),(u,-203.5,54.7),.32)
form('deep drawn drip pan',metal,x,-218.5,34.32,56.8,31.6,3,[(2.1,0),(1.46,.27),(.69,2.64),(.15,2.79),(0,2.96),(.22,3.15),(.92,3.03),(1.73,.62),(2.26,.28)],True,True)
for u in [-129.14,-74.26]:
    box('slide flange',satin,u-.57,u+.57,-231.44,-205.56,34.314,36.59,.18)
for i in range(6):
    u=-121.7+i*8
    pin('radiant tube',bronze,(u,-239.7,65.28),(u,-208,65.28),.4)
    if not i%2:sweep('U bend',bronze,[(u+4-4*cs(a),-208+4*sn(a),65.28) for a in np.linspace(0,pi,21)],.4,16)
    face('ceramic feed',cream,u,-239.7,65.28,.91,1.6)
for u in [-113.7,-89.7]:pin('element saddle',steel,(u,-212,65.62),(u,-212,67.66),.3)
# original glass door stays driven by the ship hinge
zone='Oven leaf';support='part_00171 / moving inner lip'
rim('inner glass keeper',satin,x,-199.41,46.69,58.9,39.6,2.2,1.01,.34)
rim('inner glass seal',ink,x,-199.44,46.69,56.88,37.58,1.19,.48,.36)
for u in [-132.6,-70.8]:
    for z in [25.8,67.7]:
        face('inner bolt',steel,u,-199.39,z,.53,.38,20)
    panel('hinge escutcheon',steel,u,-199.35,23.6,3.14,3.5,.6,.5)
for u in [-127.6,-76.6]:
    px('grip ferrule',satin,u-.54,-192.64,70,1.08,1.25)

zone='Appliance controls';support='control tunnel 72.9..88.4'
panel('return cassette',metal,x,-200.5,80.31,68,15.1,1.35,2.51)
panel('brushed fascia',satin,x,-197.99,80.31,67.74,14.74,1.15,.49)
panel('dark lens',seal,x,-197.5,80.3,12,5.08,1.06,.22)

for x,steps,inc in [(-119,5,48),(-84.4,8,30)]:
    zone='Appliance controls'
    face('mount',seal,x,-197.5,80.3,4.14,.36,64)
    face('lock ring',satin,x,-197.14,80.3,3.85,.31,64)
    face('bearing',ink,x,-196.83,80.3,2.7,.34,48)
    for ii in range(2*steps+1):
        a=math.radians(-120+inc*ii/2)
        def pt(rad):return (x+sn(a)*rad,-197.466,80.3+rad*cs(a))
        pin('scale',ink,pt(4.54),pt(5.04 if ii%2 else 5.48),.088 if ii%2 else .126,10)
        if not ii:face('stop',amber,x+sn(a)*6,-197.5,80.3+6*cs(a),.25,.101,16)
    zone='Mode dial' if x==-119 else 'Heat dial'
    pipe('turned barrel',ink,[(x,y,80.3) for y in [-196.49,-196.34,-196.18,-193.24,-192.99]],[3.19,3.43,3.49,3.46,3.23],72)
    for i in range(32):
        a=pi*i/16;face('finger flute',metal,x+3.449*sn(a),-196.04,80.3+3.449*cs(a),.125,2.63,10)
    face('rolled bezel',satin,x,-192.99,80.3,3.26,.29,72)
    face('spun face',steel,x,-192.7,80.3,2.97,.12,72)
    a=math.radians(-120)
    pin('pointer',amber,(x+1.12*sn(a),-192.535,80.3+1.12*cs(a)),(x+2.86*sn(a),-192.535,80.3+2.86*cs(a)),.169,14)
# Vitroceramic top. Keep the pot on its measured plane. Printing remains outside the skid.
zone='Induction';support='drainboard part_00167 replacement / impact base Z109.013'
panel('threshold',seal,-117.275,-221.875,108.16,61.25,57.35,2.38,.59,True)
rim('bright cut edge',satin,-117.275,-221.875,108.73,61.19,57.29,2.38,.49,.247,True)
panel('vitroceramic',ink,-117.275,-221.875,108.75,60.19,56.29,1.89,.26,True)
for u,r in [(-131.5,12.43),(-103.1,11.38)]:
    for j in range(4):
        sweep('burner quarter line',steel,[(u+r*cs(a),-226+r*sn(a),109.035) for a in np.linspace(j*pi/2+.084,(j+1)*pi/2-.084,33)],.069,8)
    for j in range(4):
        a=pi*j/2
        pin('centering',bright,(u+(r-.96)*cs(a),-226+(r-.96)*sn(a),109.039),(u+(r+.87)*cs(a),-226+(r+.87)*sn(a),109.039),.082,8)
bead('inner dual zone',steel,-103.1,-226,109.026,7.78,.052,80)
for u in [-131.5,-103.1]:
    for j in range(9):
        block('touch strip',steel,(u-4.8+1.2*j,-200.7,109.041),(.78,.25+.087*j,.08),.03)
    for i in [-1,1]:block('step',bright,(u+7.6*i,-200.7,109.04),(1.64,.18,.08),.031)
    block('step up',bright,(u+7.6,-200.7,109.04),(.18,1.64,.08),.03)
    bead('touch target',steel,u,-205.62,109.024,1.32,.081,44)
# Instrument-height inset grips, seam folded on the long edge and a captive hinge tongue.
def leaf(group,x,y,z,w,h,hand,hz,span,pivot):
    global zone,support
    zone=group; support=group+' / full stroke hinge'
    panel('sandwich',shell,x,y,z,w,h,1.38,2.14)
    rim('edge roll',satin,x,y+2.14,z,w-.14,h-.14,1.32,.38,.29)
    panel('inset return',shell,x,y+2.14,z,w-1.18,h-1.18,.91,.23)
    rim('inside stiffening press',metal,x,y-.29,z,w-4,h-4,3.9,.67,.29)
    panel('washable lining',shell,x,y-.13,z,w-6,h-6,2.74,.13)
    for a in [-1,1]:
        v=hz+a*span
        panel('foot seal',seal,hand,y+2.37,v,3.59,3.8,1.19,.27)
        panel('anchor shoe',satin,hand,y+2.64,v,3.29,3.51,1.03,.57)
        face('grip foot',metal,hand,y+3.21,v,1.11,1.28)
        screw(hand,y+3.21,v+a*1.28)
        face('captive socket',satin,hand,y-.37,v,.49,.27,16)
        t=z+a*(h*.5-6.6)
        u=pivot+(3.63 if pivot<x else -3.63)
        panel('concealed hinge plate',satin,u,y-.41,t,4.99,4.49,.65,.41)
        for s in (-1,1):face('barrel screw',metal,u,y-.58,t+s*1.39,.405,.17,20)
    loft('insulated grab',ink,[(hand,y+4.59,hz+v,r,r*.81) for v,r in [(-span-1,.54),(-span-.64,.95),(-span,1.09),(-span+1.46,.91),(0,.837),(span-1.46,.91),(span,1.09),(span+.64,.95),(span+1,.54)]],32,2)
    for a in [-1,1]:
        turn('end ferrule',satin,hand,y+4.59,[(hz+a*span-.25,1.12),(hz+a*span+.25,1.12)],32)
    zone='Cupboard carriage';support='frame end and hinge axis'
    for s in [-1,1]:
        v=z+s*(h*.5-6.6)
        # Pintle inside the gap, with folded return into side wall.
        u=pivot+(-.62 if group=='Locker leaf' else -1.19 if pivot<x else 1.19)
        box('jamb',steel,u-.38,u+.38,y-3.2,y+1.6,v-2.69,v+2.69,.22)
        pin('hinge boss',satin,(u,y+1.21,v-2.3),(u,y+1.21,v+2.3),.47)
        for a in [-1,1]:turn('end knuckle',metal,u,y+1.21,[(v+a*1.94-.35,.53),(v+a*1.94+.35,.53)],24)
leaf('Locker leaf',-29.30,-199.72,54.5,73.9,66.98,3.30,63,8.81,-66.3)
leaf('High left',-102.65,-214.52,186.55,73.94,43.1,-72.5,183,6.4,-139.65)
leaf('High right',-27.35,-214.52,186.55,73.94,43.1,-57.5,183,6.4,9.65)
zone='Locker pipework';support='drain part_01331 / bulkhead at -304'
box('washdown pan',steel,-64.75,8.6,-304,-200.62,19.82,21.41,.34)
rim('sill',seal,-28.09,-201.03,54.39,74.2,68.22,2.58,1.17,.67)
box('service panel',blue,-64.75,8.6,-304,-299,21.41,88.8,.39)
turn('tail piece',satin,-30,-250,[(65,2.1),(81.6,2.1),(82.57,3.13),(85.8,3.13)])
for z in [66.2,81.4]:
    turn('union ring',seal,-30,-250,[(z-1,2.22),(z-.6,2.79),(z+.6,2.79),(z+1,2.22)],24)
sweep('P trap',steel,[(-30,-250,65)]+[(-30,-258+8*cs(t),59-8*sn(t)) for t in np.linspace(0,pi,29)]+[(-30,-266,65)]+[(-30,-271+5*cs(t),65+5*sn(t)) for t in np.linspace(.08,pi/2,13)]+[(-30,-299,70)],2.1,36)
for v in [-279,-296]:face('drain gland',satin,-30,v-3,70,3,3.8)
for i,u in enumerate([-54,-44]):
    face('isolation flange',metal,u,-299,58,3.28,2.2)
    face('isolation body',satin,u,-296.8,58,1.77,6.7)
    face('valve wheel',blue if i else amber,u,-290.1,58,2.46,1.28,12)
    screw(u,-288.82,58)
    sweep('supply line',satin,curve((u,-294,59.46),(u,-293,88),(u+5,-291,80),(-27+i*5,-291,99.99),24),.81,16)
    turn('supply nut',metal,u,-294,[(60,1.58),(62.2,1.58)],6)
for u in [-54,-8]:
    for z in [31,79]:
        face('panel screw',bright,u,-299,z,.52,.19,16)
rim('removable basket',satin,-27,-231,21.41,57,34,4,.65,5,True)
panel('basket base',steel,-27,-231,21.41,55.6,32.6,3.3,.55,True)
for u,m,height in [(-46,blue,22),(-34,cream,19),(-11,metal,24)]:
    turn('service bottle',m,u,-232,[(21.96,4),(22.36,4.56),(24,4.67),(height+15,4.67),(height+17,4.43),(height+19.1,2.32),(height+20,2.14)])
    turn('childproof cap',seal,u,-232,[(height+20,2.4),(height+22.8,2.4),(height+23,2.14)],32)
    bead('tamper seal',amber,u,-232,height+20.27,2.39,.134)
    sleeve('label band',steel,u,-232,27,5.1,4.69,4.65)
for u in [-54.7,.7]:pin('basket brace',metal,(u,-215,26.3),(u,-215,34.1),.42)
px('basket retainer',satin,-54.7,-215,34.1,55.4,.42)

zone='Upper liner';support='upper coaming Z218.95 / extraction undertray at 155.1'
for a,b in [(-142.46,-139.84),(9.84,12.46)]:
    box('outer rim',shell,a,b,-304.5,-212.26,155.10,218.95,.7)
box('top flange',shell,-139.84,9.84,-304.5,-212.26,208.86,218.95,.63)
box('light pelmet',shell,-139.84,9.84,-304.5,-212.26,155.10,164.33,.64)
box('inner back',metal,-139.84,9.84,-304.5,-271,164.33,208.86,.5)
box('centre post',blue,-66.34,-63.66,-271,-215.56,164.33,208.86,.3)
for u in [-102.65,-27.35]:
    box('rack',steel,u-36.87,u+36.87,-271,-218.61,185.9,187.16,.37)
    for zz in [164.33,187.16]:
        for s in [-1,1]:
            pin('retaining post',metal,(u+s*35.25,-220,zz),(u+s*35.25,-220,zz+4.81),.59,20)
            turn('socket',satin,u+s*35.25,-220,[(zz,1.24),(zz+.42,1.24),(zz+.87,.68)])
        px('anti spill bar',satin,u-35.25,-220,zz+4.81,70.5,.53)
        for j in range(3 if zz<180 else 2):
            xx=u+((j-1)*21.57 if zz<180 else (j-.5)*30.3)
            if u< -70:
                for b in range((4,3,2)[j] if zz<180 else (2,5)[j]):
                    z=zz+b*2.22
                    turn('nesting dish',cream if j<2 else blue,xx,-235.5,[(z,5.2),(z+.39,5.3),(z+.86,6.11),(z+4.6,9.3),(z+4.83,9.3),(z+4.91,9.12),(z+4.64,8.79),(z+1.59,5.86),(z+.96,4.8)],48)
                    bead('glazed lip',steel,xx,-235.5,z+4.76,9.19,.161)
            else:
                ht=(12.3,16.7,14.2)[j] if zz<180 else (15.7,10.8)[j]
                turn('dry canister',cream if (j!=1 or zz>180) else blue,xx,-235.5,[(zz,6.31),(zz+.49,6.89),(zz+ht-1.15,6.89),(zz+ht-.51,6.54),(zz+ht,6.54)],48)
                bead('seal',seal,xx,-235.5,zz+ht-.35,6.58,.19)
                turn('stack lid',satin,xx,-235.5,[(zz+ht,6.78),(zz+ht+.94,6.78),(zz+ht+1.18,6.58),(zz+ht+1.18,6.44),(zz+ht+.77,6.18)],48)
                panel('index tab',amber if j==1 and zz<180 else metal,xx,-228.68,zz+ht-2.96,2.7,1.01,.35,.22)
# Removable service lamps with a folded bezel and recessed diffuser.
zone='Oven liner';support='inboard liner and overhead spar'
box('lamp flange',steel,-131.78,-130.68,-227,-218,60,64.9,.31)
box('frosted lamp',cream,-130.68,-130.19,-226.38,-218.62,60.46,64.44,.21)
zone='Locker pipework';support='underside of spar / light faces aft'
box('inspection lamp',satin,-42.7,-13.7,-215.6,-205.3,87.34,89.12,.46)
box('diffuser',cream,-41.8,-14.6,-214.7,-206.2,86.93,87.34,.19)
# brackets for the shelves. Retaining stop rings interlock with the bases of each stack.
zone='Upper liner';support='ends of shelves to cabinet webs'
for u in [-102.65,-27.35]:
    for side in [-1,1]:
        a=u+side*36.26
        for y in [-263,-224.15]:
            block('shelf clip',satin,(a,y,184.83),(2.7,5.55,2.14),.39)
            face('fixing',metal,a,y+2.775,184.8,.48,.14,16)
    for h0 in [164.33,187.16]:
        for j in range(3 if h0<180 else 2):
            v=u+((j-1)*21.57 if h0<180 else (j-.5)*30.3)
            bead('non slip locator',seal,v,-235.5,h0+.22,5.72 if u<-70 else 7.14,.22)
    for s in [-1,1]:
        for z0 in [167.53,205.6]:
            face('shelf socket',metal,u+33*s,-271,z0,.58,.41)
# Edge-folded inner hinge straps terminating on the pivot. Knuckle split between fixed and moving leaves.
for zone,xp,yp,zp,height,sign,y in [('Locker leaf',-66.3,-196.95,54.5,66.98,1,-199.72),('High left',-139.65,-211.65,186.55,43.1,1,-214.52),('High right',9.65,-211.65,186.55,43.1,-1,-214.52)]:
    support='hinge to interior fixing plate'
    for a in [-1,1]:
        z=zp+a*(height/2-6.6)
        pin('floating hinge pintle',satin,(xp,yp,z-1.93),(xp,yp,z+1.93),.28,24)
        box('inboard strap',metal,min(xp,xp+sign*3.66),max(xp,xp+sign*3.66),y-.47,y-.18,z-.78,z+.78,.11)
        box('rolled strap',steel,xp-.12,xp+.12,y-.23,yp,z-.78,z+.78,.09)
# Roasting modes and heat scale are physical inlays, legible unpowered.
zone='Appliance controls';support='etched on brushed face'
def line2(u,z0,X,Z,t=.075,mat=cream):
    pin('inlay',mat,(u,-197.455,z0),(X,-197.455,Z),t,10)
for n in range(1,6):
    a=math.radians(n*48-120)
    u=-119+6.38*sn(a);z=80.3+6.38*cs(a)
    if n in [1,3,5]:line2(u-.53,z+.39,u+.53,z+.39)
    if n in [2,3]:line2(u-.53,z-.39,u+.53,z-.39)
    if n in [4,5]:
        for k in range(3):
            f=k*2*pi/3;line2(u,z-.12,u+.48*sn(f),z-.12+.48*cs(f),.109)
for j in []:
    a=math.radians(j*30-120)
    u=-84.4+6.28*sn(a);v=80.3+6.28*cs(a)
    line2(u-.14*cs(a),v+.14*sn(a),u+.14*cs(a),v-.14*sn(a),.067+.015*j)
for u in [-134,-69.4]:
    for z in [74.84,85.76]:screw(u,-197.5,z)

def digit(u,v,k):
    endpoints=[(-.31,.54),(.31,.54),(.31,0),(.31,-.54),(-.31,-.54),(-.31,0)]
    for idx in ['012345','12','01643','01623','5612','05623','056234','012','0123456','012356'][k]:
        i=int(idx)
        (x,z),(a,b)=(endpoints[i],endpoints[(i+1)%6]) if i<6 else (endpoints[5],endpoints[2])
        line2(u+x,v+z,u+a,v+b,.079)
for j in range(1,9):
    a=math.radians(j*30-120)
    digit(-84.4+6.44*sn(a),80.3+6.44*cs(a),j)
# Marks are etched legends, not a simulated active heater.
for a in np.arange(3)*pi*2/3:
    pin('fan icon',satin,(-104.55,-197.19,80.3),(-104.55+1.12*sn(a),-197.19,80.3+1.12*cs(a)),.217)
ring('fan circle',satin,-104.55,-197.19,80.3,1.64,.109,2*pi-.058)
for j in range(3):
    sweep('heat legend',satin,[(-99.98+j*1.05+.24*sn(a),-197.191,78.97+2.63*a/(2*pi)) for a in np.linspace(0,2*pi,16)],.117,12)
# Side cheek extension from hinge boss onto fixed frame. Leaf pivots about the original leading edge.
zone='Oven leaf';support='hinge pivots at z21'
for u in [-132.6,-70.8]:
    panel('hinge web',metal,u,-199.34,22.52,2.47,3.45,.45,.39)
    px('pivot sleeve',satin,u-1.1,-195.7,21.02,2.2,.86)
exec(base7[base7.index("for row in parts[:kept]:\n    bpy.data.objects"):].replace("print('H07'","print('H08'"))
