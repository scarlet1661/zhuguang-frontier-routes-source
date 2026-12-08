"""Design-only rock and station cavity, in metres along site-local UE axes."""
from collections import Counter
from pathlib import Path
import json
import numpy as np

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/RockStation613"
INNER = np.array([(-171,-8),(-74,-7),(0,-7),(78,-7),(177,-8),(189,3),
                  (195,34),(169,76),(119,105),(64,119),(4,128),(-46,121),
                  (-103,107),(-142,91),(-176,58),(-182,19)], float)
OUTER = np.array([(-226,-176),(-138,-240),(-29,-259),(123,-228),(239,-183),
                  (328,-108),(358,2),(332,106),(282,168),(178,207),(72,236),
                  (-33,209),(-167,184),(-272,128),(-308,68),(-313,-67)], float)
# Front rim recedes over the approach while the flanks project beyond it.
FRONT = np.array([338,322,310,325,356,375,369,308,249,211,197,184,219,260,335,365])
REAR = np.array([288,286,285,285,302,315,309,302,293,283,271,278,292,301,297,294])
STATIONS = np.array([-1,-.87,-.65,-.43,-.39,-.14,0,.24,.28,.48,.71,.88,1.])
N = len(INNER)

def mesh():
    rings=[]
    for t in STATIONS:
        for layer in (0,1):
            poly=(INNER if layer==0 else OUTER).copy()
            if layer==0:
                # A generous working hall leads into a smaller, service-side exit.
                poly[:,0]*=1-(.52 if t<0 else .26)*abs(t)**2
                poly[5:,1]*=1-(.42 if t<0 else .25)*abs(t)**2
                poly[5:,0]+=5*np.sin(3*t+np.arange(N-5)*.7)*abs(t)
                poly[6:15,1]+=4*np.sin(4*t+np.arange(9)*.9)*abs(t)
                x=t*(REAR if t<0 else FRONT)
            else:
                poly*=1-.34*abs(t)**1.7
                i=np.arange(N)
                poly[:,0]+=14*np.sin(3.8*t+i*.89)+7*np.cos(6*t-i*.54)
                poly[:,1]+=11*np.cos(3.3*t+i*1.53)+6*np.sin(5*t-i*.7)
                # Two offset slabs, strongest on opposite flanks, give the
                # silhouette distinct shoulders instead of a uniform tunnel.
                west=np.exp(-((i-12)/3.4)**2)
                east=np.exp(-((i-7)/2.6)**2)
                if -.39<=t<=.24:
                    poly[:,1]+=west*44-east*9
                    poly[:,0]-=west*22
                if t>=.28:
                    poly[:,0]+=east*34
                    poly[:,1]+=east*24
                x=t*(REAR+101+19*np.sin(i*1.51) if t<0
                     else FRONT+50+14*np.cos(i*1.3))
            rings.append(np.column_stack((x,poly)))
    rings=np.array(rings).reshape(len(STATIONS),2,N,3)
    verts=rings.reshape(-1,3).tolist()
    faces=[]; groups=[]
    def vertex(k,l,j):return (k*2+l)*N+j%N
    def quad(a,b,c,d,tag):
        faces.extend(((a,b,c),(a,c,d)));groups.extend((tag,tag))
    # Make the floor support the two installed berth footings at |Y| 47.5–58.5 m.
    # The top of each projecting rock shelf stays below the plinth cap at -4.70.
    def floor_strip(k,j):
        a,b=vertex(k,0,j),vertex(k,0,j+1)
        if not 3<=k<=10:return [a,b]
        lo,hi=rings[k,0,j],rings[k,0,j+1]
        levels=[(-62,-5.3),(-47,-5.3),(-44,-6.2)] if j==1 else [(44,-6.2),(47,-5.3),(62,-5.3)]
        strip=[a]
        for y,z in levels:
            u=(y-lo[1])/(hi[1]-lo[1])
            assert 0<u<1
            pos=lo*(1-u)+hi*u
            weight=np.clip((172-abs(pos[0]))/65,0,1)
            pos[2]+=(z-pos[2])*weight
            strip.append(len(verts))
            verts.append(pos.tolist())
        return strip+[b]
    floors={(k,j):floor_strip(k,j) for k in range(len(STATIONS)) for j in (1,2)}
    for k in range(len(STATIONS)-1):
        for j in range(N):
            quad(vertex(k,1,j),vertex(k,1,j+1),vertex(k+1,1,j+1),vertex(k+1,1,j),'exterior')
            ids=[vertex(k,0,j),vertex(k+1,0,j),vertex(k+1,0,j+1),vertex(k,0,j+1)]
            if j in (1,2):
                left,right=floors[k,j],floors[k+1,j]
                if len(left)==len(right):
                    for i in range(len(left)-1):
                        quad(left[i],right[i],right[i+1],left[i+1],'floor')
                elif len(left)==2:
                    for a,b in zip(right,right[1:]):
                        faces.append((left[0],a,b));groups.append('floor')
                    faces.append((left[0],right[-1],left[-1]));groups.append('floor')
                else:
                    for a,b in zip(left,left[1:]):
                        faces.append((a,right[-1],b));groups.append('floor')
                    faces.append((left[0],right[0],right[-1]));groups.append('floor')
            elif STATIONS[k]==-.14 and j==5:
                a,b,c,d=np.array([verts[idx] for idx in ids])
                mouth=[];back=[]
                for u,w in ((.08,.06),(.91,.06),(.91,.86),(.08,.86)):
                    corner=(1-w)*((1-u)*a+u*b)+w*((1-u)*d+u*c)
                    mouth.append(len(verts));verts.append(corner.tolist())
                    back.append(len(verts));verts.append((corner+[5,39+6*w,3*w]).tolist())
                for n in range(4):
                    m=(n+1)%4
                    quad(ids[n],ids[m],mouth[m],mouth[n],'cutwall')
                    quad(mouth[n],mouth[m],back[m],back[n],'adit')
                quad(*back,'workingface')
            else:
                quad(*ids,'floor' if j<4 else 'cutwall' if j in (4,5,14,15) else 'roof')
    for k,reverse in ((0,True),(len(STATIONS)-1,False)):
        # The forward entrance breaks across two offset fracture benches.
        # Keep the path and the existing throat clear; break up the vast apron
        # below the mouth and the cliff above it at whole-ship viewing scale.
        contours=[[vertex(k,0,j) for j in range(N)]]
        if not reverse:
            for fraction,throw in ((.34,18.),(.67,37.)):
                contour=[]
                for j in range(N):
                    a,b=rings[k,:,j]
                    split=fraction+.06*np.sin(j*1.79)
                    v=a*(1-split)+b*split
                    v[0]+=throw*np.cos((j-2)*.81)+14*np.sin(j*1.65+4*split)
                    if j in (0,1,2,3,4):
                        v[2]+= (8 if split<.5 else -8)*np.cos((j-1)*.58)
                    contour.append(len(verts))
                    verts.append(v.tolist())
                contours.append(contour)
        contours.append([vertex(k,1,j) for j in range(N)])
        for near,far in zip(contours,contours[1:]):
            for j in range(N):
                n=(j+1)%N
                a,b,c,d=near[j],far[j],far[n],near[n]
                quad(*( (d,c,b,a) if reverse else (a,b,c,d) ),'lip')
    verts=np.asarray(verts); faces=np.asarray(faces)
    triangles=verts[faces]
    volume=np.einsum('ij,ij->i',triangles[:,0],np.cross(triangles[:,1],triangles[:,2])).sum()/6
    if volume<0:faces=faces[:,::-1]
    return rings,verts,faces,np.array(groups)

