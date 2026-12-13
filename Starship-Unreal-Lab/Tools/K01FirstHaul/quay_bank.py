"""Two vertical light banks with the per-face extents encoded in 7 bits.
The upper bit is the 4096 row number. No extra vertex stream or engine files.
The binder, integrator and shader are generated together."""
def full(base):
    return base.startswith('crossing') and int(base[8:])>=100

def bank(s):
    patches=[
        ('const int sizes[15]={1,2,3,4,5,6,8,11,15,21,28,38,52,72,96};',
         'const int sizes[11]={1,2,3,4,6,9,14,21,34,55,96};'),
        ('for(int i=0;i<14;', 'for(int i=0;i<10;'),('return 14;', 'return 10;'),
        ('(y>>8)<<4','((y>>8)&15)<<4'),('1+a+15*b','1+a+11*b+128*(y>>12)'),
        ('if(Next>Height)','if(Next>Height||y+h>8192)')]
    for orig,dst in patches:
        if s.count(orig)!=1:raise ValueError(orig)
        s=s.replace(orig,dst)
    return s

def surveys(s):
    # The bridge and station darkness have independent charts. Baked source
    # dimensions are also written to the build manifest, never inferred at runtime.
    limits={'RelayEquipment':(0,3192,78),'Mooring':(3192,4140,332),
            'HavenDistrict':(4140,7464,73),'HavenPiers':(7464,8192,126)}
    import re
    for i,(key,(y,z,d)) in enumerate(limits.items()):
        s,n=re.subn(r'insert\(M,'+str(i)+r',[0-9,]+"'+key+r'"\);',
                    f'insert(M,{i},{y},{z},{d},"{key}");',s)
        if n!=(2 if i<2 else 1):raise ValueError((key,n))
    return s

def insolation(s):
    # Bearings in each port's local frame are constant as the ship turns.
    # The star radius over the system distance is the angular penumbra.
    for old,new in [
        ('rgba[4096*4096*3]','rgba[4096*8192*4]'),
        ('int offset=3*','int offset=4*'),('rgba[3*','rgba[4*'),
        ('static constexpr int samples=16;', 'static constexpr int samples=24;'),
        ('    nearby.clear();','''    nearby.clear();
    const Vec sun=(f.group>=2?Vec{.359f,.736f,.574f}:Vec{.690f,.6693f,.2755f}).unit();
    const float incoming=n.dot(sun);
    const float radius=(f.group>=2?.00967f:.00980f);
    const auto su=sun.cross({0,0,1}).unit(),sv=su.cross(sun);'''),
        ('        rgba[offset]=byte(float(open)/samples);','''        rgba[offset]=byte(float(open)/samples);
        int sunlit=0;
        if(incoming>0.f){
            for(int l=0;l<5;l++){
                const Vec qray=sun+(su*localDirection[l*5].x+sv*localDirection[l*5].y)*radius;
                sunlit+=!hit(x,qray,1600.f);
            }
        }
        rgba[offset+3]=byte(sqrtf(std::max(0.f,incoming)*sunlit*.2f));''')]:
        if old not in s:raise ValueError(old)
        s=s.replace(old,new)
    return s

def modify(s,base):
    return surveys(s) if full(base) else s
