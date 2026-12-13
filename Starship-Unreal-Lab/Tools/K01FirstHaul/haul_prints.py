"""Caption actual client backbuffers. Refuse stale photos and mismatched viewpoints."""
from plates import OUT,load,store,digest,pair
from pathlib import Path
from functools import lru_cache
import math,sys
FRAME=(0,0,1920,1080)
EYES=(0,32,1920,864)

@lru_cache(maxsize=4)
def read(run):
    folder=OUT/'tests'/run
    assert folder.resolve().parent==OUT/'tests'
    start=load(folder/'start.json')
    finish=load(folder/'end.json')
    assert not start['screenCaptured'] and not start['osInput']
    assert finish['exit']==0 and not finish['exception'] and finish['normalWindowChecks']>0
    args=start['args']
    assert '-ResX=1920' in args and '-ResY=1080' in args and '-WayfarerDesktopProfile' in args
    return start,[a for a in load(folder/'events.json') if a.get('photo')],load(folder/'samples.json')

def pose(run,key):
    start,events,raw=read(run)
    event,=[a for a in events if a['photo']==key]
    assert event['hash']==digest(OUT/'tests'/run/(key+'.png'))
    epoch=event['time']
    s=min(raw,key=lambda x:abs(x['time']-epoch))
    assert abs(s['time']-epoch)<.18,(run,key,epoch,s['time'])
    cam=s['scene']
    assert not s['outside']
    return dict(run=run,key=key,sha256=event['hash'],seconds=epoch,deltaMs=round((s['time']-epoch)*1e3,1),
                eye=cam.get('eye',s['at']),heading=s['heading'],head=[s['yaw']%360,s['pitch']],
                sitting=s['sit'],dock=s['dock'],speed=s['speed'],cargo=s['slot'],credits=s['credits'],
                metres=round(math.hypot(*cam.get('inBay',[0,0,0]))*.01,2))

def delta(u,v):
    return abs((u-v+180)%360-180)

def matched(before,after,card,eye=0.1,changeCourse=False,gap=0.2,angular=1.5):
    a,b=pose(*before),pose(*after)
    assert a['sitting']==b['sitting'] and math.dist(a['eye'],b['eye'])<=eye,(a,b)
    assert max(delta(n,m) for n,m in zip(a['head'],b['head']))<.015,(a,b)
    assert abs(a['metres']-b['metres'])<=gap,(a,b)
    if not changeCourse:assert delta(a['heading'],b['heading'])<=angular,(a,b)
    card.append(dict(left=a,right=b,changedApproach=changeCourse))

def plates(out,title,context,rows,name):
    return pair(title,context,rows,name+'.jpg',out,numbered=True)
def instrumented_reference(cal,release):
    # The 76-degree lab records timings. Replay that *exact* transformation
    # on the normal FOV observer before comparing all 488 paths, byte for byte.
    from assemble import frame_measurements,patch
    import switch_cost,hashlib
    names=['WayfarerCharacter.cpp','WayfarerClientHUD.cpp','WayfarerGameRuntime.cpp']
    paths=release['inputs']
    assert len(paths)==488 and paths.keys()==cal['inputs'].keys()
    assert cal['playerInputs'].keys()==release['playerInputs'].keys()
    assert [Path(k).name for k,h in release['playerInputs'].items() if cal['playerInputs'][k]!=h]==names[:1]
    codes={}
    byname={}
    for name in names:
        k,=[k for k in paths if k.endswith('/'+name)]
        byname[name]=k
        for spec in [cal,release]:
            base=OUT/(spec['version']+'-fixture')/'selection'/name
            assert digest(base)==spec['inputs'][k]
        codes[name]=base.read_text('utf-8-sig')
    get,put=codes.__getitem__,codes.__setitem__
    hud=switch_cost.monitor(get,put,get(names[1]),patch)
    hud=switch_cost.admission(get,put,hud,patch)
    put(names[1],frame_measurements(hud))
    reference=dict(paths)
    for name in names[1:]:
        k=byname[name]
        reference[k]=hashlib.sha256(codes[name].encode('utf8')).hexdigest()
        assert reference[k]==cal['inputs'][k],name
    return reference

