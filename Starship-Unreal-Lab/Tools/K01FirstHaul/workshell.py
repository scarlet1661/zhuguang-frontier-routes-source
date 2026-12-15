"""Red Falcon. Pressed panel atlas for the same geometry in Three and Unreal.
Fit colour breaks on both axes from real plate positions. No repeated part tags,
stickers on the cockpit glass, or projections into the equipment throat.
"""
import hashlib,json,sys
import numpy as np
import hullpaint as paint
import foundry_type as fonts
import shipwright as survey
from hullpaint import (BONE,MILK,SAGE,REED,IRON,CLAY,IVORY,INK,GOLD,HONEY,EDGE,
                        SILT,ALLOY,SEAL,SLATE,GRIP,Image,clipper)
from rib_loft import frames,stays,emit,lib,put,js,SITE,OUT,HERE,write,digest,CACHE

# Enough room for the two compressor banks. Millimetres are drawn separately.
PLANS=[p if i in (0,5) else p[:5]+(472,p[6],640) for i,p in enumerate(survey.PLAN)]
TILES=[(u,v, [a,1.5,1.5,1.,1.,a][i])for i,(u,v,a)in enumerate(paint.TILES)]
CHIPS=dict(primer=8,jade=7,web=3,rail=13,rim=15,well=11,deep=19,ochre=20,
           bronze=24,window=19,chamber=19,toolLip=8,toolBand=3,toolCast=15,toolGrip=19,toolSteel=13,toolOxide=3,toolSage=18)
SALT=(196,199,182,132)
SPRUCE=(109,130,118,153)
BRASS=(204,154,78,102)

# Three non-overlapping mask planes in the 1536 x 656 lacquer offcut.
# The same die positions, scales and depth tests generate GLSL and HLSL.
# x,z, atlas centre, px/cm, mask channel, y gate, half-width/height, ink.
BADGES=[
    (0.,215.,3328,1212,7.15,'r',-377.,-366.,99.,39.,INK),
    (232.,192.,3020,1212,7.,'g',-371.,-353.,61.,36.,INK),
    (300.,204.,3328,1212,5.38,'b',366.,390.,83.,53.,INK),
    (-138.56,165.,3828,1212,24.,'g',355.9,372.,8.75,8.,INK),
]

def press_labels(atlas):
    labels=[
        [('地勤接口',0,238.7,95.,20.3),('PWR',76.6,232,12.,4.05),
         ('LINK',-79.4,232,12.,4.05),('AUX',-.53,188,13.,4.4)],
        [('K-01',232,202,106,41),('K E S T R E L',230,165,78,10.5)],
        [('K-01',300,211,153,56),('K E S T R E L',300,168,96,10.4)],
        [('1A',-138.56,165,12.90,11.55)],
    ]
    L=[Image.new('L',(1536,640)) for _ in range(3)]
    for (x,z,u,v,mag,channel,low,high,hw,hh,_),words in zip(BADGES,labels,strict=True):
        for word,X,Z,W,H in words:
            p=fonts.logotype(word)
            if high<0:p=fonts.ImageOps.mirror(p)
            scale=mag*min(W/p.width,H/p.height)
            p=p.resize(tuple(round(s*scale)for s in p.size),Image.Resampling.LANCZOS)
            i=u+round((X-x)*mag)-p.width//2
            j=v-round((Z-z)*mag)-p.height//2
            assert max(u-hw*mag,2560)<i and i+p.width<min(4096,u+hw*mag)
            assert max(v-hh*mag,896)<j and j+p.height<min(1536,v+hh*mag)
            L['rgb'.index(channel)].paste(p,(i-2560,j-896))
    atlas.paste(Image.merge('RGBA',(*L,Image.new('L',L[0].size,255))),(2560,896))

def copy_fit(web=False):
    # Avoid projecting the copies onto the door, cockpit, or roof.
    vec='vec' if web else 'float'
    pos,dx,dy,col,gloss=('pCM','pa','pb','rgb','lacquer') if web else ('p','a','b','albedo','brush')
    code=[]
    for x,z,u,v,k,mask,low,high,hw,hh,ink in BADGES:
        ref=f'{vec}2({x:.5f},{z:.5f})'
        sample='textureGrad(coldRoll,' if web else 'Texture2DSampleGrad(Pigment,PigmentSampler,'
        ink3=','.join(f'{a/255.:.6f}'for a in ink[:3])
        limit='' if web else 'Projection>.5 && '
        # Match a flat transfer on the actual shoe, not a separate card.
        code.append(f"""
        {{
            {vec}2 folio={pos}.xz-{ref};
            if({limit}{pos}.y>{low:.3f} && {pos}.y<{high:.3f} && abs(folio.x)<{hw:.3f} && abs(folio.y)<{hh:.3f}){{
                {vec}2 stepUV={vec}2({k:.5f},-{k:.5f})/4096.;
                {vec}2 sheet={vec}2({u}.,{v}.)/4096.+folio*stepUV;
                float letter={sample}sheet,{dx}.xz*stepUV,{dy}.xz*stepUV).{mask};
                {col}+=letter*({vec}3({ink3})-{col});
                {gloss}+=letter*(.576-{gloss});
            }}
        }}""")
    return ''.join(code)

