"""Pressed channels, bored seat clevises, pivot pins, and sewn upholstery. All dimensions in ship cm."""
import math

import numpy as np

from sections import mesh_object, solid


def mesh(name, vertices, faces, material, smooth=False):
    return solid(name, np.asarray(vertices) * (1, -1, 1), faces, material, smooth)


def rounded_radius(direction, half_w, half_h, fillet, center_z=0):
    """Distance along a ray from the pin/panel centre to a rounded rectangle."""
    u, v = direction
    lo, hi = 0.0, 2 * (half_w + half_h + abs(center_z))
    for _ in range(25):
        m = (lo + hi) * .5
        a, b = abs(u*m)-half_w+fillet, abs(v*m-center_z)-half_h+fillet
        sdf = math.hypot(max(0., a), max(0., b)) + min(max(a, b), 0.) - fillet
        if sdf > 0:
            hi = m
        else:
            lo = m
    return .5*(lo+hi)


def upholstery(name, profile, material, head=False):
    """One watertight cover. The seam turns a round corner into both gussets."""
    profile = np.asarray(profile)
    z0, z1 = profile[0,0], profile[-1,0]
    mid, H = (z0+z1)*.5, (z1-z0)*.5
    side = .963
    W = max(profile[:,1])*side
    fillet = 5.1 if head else 7.2
    inset_y, inset_z = (2.5, 2.65) if head else (3.2, 3.9)
    z_stations = [z0]
    for a,b in zip(profile[:-1,0],profile[1:,0]):
        z_stations.extend(np.linspace(a,b,math.ceil((b-a)/5)+1)[1:])
    width_stations = np.linspace(-W,W,19 if head else 25)
    border = ([(W,z-mid) for z in z_stations] + [(x,H) for x in width_stations[-2::-1]]
              + [(-W,z-mid) for z in z_stations[-2::-1]] + [(x,-H) for x in width_stations[1:-1]])
    border = np.asarray(border)
    directions = border / np.linalg.norm(border, axis=1)[:,None]
    vertices,faces,lookup=[],[],{}
    def vertex(p):
        k=tuple(np.round(p,6))
        if k not in lookup:
            lookup[k]=len(vertices)
            vertices.append(p)
        return lookup[k]
    def section(z):
        return [np.interp(z,profile[:,0],profile[:,k]) for k in (1,2,3)]
    def surface(chart, relief=0.):
        lateral, vertical = chart
        z=vertical+mid
        w, back, front = section(z)
        yf=side*lateral/W
        sin_a=abs(yf)**(1/.66)
        rear=(back+front)*.5-(front-back)*.5*max(0,1-sin_a*sin_a)**.30
        # A shallow crown between the turned seams, with tension localized at the shoulders.
        fade=max(0.,1-max(abs(lateral)/W,abs(vertical)/H)**2)
        if head:
            strain=.43*math.exp(-((abs(lateral)/W-.75)/.22)**2-((vertical/H+.26)/.54)**2)
        else:
            strain=.72*math.exp(-((abs(lateral)/W-.75)/.25)**2-((vertical/H-.53+.38*(abs(lateral)/W-.72))/.16)**2)
        x=rear+relief+fade*(strain-.22)
        # The existing rigid nameplate mounts immediately behind X682.5.
        if not head and abs(lateral)<17 and 113<z<127:
            x=max(x,682.94)
        return [x,w*yf,z]
    def link(a,b):
        for i in range(len(a)):
            j=(i+1)%len(a)
            faces.append((a[i],a[j],b[j],b[i]))
    previous=[vertex(surface(p)) for p in border]
    def seam_loop(offset):
        return np.array([d*rounded_radius(d,W-inset_y+offset,H-inset_z+offset,fillet+offset) for d in directions])
    near=seam_loop(1.05)
    ring=[vertex(surface(p)) for p in .5*(border+near)]
    link(previous,ring)
    previous=ring
    # Offsets are cut into the cloth surface; there is no separate piping cylinder.
    for off,depth in ((1.05,0.),(.58,-.08),(.25,.13),(.025,.55),(-.19,.63),
                      (-.42,.22),(-.66,-.12),(-1.05,-.18),(-1.6,0.)):
        contour=seam_loop(off)
        ring=[vertex(surface(p,depth*(.80 if head else 1.))) for p in contour]
        link(previous,ring)
        previous=ring
    for factor in (.82,.62,.41,.19):
        ring=[vertex(surface(p)) for p in contour*factor]
        link(previous,ring)
        previous=ring
    center=vertex(surface((0.,0.)))
    faces.extend((previous[i],previous[(i+1)%len(previous)],center) for i in range(len(previous)))
    # The side and front use the B profile. Reuse the exact seam-border vertex IDs at the join.
    t=math.asin(side**(1/.66))
    angles=np.linspace(math.pi+t,3*math.pi-t,35)
    strips=[]
    for z in z_stations:
        w,back,front=section(z)
        strip=[vertex(surface((-W,z-mid)))]
        for a in angles[1:-1]:
            c,s=math.cos(a),math.sin(a)
            strip.append(vertex(((back+front)/2+(front-back)/2*math.copysign(abs(c)**.60,c),
                                 w*math.copysign(abs(s)**.66,s),z)))
        strip.append(vertex(surface((W,z-mid))))
        if strips:
            old=strips[-1]
            faces.extend((old[i],old[i+1],strip[i+1],strip[i]) for i in range(len(strip)-1))
        strips.append(strip)
    for z,arc in ((z0,strips[0]),(z1,strips[-1])):
        w,back,front=section(z)
        center=vertex(((back+front)/2,0,z))
        end=arc+[vertex(surface((u,z-mid))) for u in width_stations[-2:0:-1]]
        faces.extend((end[i],end[(i+1)%len(end)],center) for i in range(len(end)))
    obj=mesh(name,vertices,faces,material,True)
    for p in obj.data.polygons:
        if abs(p.normal.z)>.99999 and min(abs(p.center.z-z0),abs(p.center.z-z1))<.0001:
            p.use_smooth=False
    return obj