def overlaps(tris,bounds):
    """Closed triangle vs AABB, 13 separating axes, including tangency."""
    lo,hi=np.asarray(bounds);centre=(lo+hi)/2;ext=(hi-lo)/2
    q=tris-centre
    ok=((q.min(1)<=ext) & (q.max(1)>=-ext)).all(1)
    sides=[q[:,j]-q[:,j-1] for j in range(3)]
    axes=[np.cross(sides[0],sides[1])]
    axes.extend(np.cross(side,axis) for side in sides for axis in np.eye(3))
    for a in axes:
        r=abs(a)@ext
        dots=np.einsum('nvc,nc->nv',q,a)
        ok&=(dots.min(1)<=r+1e-8)&(dots.max(1)>=-r-1e-8)
    return int(ok.sum())

def in_solid(tris,point):
    v=tris-point
    a,b,c=v.transpose(1,0,2)
    al,bl,cl=np.linalg.norm(v,axis=2).T
    dot=lambda x,y:np.einsum('ij,ij->i',x,y)
    omega=2*np.arctan2(dot(a,np.cross(b,c)),al*bl*cl+dot(a,b)*cl+dot(b,c)*al+dot(c,a)*bl)
    return abs(omega.sum())>2*np.pi

def load(p):return json.loads(p.read_bytes())