def wing(f,thin):
    # Keep the ladder footprint. No graphic crosses the release frame.
    port=f.view==1
    paint.flank(f)
    def clear(x0,x1,z0,z1):
        xy=(f.pt(x0,z1),f.pt(x1,z0))
        f.draw.rectangle(xy,(0,0,0,0));f.emboss.rectangle(xy,128)
    # The lower casting has a real steel return and an inspection foot.
    # The earlier projected stripe broke into two floating chevrons at
    # the changes of slope, then reappeared across the door jamb.
    clear(-201,175 if not port else 333,-133,68)
    clear(-1155,-161,229,477)
    if port:
        clear(-154,325,75,282)
        f.stroke([(170,147),(277,147)],GOLD,5)
        # The lone gold edge indexes the cable release side.
        for a,d,w in [(78.,232.,.55),(-78.,232.,.55),(1.,188.,.61)]:
            f.box(a,d,33*w,14*w,BONE,cut=.6)
            f.box(a+12.9*w,d,4*w,11*w,HONEY)
        # No cantilevered seam: the sleeve terminates at the molded socket rim.
    # The old pump artwork would otherwise strike across the new casting.
    if not port:
        clear(-981,-154,25,205)
        # The old legend and diagonal transfers crossed the lintel radius.
        # Keep the door ID on the fixed jamb, readable at hand height, and
        # the yellow witness on the slide. No lettering on the moving leaf.
        clear(-108,109,270,311)
    clear(413 if port else 158,1077,-153,337)
    # Forward falcon. The upper seam follows the service cover and never
    # touches the control jet well. Side IDs only on the registration land.
    if not port:
        f.stroke([(194,155),(218,139),(389,139),(412,162)],GOLD,6.5)
        f.studline((208,279),(401,279),44,1.1)
    f.seam([(420,274),(478,274),(532,228)],scale=.8)
    f.docket(482,172,'A-4',.68,True)
    f.box(465,220,21,5.4,GOLD,cut=1.3)
    f.seam([(528,142),(550,163),(563,163),(618,163),(659,188),(682,175)],scale=.68)
    f.box(562,171,10,5.4,GOLD)
    f.docket(597,171,'HOT',.54)
    f.seam([(662,151),(685,128),(715,128),(845,60)],scale=.86)
    f.studline((699,116),(802,63),35,1.)
    f.seam([(696,57),(696,85),(705,94),(732,94),(781,66),(781,49)],scale=.76)
    f.docket(737,69,'JACK',.72)
    f.poly([(167,39),(548,39),(605,26),(738,23),(876,13),(922,9),
            (1106,9),(1106,-131),(167,-131)],SLATE,123)
    f.poly([(201,69),(491,69),(548,55),(650,47),(703,34),(822,25),
            (822,20),(675,33),(527,49),(476,59),(201,59)],SILT)
    for a,b in [(234,81),(411,81),(528,74),(672,54),(836,37),(960,46),(1050,48)]:
        f.seam([(a,b),(a-7,b-11),(a-7,b-34),(a+1,b-48)],scale=.97)
        f.coin(a+2,b-22)
    f.stroke([(203,65),(476,65),(539,51),(670,39),(807,27)],GOLD,5.7)
    f.stroke([(814,26),(829,24)],HONEY,5.7)
    # Pressure/thermal joint. The graphic ends at each real panel rebate.
    f.seam([(-917,224),(-876,254),(-391,254),(-328,267),(-232,267)],scale=.92)
    f.studline((-820,261),(-435,261),51,1.0)
    f.seam([(-1065,232),(-1032,245),(-1000,302),(-990,351)],scale=.86)
    f.seam([(-948,239),(-903,276),(-898,420)],scale=1.02)
    f.docket(-995,261,'HT',.86)
    f.seam([(-403,258),(-373,286),(-373,355)],scale=.85)
    for x,b in [(-270,280),(-520,281),(-717,275),(-833,282)]:
        f.coin(x,b,1.42)
    if not thin:
        f.poly([(-875,277),(-668,277),(-447,320),(-411,365),(-411,412),
                (-502,391),(-550,370),(-847,370),(-875,329)],CLAY)
        f.seam([(-873,276),(-668,276),(-447,319),(-410,364)],scale=1.19)
        f.seam([(-816,279),(-816,311),(-790,332),(-560,332),(-520,313)],scale=.76)
        f.studline((-784,308),(-564,308),43)
        f.stroke([(-420,356),(-448,321),(-510,309)],GOLD,8)
        f.docket(-743,292,'C-14',.88,True)