def ear(name, center, x0, x1, width, top, bottom, radius, material):
    """A thick, chamfered lug with a real through bore. The hole shares its boundary with both end faces."""
    cy,cz=center
    angles=np.linspace(0,math.tau,32,endpoint=False)
    rings=[]
    for ax,inset,bore in ((x0,.25,False),(x0+.25,0,False),(x1-.25,0,False),(x1,.25,False),
                          (x1,.17,True),(x1-.18,0,True),(x0+.18,0,True),(x0,.17,True)):
        line=[]
        for a in angles:
            d=(math.cos(a),math.sin(a))
            r=radius+inset if bore else rounded_radius(d,width-inset,(top+bottom)/2-inset,
                                                        min(width-inset-.06,2.5-inset),(top-bottom)/2)
            line.append((ax,cy+r*d[0],cz+r*d[1]))
        rings.append(line)
    verts=np.array(rings).reshape(-1,3)
    count=len(angles)
    faces=[(i*count+j,i*count+(j+1)%count,((i+1)%len(rings))*count+(j+1)%count,
            ((i+1)%len(rings))*count+j) for i in range(len(rings)) for j in range(count)]
    return mesh(name,verts,faces,material)


def pin_and_bush(name,center,face,far,r,metal,dark):
    y,z=center
    n=24
    angles=np.linspace(0,math.tau,n,endpoint=False)
    def line(x,rad,hexagon=False):
        def radius(a):
            if not hexagon:return rad
            return rad*math.cos(math.pi/6)/math.cos(a%(math.pi/3)-math.pi/6)
        return [(x,y+radius(a)*math.cos(a),z+radius(a)*math.sin(a)) for a in angles]
    # A bearing ring is pressed into the bore. The turned head has one blind hexagonal tool socket.
    dims=[(face+.45,r*1.03),(face+.03,r*1.48),(face-.22,r*1.51),(face-.38,r*1.43),
          (face-.38,r*1.17),(face-.21,r*1.10),(face+.45,r*1.10)]
    rr=[line(x,rad) for x,rad in dims]
    verts=np.array(rr).reshape(-1,3)
    faces=[(j*n+i,j*n+(i+1)%n,((j+1)%len(rr))*n+(i+1)%n,((j+1)%len(rr))*n+i)
           for j in range(len(rr)) for i in range(n)]
    bush=mesh(name+" bearing ring",verts,faces,dark)
    rings=[line(far,r*.93),line(far-.18,r),line(face-.18,r),line(face-.35,r*1.17),
           line(face-.68,r*1.16),line(face-.78,r*1.04),line(face-.78,r*.57,True),
           line(face-.60,r*.51,True),line(face-.10,r*.51,True)]
    pin=mesh_object(name+" socket pin",rings,metal,False)
    pin.data.materials.append(dark)
    # The blind bottom and its walls are below the lip, producing their own occlusion.
    for poly in pin.data.polygons:
        if poly.index>=7*n and poly.center.x<face+.05:
            poly.material_index=1
    return [bush,pin]


