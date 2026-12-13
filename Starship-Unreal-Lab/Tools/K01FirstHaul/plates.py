"""Lay out matched real-client backbuffers for inspection. Never overwrite source frames."""
from isolate import OUT,load,store,digest
from PIL import Image,ImageDraw,ImageFont
import os,sys
from pathlib import Path
from tempfile import TemporaryDirectory

CLOUD='首趟货运'
W=792
GAP=16
INK='#edf3ee'
DIM='#acc1c5'
AMBER='#ffbc5b'
PALE='#78ded3'
DARK='#0f191e'
def font(n,strong=False):
    return ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/('msyhbd.ttc' if strong else 'msyh.ttc')),n)
def pair(title,tag,cards,filename,folder,numbered=False):
    height=82
    for a in cards:
        crop=a[2]
        height+=round(W*(crop[3]-crop[1])/(crop[2]-crop[0]))+105
    paper=Image.new('RGB',(W*2+GAP*3,height),DARK)
    pen=ImageDraw.Draw(paper)
    pen.text((GAP,15),title,font=font(31,True),fill=INK)
    pen.text((paper.width-GAP,38),tag,font=font(20),fill=DIM,anchor='rm')
    pen.line((GAP,65,paper.width-GAP,65),fill='#3b545d',width=1)
    def note(x,y,msg,size,ink):
        f=font(size,size>20)
        while pen.textlength(msg,font=f)>W-3 and size>18:
            size-=1;f=font(size)
        if pen.textlength(msg,font=f)>W-3:raise ValueError(msg)
        pen.text((x,y),msg,font=f,fill=ink)
    y=80
    report=[]
    k=0
    for left,right,crop,boxes in cards:
        shot_h=round(W*(crop[3]-crop[1])/(crop[2]-crop[0]))
        for col,(where,info,caption) in enumerate((left,right)):
            path=(OUT/'tests'/(where+'.png')).resolve()
            assert path.parent.parent==OUT/'tests'
            img=Image.open(path).convert('RGB')
            assert img.size==(1920,1080)
            ink=PALE if col else AMBER
            x=GAP+col*(GAP+W)
            pen.rounded_rectangle((x,y+4,x+7,y+26),radius=3,fill=ink)
            note(x+17,y-1,info,22,ink)
            image_y=y+40
            paper.paste(img.crop(crop).resize((W,shot_h),Image.Resampling.LANCZOS),(x,image_y))
            for ix,box in enumerate(boxes,1):
                l,t,r,b=box
                assert crop[0]<=l<r<=crop[2] and crop[1]<=t<b<=crop[3]
                q=[x+round((l-crop[0])*W/(crop[2]-crop[0])),image_y+round((t-crop[1])*shot_h/(crop[3]-crop[1])),
                   x+round((r-crop[0])*W/(crop[2]-crop[0])),image_y+round((b-crop[1])*shot_h/(crop[3]-crop[1]))]
                pen.rectangle((q[0]-1,q[1]-1,q[2]+1,q[3]+1),outline='#0b1418',width=4)
                pen.rectangle(q,outline=ink,width=2)
                if numbered:
                    # Key the same two details on both halves. Keep the number
                    # outside the comparison wherever the crop permits it.
                    left0=q[0]-26 if q[0]-x>=27 else q[0]
                    top0=max(image_y+1,min(q[1],image_y+shot_h-25))
                    pen.rounded_rectangle([left0,top0,left0+24,top0+23],radius=4,fill=ink)
                    pen.text((left0+12,top0+10),str(k+ix),font=font(16,True),fill=DARK,anchor='mm')
            note(x,image_y+shot_h+10,caption,21,INK)
            report.append(dict(frame=where,sha256=digest(path),crop=crop,rectangles=boxes,caption=caption))
        k+=len(boxes)
        y+=shot_h+105
    dst=folder/filename
    paper.save(dst,quality=96,subsampling=0,optimize=True)
    return dict(name=filename,sha256=digest(dst),source=report)