def spine(f,thin):
    paint.dorsal(f,carrier=True)
    # Remove the retired, much smaller grey deck hatch from the drawing.
    for r in [(-1188,291,-989,-291),(645,317,1106,-317),(-116,113,414,-113),(-894,261,-401,-261),(-950,680,-439,303),(-950,-303,-439,-680),
              (-950,307,-401,258),(-950,-258,-401,-307),
              (-442,415,-401,380),(-442,-380,-401,-415)]:
        xy=[f.pt(*r[:2]),f.pt(*r[2:])]
        f.draw.rectangle(xy,(0,0,0,0));f.emboss.rectangle(xy,128)
    for sign in (-1,1):
        def line(pts,a=.87):
            f.seam([(x,y*sign)for x,y in pts],scale=a)
        # Deck gasket and its replaceable corner castings.
        line([(-430,47),(-430,205),(-464,248),(-796,248),(-822,215),(-822,31)],1.12)
        line([(-795,258),(-788,300),(-740,316),(-567,316),(-507,298)])
        f.studline((-732,229*sign),(-528,229*sign),47,1.37)
        # Clamped outer cover, walk surface lives inboard of the fins.
        v=350 if thin else 406
        line([(-928,329),(-928,578),(-904,611),(-848,642)])
        line([(-455,311),(-418,334),(-418,429),(-537,480),(-833,591)],1.)
        f.studline((-682,(v-13)*sign),(-830,(v-13)*sign),52)
        f.tie(-529,v*sign,9.6)
        f.docket(-557,(v+25)*sign,'HEAT',.76,True)
        f.stroke([(-489,v*sign),(-489,(v+39)*sign)],BRASS,8)
    f.code('K-01',-603,0,78,27,INK)
    f.seam([(-457,-48),(-457,48)],scale=.83)

def atlas(kind,parts):
    """Packed cm projections. Model ids here always address the base tint table."""
    prep=[]
    for j,g in enumerate(parts):
        if j<4:
            indices=np.array([paint.TAGS.index(n) for n in g.slots])
        else:
            # The hatch recess is slate, not a hole in the skin. Keep
            # a low-reflection insulating pad beneath the capped ground leads.
            slot=dict(CHIPS)
            if g.name=='TailLock':slot.update(web=6)
            if g.name=='ShoreSupply':slot.update(web=12)
            indices=np.array([slot[n]for n in g.slots])
        prep.append(np.column_stack([g.xyz[:,::-1].reshape(-1,9),indices[g.mat],np.full(len(g.mat),j+1)]))
    cloud=np.vstack(prep).astype('<f4')
    atlas0=Image.new('RGBA',(4096,4096),IVORY)
    atlas1=Image.new('RGBA',(4096,4096),(128,128,0,0))
    def draw(f):
        f.code=fonts.transfer.__get__(f)
        if f.view==0:spine(f,kind=='tern')
        elif f.view in [1,2]:wing(f,kind=='tern')
        elif f.view==3:
            f.docket(0,34,'K-01',.78)
            for hand in (1,-1):
                f.stroke([(108*hand,16),(108*hand,39),(116*hand,50)],SILT,8)
                f.studline((42*hand,36),(96*hand,36),20,1.13)
        elif f.view==4 and kind=='tern':
            for hand in (-1,1):
                f.stripe(hand*186,46,4,r=1.04)
                # Rear warning moved to the actual compressor land on the shoulder.
        elif f.view==4:paint.tail(f)
        else:paint.belly(f)
    channels,names=survey.scans([r for _,_,r in TILES],True,source=(cloud,paint.TAGS),plan=PLANS)
    for j,ch in enumerate(channels):
        u,v,a=TILES[j];h,w=ch.shape
        assert u+w<=4096 and v+h<=4096
        p,t=paint.panel(ch,j,tiles=TILES,plan=PLANS,illustrate=draw,pressed=kind=="tern")
        # Break up reflections at the grain scale without turning the
        # ivory panels into cloth. Preserve painted edge contrast, gloss and
        # legibility at normal distance. The metal strip remains unfiltered.
        pigment=p[:,:,:3].astype('f')
        low=np.array(Image.fromarray(p[:,:,:3]).filter(paint.ImageFilter.GaussianBlur(1.55)),dtype='f')
        amp=np.max(abs(low-pigment),-1)
        mask=.81*(p[:,:,3]>79)*np.clip((21.-amp)/13.,0.,1.)
        p[:,:,:3]=np.rint(pigment+(low-pigment)*mask[:,:,None]).clip(0,255).astype('u1')
        # Soften only unengraved paint. Under a raking light, an 8-bit
        # height step at the projection's edge must not read as stitches.
        response=p[:,:,3].astype('f')
        clean=np.clip((response-78.)/18.,0.,1.)
        rim=np.max(abs(t[:,:,:2].astype('f')-128.),axis=2)
        keep=clean*np.clip((53.-rim)/36.,0.,1.)
        milled=np.array(Image.fromarray(p[:,:,3]).filter(paint.ImageFilter.GaussianBlur(.93)),dtype='f')
        p[:,:,3]=np.rint(response+(milled-response)*.56*keep).astype('u1')
        t[:,:,:2]=np.rint(128.+(t[:,:,:2].astype('f')-128.)*(1.-.45*keep[:,:,None])).astype('u1')
        atlas0.paste(Image.fromarray(p),(u,v));atlas1.paste(Image.fromarray(t),(u,v))
    if kind=='tern':press_labels(atlas0)
    return atlas0,atlas1
