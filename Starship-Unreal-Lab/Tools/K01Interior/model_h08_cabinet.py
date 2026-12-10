"""H08 R3. Edit the R2 assembly directly, retaining visible moving groups and the existing axes."""
from pathlib import Path
r2=(Path(__file__).resolve().parent/'model_h08.py').read_text(encoding='utf8')
exec(r2[:r2.index("\nretire=old")].replace("K01-HAB-H07R2","K01-HAB-H08R2").replace("'H08 | '","'H08C | '"))
retire=old['retire']
def measured():return {k:v for k,v in refs.items() if k not in retire}
exec(r2[r2.index('exec(base7[base7.index("satin='):r2.index("zone='Kitchen frame'")])
doors=['High left','High right','Locker leaf']
coat='Coat1035';glaze='Glaze1035';tin='Tin1035'
lenses=('OpalPort1035','OpalStar1035')
for key in (coat,glaze,tin,*lenses):
    if not bpy.data.materials.get(key):bpy.data.materials.new(key)
def planar(q,mat):
    ob=bpy.data.objects[q['object']]
    me=ob.data
    q['finish']=mat
    me.materials[0]=bpy.data.materials[mat]
    layer=me.uv_layers.active or me.uv_layers.new(name='Developed')
    for f in me.polygons:
        for i in f.loop_indices:
            x,y,z=me.vertices[me.loops[i].vertex_index].co
            layer.data[i].uv=((x+150)/170,(z-14)/202)
        if abs(f.normal.y)>.99999:f.use_smooth=False
def unwrapRound(mat,x,y,z,band):
    me=coll.objects[-1].data
    layer=me.uv_layers.new(name='Throw lines')
    for f in me.polygons:
        for i in f.loop_indices:
            a,b,c=me.vertices[me.loops[i].vertex_index].co
            u=.5+((a-x)*.76-(b+y)*.55)/23
            v=(c-z)/22+.03
            layer.data[i].uv=((band+u)/4,v)
def remove(q):
    g=q['zone'];n=q['object'].split(' | ')[-1].split('.')[0]
    if g in ['Upper liner','Kitchen frame'] and q['finish']=='Enamel1032':planar(q,coat)
    if g in doors:
        if n in ['sandwich','washable lining']:planar(q,coat)
        return n in ['inset return','concealed hinge plate','barrel screw','floating hinge pintle','inboard strap','rolled strap']
    if g=='Cupboard carriage':return True
    if g=='Upper liner':return n in ['nesting dish','glazed lip','dry canister','seal','stack lid','index tab','non slip locator']
    return False
old['superseded']=[q['object'] for q in parts if remove(q)]
for n in old['superseded']:bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
parts[:]=[q for q in parts if q['object'] not in old['superseded']]
kept=len(parts)
for group,x,y,z,w,h,xp,yp,sign,grab,hz in [
    ('High left',-102.65,-214.52,186.55,73.94,43.1,-139.65,-211.65,1,-72.5,183),
    ('High right',-27.35,-214.52,186.55,73.94,43.1,9.65,-211.65,-1,-57.5,183),
    ('Locker leaf',-29.30,-199.72,54.5,73.9,66.98,-66.3,-196.95,1,3.3,63)]:
    zone=group;support='R2 folded door core, face Y+2.14 and two through fasteners'
    # Return around a shallow drawn pan. The mounting flat under the handle stays at Y+2.37.
    form('enamelled skin',coat,x,y+2.14,z,w-1.16,h-1.16,1.05,
         [(.11,0),(0,.055),(0,.17),(.08,.23),(.67,.23),(.84,.206),(1.17,.095),(1.45,.071),(1.68,.073),(1.92,.108),(2.32,.218),(2.60,.23)],solid=True)
    planar(parts[-1],coat)
    # Door-back retaining pads. No clamp enters the shelf sweep.
    for s in [-1,1]:
        u=grab;v=z+s*(h/2-3.12)
        face('rebated buffer',seal,u,y-.56,v,.76,.44,36)
        face('moulded dimple',steel,u,y-.584,v,.27,.037,22)
    for signZ in [-1,1]:
        v=z+signZ*(h/2-6.6)
        zone=group;support='rolled leaf around fixed stainless pin, radial play 0.06 cm'
        mx=xp+sign*4.03
        panel('hinge bed',seal,mx,y-.32,v,5.89,5.04,1.04,.32)
        panel('pressed hinge flange',satin,mx,y-.5,v,5.48,4.79,.91,.21)
        for t in [-1,1]:
            u=mx+sign*1.69
            face('cup washer',steel,u,y-.64,v+t*1.43,.54,.15,36)
            face('button head',satin,u,y-.735,v+t*1.43,.42,.13,32)
            face('broached socket',ink,u,y-.76,v+t*1.43,.194,.04,6)
        # Side return bridges the pin to the backing plate. The bearing is bored, not a solid cylinder.
        def strip(n,x1,x2,a,b,d,mat):
            box(n,mat,min(x1,x2),max(x1,x2),a,b,v-d,v+d,.088)
        strip('neck',xp+sign*.02,xp+sign*4.42,y-.533,y-.32,.83,steel)
        strip('fold',xp-sign*.19,xp+sign*.28,y-.514,yp-.34,.82,steel)
        strip('raised web',xp+sign*.49,xp+sign*3.86,y-.602,y-.517,.264,satin)
        sleeve('door knuckle',satin,xp,yp,v-1.31,2.62,.49,.25,40)
        for t in [-1,1]:sleeve('bronze bush',bronze,xp,yp,v+t*1.22-.07,.14,.531,.247,40)
        zone='Cupboard carriage';support='captive double-shear fork / fixed to jamb'
        # Start the fixed pin inside the hollow sleeve, with separate thrust faces.
        pin('stainless pin',steel,(xp,yp,v-2.49),(xp,yp,v+2.49),.19,32)
        w0=xp-sign*(.96 if group!='Locker leaf' else .79)
        strip('fixed channel',w0-.218,w0+.218,y-2.41,yp+.125,2.77,metal)
        for t in [-1,1]:
            k=v+1.87*t
            turn('pintle boss',satin,xp,yp,[(k-.46,.275),(k-.39,.31),(k+.39,.31),(k+.46,.275)],40)
            box('knuckle bridge',steel,min(w0,xp),max(w0,xp),yp-.197,yp+.159,k-.33,k+.33,.096)
            turn('retaining head',metal,xp,yp,[(v+2.4*t-.07,.31),(v+2.4*t+.07,.31)],24)
            sleeve('thrust washer',bronze,xp,yp,v+t*1.36-.034,.068,.307,.225,36)