def optics(out,number="122"):
    assert number in ("122","123")
    # Capture binary only, at 76 degrees. Do not pass these as the default 96-degree lens.
    base='passage64'
    rhs='level'+number
    cal=load(OUT/('meter'+number+'-fixture')/'inputs.json')
    release=load(OUT/('crossing'+number+'-fixture')/'inputs.json')
    assert cal['gameSourceHash']==read(rhs)[0]['programme']
    assert cal['district']==release['district']
    reference=instrumented_reference(cal,release) if number=='123' else release['inputs']
    changes=[Path(k).name for k,h in reference.items() if cal['inputs'][k]!=h]
    assert changes==['WayfarerCharacter.cpp'],changes
    assert read(base)[0]['args'][2:]==read(rhs)[0]['args'][2:]
    card=[]
    def pic(a,b,ta,tb,ca,cb,boxes,gap=.2,change=False):
        matched((base,a),(rhs,b),card,gap=gap,changeCourse=change)
        return ((base+'/'+a,'改前   ·   '+ta,ca),(rhs+'/'+b,'改后   ·   '+tb,cb),FRAME,boxes)
    caption='隔离实拍   /   原眼点 76° · 右图从默认俯角抬头 8°'
    first=plates(out,'从启明港出发',caption,[
        pic('seat','horizon','初次入座','同一泊位',
            '正前方只有门板和港名，坐在船里看不到外侧泊区。','隔着门窗就能望见对面泊区，出港方向和运动空间连在一起。',
            [(477,206,1441,622)]),
        pic('launch4-5','level5','离开泊位约 32 米','离开泊位约 34 米',
            '导轨伸进黑场，前方缺少能辨别速度的东西。','前景有检修廊，桥下可以看见对岸泊区和更远的天体。',
            [(152,127,1510,642)],4)
    ],'01-启明港出发')
    second=plates(out,'抵近远望站',caption,[
        pic('launch52','range746','约 750 米','约 750 米',
            '直对库门，光伏板与库顶天线之间只剩黑场。','在进港弯道侧望环廊，货运泊位位于两侧阵列之间。',
            [(399,112,1303,639)],27,True),
        pic('launch56','range296','约 296 米','约 296 米',
            '光伏板与机库挤在同一层，眼前缺少参照物。','接收天线在左，右侧是货廊，两列引导灯指向货运泊位。',
            [(649,233,1265,713)],6)
    ],'02-远望站进近')
    third=plates(out,'从对准闸口到完成靠泊',caption,[
        pic('launch58','range232','约 233 米','约 233 米',
            '库门和附属结构停在舷窗正中，门内外不易分辨。','门口的对灯、上方的跨桥和深处的泊位分出三层。',
            [(412,162,1453,693)],6),
        pic('aligned','aligned','停靠远望站','停靠远望站',
            '停稳后又是一扇和出发港相似的铁门。','隔着闸窗仍能看见接收阵列和上方的廊桥。',
            [(484,211,1426,645)])
    ],'03-进港与停泊')
    store(out/'optics.json',dict(camera=card,width=1920,height=1080,FOV=76,
        old=read(base)[0]['programme'],lens=cal['gameSourceHash'],defaultFOV=96,changes=changes,plates=[first,second,third]))
    print([[(x['left']['key'],x['left']['metres']),(x['right']['key'],x['right']['metres'])] for x in card])

def main():
    target=OUT/'review'/'red-kestrel'
    target.mkdir(exist_ok=True)
    assert target.resolve().parent==OUT/'review'
    if sys.argv[1]=='optics':optics(target,*sys.argv[2:])
    elif sys.argv[1]=='lights':signals(target,sys.argv[2])
    elif sys.argv[1]=='cabin':cabin(target,sys.argv[2])
    else:field(target,*sys.argv[1:])

