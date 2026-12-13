"""Use real frame hashes and the ship, not elapsed time alone, to pair the views."""
from plates import OUT,load,store,digest,pair as layout
def pair(*args):
    return layout(*args,numbered=True)
import sys

def matches(run, name):
    root=OUT/'tests'/run
    assert root.resolve().parent==OUT/'tests' and load(root/'end.json')['exit']==0
    p,=[v for v in load(root/'events.json') if v.get('photo')==name]
    assert p['hash']==digest(root/(name+'.png'))
    body=min(load(root/'samples.json'),key=lambda s:abs(p['time']-s['time']))
    assert abs(body['time']-p['time'])<.16
    eye=body['scene']
    assert body['sit'] and not body['outside'] and body['at'][:2]==[725,0]
    return dict(run=run,photo=name,distance=round(eye['inBay'][0]*.01,2),
                heading=round(body['heading'],2),yaw=body['yaw'],pitch=body['pitch'],
                raw=p['hash'],position=body['at'])
def compare(port,market):
    assert load(OUT/'tests'/port/'start.json')['programme']==load(OUT/'tests'/market/'start.json')['programme']
    folder=OUT/'review'/(port+'-final')
    assert folder.resolve().parent==OUT/'review'
    folder.mkdir(exist_ok=True)
    reports=[];measurements=[]
    def same(a,b,range_diff=0.04,turn_diff=5):
        l=matches(*a);r=matches(*b)
        assert l['position']==r['position'] and max(abs(l[k]-r[k]) for k in ('pitch','yaw'))<1.e-4,(l,r)
        assert abs(l['distance']-r['distance'])<=max(.1,range_diff*max(l['distance'],r['distance'])),(l,r)
        assert abs((r['heading']-l['heading']+180.)%360.-180.)<turn_diff,(l,r)
        measurements.append([l,r])
        return l['distance'],r['distance']
    same((market,'before-works-near'),(market,'after-works-near'),.007)
    same((market,'waiting-glass'),(market,'revisit'))
    reports.append(pair('一批泵件送到之后','麦穗站    /    同一存档 · 1080p 隔离客户端实拍',[
        ((market+'/before-works-near','初访  ·  约 255 米','三号温室的透光顶和右侧种植架都暗着，邻室还亮着。'),
         (market+'/after-works-near','回访  ·  约 255 米','同一座温室重新亮起，能从右侧窗里看见三层种植架。'),
         (283,290,923,588),[(501,367,680,397),(595,436,697,495)]),
        ((market+'/waiting-glass','初次停靠  ·  交付前','靠上泊位，门牌上写着三号温室还在等泵件。'),
         (market+'/revisit','停靠另一座港口后回访','再次靠港，门牌确认复产，合作社有了首批可运的收成。'),
         (480,263,1440,669),[(970,319,1346,480)])
    ],'07-复产回访.jpg',folder))
    d1,d2=same(('market47','launch46'),(market,'launch46'),.08)
    d3,d4=same(('market47','launch48'),(market,'launch48'),.05)
    reports.append(pair('麦穗站的集装箱堆场','红隼    /    1080p 隔离客户端实拍 · 驾驶座左侧局部',[
        (('market47/launch46',f'改前  ·  约 {round(d1)} 米','两座种植筒之间，起重臂和箱垛看起来像悬在空中。'),
         (market+'/launch46',f'改后  ·  约 {round(d2)} 米','从起重臂下的承座能一路看到堆场边梁和主轴上的连接点。'),
         (300,304,927,664),[(469,461,697,612)]),
        (('market47/launch48',f'改前  ·  约 {round(d3)} 米','近处只有明暗相间的方块，很难分清箱门和货架。'),
         (market+'/launch48',f'改后  ·  约 {round(d4)} 米','逐层收住箱垛，箱门、底梁和通往主轴的支架都能分开看。'),
         (0,378,708,716),[(2,466,305,698),(317,511,415,641)])
    ],'08-堆场与进港.jpg',folder))
    d1,d2=same(('through9','launch54'),(port,'launch56'))
    d3,d4=same(('through9','berth3'),(port,'berth3'),.065,9.)
    reports.append(pair('从找到远望站到调头入泊','红隼    /    1080p 隔离客户端实拍 · 同一驾驶座',[
        (('through9/launch54',f'改前  ·  约 {round(d1)} 米','站门和弧廊几乎是仅有的轮廓，很难辨认这座站的用途。'),
         (port+'/launch56',f'改后  ·  约 {round(d2)} 米','天线阵列落在站门上方的支架上，能看清左侧舱段的层次。'),
         (84,156,1428,795),[(323,320,762,555),(793,232,1121,419)]),
        (('through9/berth3',f'改前  ·  约 {round(d3)} 米','转向时大半个风挡是黑的，难判断船是否还在动。'),
         (port+'/berth3',f'改后  ·  约 {round(d4)} 米','灯座和横梁依次掠过窗框，仪表同时给出转向和剩余角度。'),
         (0,202,1920,1076),[(185,326,1562,738),(536,927,857,1031)])
    ],'09-远望进港.jpg',folder))
    store(folder/'sources.json',dict(plates=reports,camera=measurements))
    print([r['name'] for r in reports])
    print([(a['distance'],b['distance']) for a,b in measurements])
if __name__=='__main__':compare(*sys.argv[1:])