# Glaze, vitrified foot, iron-oxide rim, distinct turned lids and mechanically located bases.
zone='Upper liner';support='shelved stores with return rail, silicone wells and stacking feet'
for cell,u in enumerate([-102.65,-27.35]):
    for tier,zz in enumerate([164.33,187.16]):
        for j in range(3-tier):
            xx=u+((j-1)*21.57 if not tier else (j-.5)*30.3)
            yy=-235.5+(.6 if j==1 else -.48)
            bead('silicone locator',seal,xx,yy,zz+.235,7.22 if cell else 5.68,.235)
            if cell==0:
                for b in range(((4,3,2),(2,5))[tier][j]):
                    z=zz+b*2.31
                    band=((0,1,2),(2,0))[tier][j]
                    # A small unglazed foot, thrown shoulder, rounded return and concave inner well.
                    turn('stoneware',glaze,xx,yy,[(z+.22,4.62),(z+.39,5.07),(z+.67,5.57),(z+1.28,6.39),(z+2.19,7.39),(z+3.31,8.4),(z+4.38,9.07),(z+4.79,9.24),(z+4.94,9.19),(z+5.01,9.05),(z+4.97,8.92),(z+4.71,8.76),(z+3.52,8.02),(z+2.38,7),(z+1.69,6.13),(z+1.16,5.37),(z+.86,4.5),(z+.73,3.45),(z+.69,2)],72)
                    unwrapRound(glaze,xx,yy,z,band)
                    loop('unglazed foot',cream,xx,yy,[(z,4.44),(z,4.82),(z+.34,4.95),(z+.4,4.51)],48)
                    for dh,rr in [(4.58,9.153),(4.27,9.003)]:
                        bead('slip band',glaze,xx,yy,z+dh,rr,.063,64)
                        unwrapRound(glaze,xx,yy,z,3)
            else:
                ht=((12.3,16.7,14.2),(15.7,10.8))[tier][j]
                band=((0,1,2),(2,3))[tier][j]
                turn('powder coated canister',tin,xx,yy,[(zz,6.23),(zz+.24,6.59),(zz+.68,6.83),(zz+1.24,6.83),(zz+1.49,6.74),(zz+ht-1.52,6.74),(zz+ht-.96,6.59),(zz+ht-.71,6.34),(zz+ht,6.34)],72)
                unwrapRound(tin,xx,yy,zz,band)
                bead('base bead',satin,xx,yy,zz+.63,6.78,.15,64)
                bead('lid gasket',seal,xx,yy,zz+ht-.28,6.51,.21,64)
                turn('spun shallow lid',satin,xx,yy,[(zz+ht,6.63),(zz+ht+.19,6.92),(zz+ht+.86,6.92),(zz+ht+1.13,6.74),(zz+ht+1.19,6.52),(zz+ht+1.19,6.23),(zz+ht+.69,5.91),(zz+ht+.67,5.43)],72)
                bead('grip ring',steel,xx,yy,zz+ht+.52,6.91,.083,56)
                a=.11*(j-1)+.07*tier
                ux=xx+6.7*sn(a);uy=yy+6.7*cs(a)
                panel('clip backing',seal,ux,uy-.15,zz+ht-2.07,2.57,2.87,.47,.38)
                panel('snap lock',satin,ux,uy+.2,zz+ht-1.65,2.21,3.23,.43,.37)
                px('wire latch',steel,ux-1.3,uy+.57,zz+ht-.43,2.6,.19,18)
                panel('thumb tab',amber if j==1 else blue,ux,uy+.55,zz+ht-2.26,1.67,.78,.29,.15)
    # A shielded batten per bay behind the fascia: opal return below the front edge.
    box('light housing',metal,u-23,u+23,-231.14,-226.4,207.46,208.86,.46)
    box('opal diffuser',lenses[cell],u-22.4,u+22.4,-230.53,-226.98,206.56,207.46,.23)
    box('glare vane',steel,u-22.82,u+22.82,-226.65,-226.34,207.31,207.68,.11)
exec(base7[base7.index("for row in parts[:kept]:\n    bpy.data.objects"):].replace("print('H07'","print('H08R3'"))