def cabin(out,film):
    previous='passage64'
    assert read(previous)[0]['args'][2:]==read(film)[0]['args'][2:]
    card=[]
    def both(key,title,before,after,box):
        matched((previous,key),(film,key),card,eye=4.)
        for k in ('cargo','credits','dock','sitting'):
            assert card[-1]['left'][k]==card[-1]['right'][k],(key,k)
        assert not card[-1]['right']['sitting']
        return ((previous+'/'+key,'改前   ·   '+title,before),(film+'/'+key,'改后   ·   '+title,after),FRAME,[box])
    living=plates(out,'红隼上的早班','隔离客户端实拍    /    新档站姿 · 同机位 76°',[
        both('start','初入红隼',
            '前舱在左边，右侧是空挂架和一整片浅色墙板。','工作服挂在门旁，桌前的画和餐具从走道上就能看见。',
            (1106,176,1801,970)),
        both('table','坐席旁的壁屏',
            '桌上有热饭和终端，壁屏以两行站名为主。','壁屏显示出发港、当班目的地和货舱余量，旁边夹了照片。',
            (905,46,1832,592)),
    ],'04-红隼的早班')
    loading=plates(out,'同一单货的两个货位','隔离客户端实拍    /    货舱站姿 · 同朝向 76°',[
        both('bay-one','第一托 · 8 U',
            '箱笼和货位之间是一整面光板，底边缺少固定结构。','看蓝色箱笼下方的承托和相邻空位的压条。第一托占满一格。',
            (195,98,1286,889)),
        both('bay-two','第二托 · 4 U',
            '矮箱边上只有一条直线，边缘和轨面难分开。','第二次只进半托，矮箱旁仍能看到护边和落座位置。',
            (538,237,1602,884))
    ],'05-两个货位')
    store(out/'cabins.json',dict(camera=card,plates=[living,loading],FOV=76))
    print([(a["right"]["key"],round(math.dist(a['left']['eye'],a['right']['eye']),2)) for a in card])

def signals(out,film):
    before='passage120'
    card=[]
    def both(frame,area,left,right,box):
        matched((before,frame),(film,frame),card,gap=6,angular=1.8)
        a,b=card[-1]['left'],card[-1]['right']
        assert a['cargo']==b['cargo']==[8,4,0,0,0]
        assert all(abs(x['head'][1]+8.)<.00001 and delta(x['head'][0],0.)<.00001 for x in (a,b))
        return ((before+'/'+frame,'改前   ·   距港约 %.0f 米'%a['metres'],left),
                (film+'/'+frame,'改后   ·   距港约 %.0f 米'%b['metres'],right),area,[box])
    report=plates(out,'在远望站找泊位','隔离客户端实拍   /   默认坐姿 96° · 下排同步取景放大',[
        both('launch58',FRAME,'桥下有多处亮窗和暗洞，难辨哪处通向货运泊位。',
             '两列青色航标收向同色门框，门内能看见泊位。',(682,254,1222,572)),
        both('launch61',(348,112,1572,736),'导轨近处的工作灯和周围建筑相似。','灯腔沿立柱向上折进门角，通行范围在明处。',(661,292,1267,605))
    ],'06-货运泊位')
    store(out/'marks.json',dict(camera=card,FOV=96,plates=[report]))