def plates(kind,parts):
    from tempfile import TemporaryDirectory
    if kind!='base':
        images=atlas(kind,[g for i,g in enumerate(parts)if i<4 or i>5])
    else:
        images=paint.print_run()
    folder=OUT/'refinish'/kind
    folder.mkdir(exist_ok=True,parents=True)
    for name,im in zip(('T_Carrier','T_Stamp'),images):
        im.save(folder/(name+'.png'),compress_level=1)
    paint.surfgrain(folder)
    return folder

def bake(k,parts,modelhash):
    folder=OUT/'refinish'/k
    note=folder/'palette.json'
    production=['foundry_type.py','workshell.py','hullpaint.py','shipscan.inl','shipwright.py']
    key=hashlib.sha256((modelhash+''.join(digest(HERE/x)for x in production)).encode()).hexdigest()
    paths=['T_Carrier.png','T_Stamp.png','T_Enamel.png']
    if note.exists():
        ref=json.loads(note.read_bytes())
        if ref['key']==key and all((folder/name).exists()and digest(folder/name)==ref['checksums'][name]for name in paths):
            return folder
    folder=plates(k,parts)
    write(note,js(dict(key=key,checksums={name:digest(folder/name)for name in paths})))
    return folder

def render_bank(models):
    import io,base64,zlib
    # Standard PNG stream, raw data not premultiplied, no implicit gamma.
    # A JS packet makes the stand usable offline when opened from Explorer.
    lib();values={}
    for k,v in models.items():
        geos=list(v)
        raw,manifest=emit(geos)
        row=put('kes-'+k,raw)
        if k!='hardware':
            folder=bake(k,geos,row['digest'])
            row['maps']=[]
            for code in ['Carrier','Stamp','Enamel']:
                p=folder/('T_'+code+'.png')
                data=p.read_bytes()
                sha=hashlib.sha256(data).hexdigest()
                key='varnish-'+sha[:14]
                path=key+'.js'
                if not (SITE/path).exists():
                    write(SITE/path,'window.putAsset('+js(key)+','+js(sha)+','+js(base64.b64encode(data).decode('ascii'))+');')
                row['maps'].append(dict(file=path,digest=sha,key=key))
        values[k]=row
        print(k,len(geos),sum(q[1]for q in manifest),flush=True)
    from fittings import preview
    values['motion']=preview()
    write(SITE/'红隼.html',(HERE/'keelroom.html').read_text('utf8').replace('/* PRESS-INK */',"${legacy?'':"+json.dumps(copy_fit(True))+"}"))
    write(SITE/'loft-bank.js','window.partsReady('+js(values)+');\n')
def model(k):
    from cladding import press_glass,raw_frames
    if k=='base':return raw_frames()
    if k!='tern':raise ValueError(k)
    a,b,*_=press_glass()
    return a+b
if __name__=='__main__':
    from cladding import press_glass,raw_frames
    if set(sys.argv[1:])-{'base','tern'}:raise ValueError(sys.argv)
    a,b,c,before,_,_=press_glass()
    from quarterlight import formed
    render_bank(dict(hardware=c+[before]+formed(),base=raw_frames(),tern=a+b))