def results(port,market,folder):
    before=market+'/before-works';after=market+'/after-works'
    results=[]
    for r in [port,market,'through9','labels31','cradle34','brow34']:
        d=OUT/'tests'/r
        assert d.resolve().parent==OUT/'tests'
        assert load(d/'end.json')['exit']==0 and not load(d/'end.json')['exception']
    assert load(OUT/'tests'/port/'start.json')['programme']==load(OUT/'tests'/market/'start.json')['programme']
    results.append(pair('从驾驶座辨认目的地','红隼   /   1080p 隔离客户端实拍 · 同视角裁切',[
        (('through9/launch54','远望站  ·  改前  297 米','泊位上方缺少远望站的识别特征，弧廊只见白壳。'),
         (port+'/launch56','远望站  ·  改后  约 300 米','三面天线落在横梁上，阵列和舱段各有照明。'),
         (50,147,1390,797),[(325,314,768,541),(807,251,1119,421)]),
        (('brow34/launch50','麦穗站  ·  改前  约 305 米','透光顶下是一面灰墙，弧廊没有接上斜向通道。'),
         (market+'/launch50','麦穗站  ·  改后  约 305 米','侧窗沿弧廊接回通道，从屋顶下能看见种植架。'),
         (270,272,1250,747),[(337,378,754,529)]),
    ],'01-驾驶座进近.jpg',folder))
    results.append(pair('一间温室的变化','同一新档   /   1080p 隔离客户端实拍 · 同视角局部放大',[
        ((before,'初访  ·  距泊位约 295 米','近侧三层种植架背后只有暗光，左边邻室仍在生产。'),
         (after,'回访  ·  距泊位约 296 米','三号温室重新亮起，旁边的窗口、栈桥和弧廊保持原样。'),
         (331,351,800,552),[(649,452,716,497)]),
        ((market+'/waiting-glass','初次停靠  ·  交货前','对面泊位门标出哪间温室还缺泵件。'),
         (market+'/revisit','异港停靠后回访','同一块门牌现在显示三号温室已经复产。'),
         (480,263,1440,669),[(970,319,1346,480)])
    ],'02-三号温室.jpg',folder))
    results.append(pair('从仓库到货舱','红隼   /   1080p 隔离客户端实拍 · 作业屏同机位裁切',[
        (('labels31/pick-38','仓库转向  ·  改前','箱架后面只有墙面，车头与地面容易看成一块。'),
         ('cradle34/pick-38','仓库转向  ·  改后','侧墙的防撞梁沿货位排列，托架两端有护角和反光片。'),
         (353,182,1191,535),[(454,189,1096,404)]),
        (('labels31/pick-210','对正货位  ·  改前','空车回正时，正面看不清托板下的机构。'),
         ('cradle34/pick-210','对正货位  ·  改后','从前梁能辨认托臂和车轮所在的位置。'),
         (462,232,1062,484),[(698,324,855,412)])
    ],'03-搬运车和库位.jpg',folder))
    return results
def ledger(port,baseline,folder):
    if load(OUT/'tests'/baseline/'start.json')['programme']!=load(OUT/'original-fixture/inputs.json')['gameSourceHash']:
        raise ValueError("Use the unmodified first-haul programme")
    for label in (baseline,port):
        base=OUT/'tests'/label
        assert base.resolve().parent==OUT/'tests'
        end=load(base/'end.json')
        assert end['exit']==0 and not end['exception']
        events=load(base/'events.json')
        samples=load(base/'samples.json')
        for frame,pending in [('jobs',0),('paid',12)]:
            e,=[item for item in events if item.get('photo')==frame]
            assert e['hash']==digest(base/(frame+'.png'))
            scene=min(samples,key=lambda x:abs(x['time']-e['time']))
            assert scene['pending']==pending
    return [pair('坐在船里，能看懂这笔生意吗？','红隼   /   1080p 隔离客户端实拍 · 同界面裁切',[
        ((baseline+'/jobs','改前  ·  首次查看本港委托','航线预选了补给，打开委托却选中了精密仪器。'),
         (port+'/jobs','改后  ·  首次查看本港委托','焦点回到补给单，右侧可核对收货人、余舱和净收入。'),
         (317,91,1900,767),[(1229,118,1887,693)]),
        ((baseline+'/paid','改前  ·  刚交货，船上还有 12 U','运费到账只提示一次，作业页只画货位。'),
         (port+'/paid','改后  ·  刚交货，船上还有 12 U','能看到转运现场，已入账的运费和待取的货分开列。'),
         (317,94,1900,827),[(355,167,1194,550),(1232,123,1884,388)])
    ],'04-从接单到入账.jpg',folder)]
if __name__=='__main__':
    port,market=sys.argv[1:3]
    dst=OUT/'review'/(port+'-ledger' if market=='--ledger' else port)
    dst.parent.mkdir(exist_ok=True)
    assert not dst.exists() and dst.resolve().parent==OUT/'review'
    with TemporaryDirectory(dir=dst.parent) as temp:
        art=Path(temp)/'cards'
        art.mkdir()
        q=ledger(port,sys.argv[3],art) if market=='--ledger' else results(port,market,art)
        store(art/'sources.json',dict(provenance='offscreen-client-1080',plates=q))
        art.rename(dst)
    print(dst)