def field(out,farm):
    """The same windows in a single campaign. No lighting or trajectory commands."""
    from PIL import Image
    import numpy as np
    root=OUT/'tests'/farm
    start,events,raw=read(farm)
    end=load(root/'end.json')
    assert not start['existing'] and not end['skipped']
    index=load(root/'order.json')
    def record(tag):
        item=index[tag]
        s=load(root/('state-%03d.json'%item['id']))
        assert s['frame']==item['frame']
        e=s['data']['economy']
        u=e['frontier']
        assert u['player_units']==u['delivered']
        return dict(cycle=e['market']['cycle'],phase=u['phase'],delivered=u['player_units'],
            food=e['stocks']['meadow']['food'],port=s['dock'],credit=s['credits'])
    timeline={}
    for tag,cycle,phase,amount,food,dock,cr in [
            ('first-waiting-glass',1,'shortage',0,2,'meadow',0),
            ('first-paid',1,'restoring',8,2,'meadow',1030),
            ('first-installing',1,'restoring',8,2,'meadow',1030),
            ('first-other-port',2,'recovered',8,10,'haven',1030),
            ('first-revisit',3,'recovered',8,18,'meadow',1030),
            ('first-harvest-reserved',3,'recovered',8,10,'meadow',1030),
            ('after-crop',4,'recovered',8,18,'haven',1940)]:
        fact=timeline[tag]=record(tag)
        assert tuple(fact.values())==(cycle,phase,amount,food,dock,cr),fact
    control=load(root/'market-controls.json')
    assert not control['sameDock'] and control['afterSame']['phase']=='restoring'
    assert control['afterSame']['cycle']==1 and control['afterSame']['externalUnits']==0
    assert control['afterSame']['foodStock']==2 and '库存不足' in control['oneShort']
    # Choose by camera difference only, without looking at the colour data.
    card=[]
    def error(angle):
        return delta(pose(farm,angle)['heading'],pose(farm,'return-'+angle)['heading'])
    at=min(('turn86','turn92'),key=error)
    matched((farm,at),(farm,'return-'+at),card,gap=.6)
    matched((farm,'waiting-glass'),(farm,'revisit'),card)
    for i in card:
        for side in i.values():
            if type(side)==dict:
                assert abs(side['head'][1]+8.)<.001 and side['sitting']
    # Active crop rows skew green-yellow. The near pressurised compartment
    # and the opposite control bay are independently visible at standstill.
    def fraction(path,box):
        with Image.open(root/(path+'.png')) as f:
            rgb=np.asarray(f.convert('RGB').crop(box),dtype=np.int16)
        r,g,b=rgb.transpose(2,0,1)
        return round(float(((g-b>19)&(g>105)&(g-r>3)).mean()),5)
    pairs={}
    for name,a,b,rect in [
            ('glazedThird',at,'return-'+at,(848,204,1140,337)),
            ('leftControl','waiting-glass','revisit',(70,226,251,570)),
            ('rightRows','waiting-glass','revisit',(1601,235,1863,608))]:
        pairs[name]=[fraction(a,rect),fraction(b,rect)]
    x,y=pairs['glazedThird']
    assert y>x*2. and y-x>.022,pairs
    x,y=pairs['leftControl']
    assert x>.25 and abs(x-y)<.015,pairs
    x,y=pairs['rightRows']
    assert x<.02 and y>.14,pairs
    title='回到三号温室'
    yaw=error(at)
    label='隔离实拍    /    同档 · 96° 驾驶座 · 调头方位相差 %.1f°'%yaw
    report=plates(out,title,label,[
        ((farm+'/'+at,'初到   ·   泵件在船上','隔壁种植架有光，中段温室仍封着深色遮板。'),
         (farm+'/return-'+at,'回访   ·   泵件已安装','中段透出一排排种植床，窗外位置和相邻温室一致。'),
         FRAME,[(604,94,1284,428)]),
        ((farm+'/waiting-glass','初到   ·   等待泵件','闸窗下方写着「等待泵件」，右边货架没有作物。'),
         (farm+'/revisit','回访   ·   已复产','窗下的状态已更新，右舷亮起育苗灯，左舷照常运转。'),
         FRAME,[(946,382,1219,481),(1490,177,1843,596)])
    ],'07-三号温室')
    store(out/'harvest.json',dict(camera=card,gameSource=start['programme'],FOV=96,
        greenFractions=pairs,phases=timeline,sameDockControl=control['afterSame'],plates=[report]))
    print(at,yaw,pairs)
if __name__=='__main__':main()
