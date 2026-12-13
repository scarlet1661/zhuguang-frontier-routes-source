"""Views for the underglaze mural and the freight exchange. Render the actual
workshop drawings from one oblique sun. No screenshots, camera tricks or readback
from a player save. Every silhouette can be built again in the private lab."""
from sun_print import np,Image,math,sys,eye,geometry,artwork,OUT,HERE
from PIL import ImageOps
PORTS={
    'haven':('keel:inc,morningstar:Crown,hall',(456.,172.,36.),1710.),
    'relay':('keel:inc,meridian:ObserverCity,hall,freight',(-155.,0.,46.),1975.),
    'meadow':('canopy:WFCultivationArc,hall',(105.,-83.,9.),519.)}
VIEWS={
    'haven':[(-135,16,3),(48,19,-21),(-90,-20,-23),(161,19,-6),(156,48,11),(-52,21,-29)],
    'relay':[(-46,12,9),(63,8,1),(-78,16,-8),(153,37,6),(22,-9,20),(-14,21,-9)],
    'meadow':[(-102,54,7),(75,14,18),(152,20,18),(118,40,-11),(27,7,-8),(-13,65,37)]}
def proof(port,poses,w,aa):
    mods,gaze,d=PORTS[port]
    def orbit(pose):
        a,b,r=map(math.radians,pose)
        origin,f,u,fov=eye(*(np.array(gaze)+d*np.array([math.cos(a)*math.cos(b),math.sin(a)*math.cos(b),math.sin(b)])),*gaze,76)
        return origin,f,u*math.cos(r)+np.cross(f,u)*math.sin(r),fov
    views=[orbit(p) for p in poses]
    geom,build=geometry(mods.split(','))
    return artwork(views,geom,build,w,aa,(.27,-.66,.86),True)
def strip(port,w=448):
    frames=proof(port,VIEWS[port],w,1)
    grid=Image.new('RGB',(w*2,w*9//16*3),'#0b171c')
    for j,v in enumerate(frames):grid.paste(v,(j%2*w,(j//2)*(w*9//16)))
    return grid
# The silhouettes are material production inputs, not illustrations to be
# rediscovered by searching old render folders. Cache only the crop used.
def key():
    from isolate import digest
    parts=['port_profiles.py','sun_print.py','sun_print.inl','ao_bvh.h','dock_jacket.inl',
         'meridian.inl','canopy.inl','morningstar.inl','keel.inl','quayhead.inl','quayhead.py',
         'orbital_pier.inl','winchhouse.inl','tower_build.py','signal_gantry.inl','spur.inl']
    return {k:digest(HERE/k) for k in parts}
def master():
    from isolate import store,load,digest
    folder=OUT/'profiles96'
    folder.mkdir(parents=True,exist_ok=True)
    current=key()
    files={}
    sentinel=folder/'print.json'
    last=load(sentinel) if sentinel.is_file() else {}
    for port,num in [('haven',0),('relay',3),('meadow',0)]:
        dest=folder/(port+'.png')
        if last.get('key')!=current or not dest.is_file() or last['art'].get(port)!=digest(dest):
            w=3424 if port=='haven' else 2160
            w+=(-w)%16
            img=proof(port,[VIEWS[port][num]],w,1)[0]
            area=img.getbbox()
            assert area[0]>2 and area[1]>2 and area[2]<w-2 and area[3]<img.height-2,(port,area,img.size)
            img=img.crop(area)
            img.save(dest,compress_level=3)
            print(port,img.size,dest.stat().st_size,flush=True)
        files[port]=digest(dest)
    store(sentinel,dict(key=current,art=files))
    return folder
if __name__=='__main__' and sys.argv[1]=='build':
    print(master())
elif __name__=='__main__':
    import io,base64
    img=strip(sys.argv[1],int(sys.argv[2]))
    a=io.BytesIO()
    img.save(a,format='JPEG',quality=93)
    print(base64.b64encode(a.getvalue()).decode('ascii'))