def build():
    OUT.mkdir(parents=True,exist_ok=True)
    rings,verts,faces,groups=mesh()
    tri=verts[faces]
    edges=Counter((a,b) for f in faces for a,b in zip(f,np.roll(f,-1)))
    assert all(n==1 and edges[(b,a)]==1 for (a,b),n in edges.items())
    assert np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1).min()>1
    protect=load(LAB/'Automation/Evidence/Environment571/protection.json')
    pad=load(LAB/'Automation/Evidence/Foundation574/runtime-pad.json')
    boxes={name:[d['min'],d['max']] for name,d in protect['originalKeepClearCm'].items()}
    boxes['runtimePad']=pad['boundsCm']
    rows=load(LAB/'Content/World428/Data/assembly.json')['pieces']
    for row in rows:
        if row['id'].startswith('belt_mine/') and (row['id'].split('/')[-1] in {'000','001','002','003','004','008','009','010','011','012','020','021','022','023','024','025'} or '/reuse' in row['id']):
            boxes[row['id']]=row['boundsUeCm']
    results={}
    for name,cm in boxes.items():
        bounds=np.array(cm)/100
        results[name]={'surfaceTrianglesInBox':overlaps(tri,bounds),'boxCentreInRock':bool(in_solid(tri,bounds.mean(0)))}
    env=load(LAB/'Content/World428/Data/environment571.json')['instances']
    hits=[]
    for r in env:
        bounds=np.array(r['boundsUeCm'])/100
        if overlaps(tri,bounds) or in_solid(tri,bounds.mean(0)):hits.append(r['id'])
    buf=['# MAIN613 design blockout. Site-local UE axes XYZ, metres. Origin is berth centre.']
    buf+=['v %.5f %.5f %.5f'%tuple(v) for v in verts]
    previous=None
    for f,g in zip(faces,groups):
        if g!=previous:buf.append('g '+g);previous=g
        buf.append('f %d %d %d'%tuple(f+1))
    (OUT/'belt-mine-cavern-metres.obj').write_text('\n'.join(buf)+'\n',encoding='ascii')
    stats={'designOnly':True,'unit':'m','boundsM':[verts.min(0).round(2).tolist(),verts.max(0).round(2).tolist()],
           'dimensionsM':np.ptp(verts,axis=0).round(2).tolist(),
           'triangles':len(tri),'closedOrientedEdges':True,'staticBoxes':results,'nearbyRocksCompared':len(env),'nearbyBoxIntersection':hits,
           'roofAtBerthM':float(rings[list(STATIONS).index(0),0,10,2]),'frontRoofLipXMetres':int(FRONT[10]),'rearExitXMetres':-int(REAR[2]),
           'northAdit':'A blind lateral excavation behind the north plant; 39–45 m of additional depth towards +Y.',
           'limits':'Concept only. No native collision, lighting, sweep, merger with retained pedestal geometry or material validation. Existing fixed footholds require a local blend in the final model.'}
    (OUT/'greybox-check.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(stats)
    assert all(not (q['surfaceTrianglesInBox'] or q['boxCentreInRock']) for q in results.values()) and not hits

if __name__=='__main__':build()