def pressed_frame(stations, frame, joint, metal):
    items=[]
    for side in (-1,1):
        lower=(side*32.85,65.4)
        upper=(side*27.12,148.70)
        # Two fork cheeks seat on the same locally flared foot; the side member fits between them.
        items.append(ear(f"Lower outer cheek {side}",lower,680.77,682.27,3.95,4.65,7.55,1.44,joint))
        items.append(ear(f"Lower inner cheek {side}",lower,686.87,688.68,3.85,4.57,7.40,1.44,joint))
        items.append(ear(f"Rail lower eye {side}",lower,682.72,686.39,2.95,8.0,3.20,1.43,frame))
        items+=pin_and_bush(f"Lower pivot {side}",lower,680.77,688.63,1.25,metal,joint)
        shoe=[]
        for z,x,half_x,half_y,r in ((55.50,693.45,12.10,4.65,1.20),(56.1,693.4,12.28,4.80,1.25),
                                    (58.2,693.4,12.28,4.80,1.25),(58.75,693.3,12.05,4.57,1.10),
                                    (60.20,691.65,10.72,3.98,1.0)):
            shoe.append([(u,v,z) for u,v in _round_xy(x,lower[0],half_x,half_y,r)])
        items.append(mesh_object(f"Bolster mounting foot {side}",shoe,joint))
        # The front bearing bracket fits the upholstered shoulder. The thinner rear eye belongs to the rail.
        items.append(ear(f"Shoulder frame eye {side}",upper,681.15,684.0,2.78,3.55,6.65,1.30,frame))
        items.append(ear(f"Shoulder carrier eye {side}",upper,684.43,691.85,2.85,3.62,4.05,1.30,joint))
        items+=pin_and_bush(f"Shoulder pivot {side}",upper,681.15,691.72,1.12,metal,joint)
        shoulder=[]
        for z,x,hx,hy in ((145.2,692.2,3.5,2.25),(146.1,692.2,3.8,2.5),(150.6,692.2,3.8,2.5),(151.4,692.2,3.45,2.15)):
            shoulder.append([(u,v,z) for u,v in _round_xy(x,side*26.1,hx,hy,.72)])
        items.append(mesh_object(f"Shoulder carrier heel {side}",shoulder,joint))
        lines=[]
        zs=(70.0,71.1,72.7,74.9,77.8,81,87,98,111,122,128,131.5,135,139,142.0,143.7,145.4,146.2)
        for z in zs:
            cx,cy,hx,hy=[np.interp(z,stations[:,0],stations[:,k]) for k in (1,2,3,4)]
            # A real folded hat section, with a pressed face and two short rearward returns.
            # Its central recess fades under the two solid bearing ends.
            a=np.clip((z-70.5)/9.0,0,1)
            b=np.clip((146.1-z)/9.0,0,1)
            depth=.18+1.43*min(a*a*(3-2*a),b*b*(3-2*b))
            width=hy+.15
            front=cx-hx
            if z<74:
                front=np.interp(z,(70,74),(682.65,front))
                cy=np.interp(z,(70,74),(32.85,cy))
                width=np.interp(z,(70,74),(2.67,width))
            if z>142.5:
                cy=np.interp(z,(142.5,146.2),(np.interp(142.5,stations[:,0],stations[:,2]),27.12))
            returns=np.interp(z,(70,75,140,146.2),(3.50,4.6,4.6,2.58))
            cross=[(-1.,returns),(-1.,.56),(-.95,.23),(-.85,.05),(-.72,0.),(-.62,.14),
                   (-.44,depth-.12),(-.34,depth),(.34,depth),(.44,depth-.12),(.62,.14),(.72,0.),
                   (.85,.05),(.95,.23),(1.,.56),(1.,returns),(.84,returns),(.84,.67),(.76,.53),
                   (.72,.51),(.57,.67),(.48,depth+.26),(.35,depth+.46),(-.35,depth+.46),
                   (-.48,depth+.26),(-.57,.67),(-.72,.51),(-.76,.53),(-.84,.67),(-.84,returns)]
            lines.append([(front+dx,side*cy+fy*width,z) for fy,dx in cross])
        items.append(mesh_object(f"Pressed seat channel {side}",lines,frame,True))
    beam=[]
    for y in (-33.0,-30.6,-27,-20,20,27,30.6,33.0):
        fade=np.clip((30.6-abs(y))/4.5,0,1)
        w=.78*fade
        cross=[(692.15,64.45),(684.5,64.45),(683.65,64.12),(683.20,63.58),(683.20,62.95),
               (683.27+w,62.0),(683.27+w,60.65),(683.18,59.87),(683.18,59.31),
               (683.65,58.70),(684.40,58.43),(690.45,58.43),(690.45,58.98),
               (684.56,58.98),(683.74,59.52),(683.76+w,60.65),(683.76+w,62.02),
               (683.76,63.43),(684.71,63.89),(692.15,63.89)]
        beam.append([(x,y,z) for x,z in cross])
    items.append(mesh_object("Folded lower crossmember",beam,frame))
    return items


def _round_xy(x,y,hx,hy,r):
    from sections import ring_rect
    return ring_rect(x,y,hx,hy,r,3)
