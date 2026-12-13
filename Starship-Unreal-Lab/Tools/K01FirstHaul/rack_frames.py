"""The same consignment seen by the real loading cameras. No synthetic re-staging."""
from plates import OUT,load,digest,store,pair
import sys

def trace(run):
    path=OUT/'tests'/run
    assert path.resolve().parent==OUT/'tests'
    assert load(path/'end.json')['exit']==0
    points=load(path/'handover.json')
    frames={f['photo']:f for f in load(path/'events.json') if f.get('photo')}
    expected=points['aup']['onForks']
    assert [x['u'] for x in expected]==[4,1,1,1,1] and all(x['good']=='parts' for x in expected)
    for name in ('aup','aback','aturn','adown','anear','alane','aapron','alift','adeck'):
        assert points[name]['onForks']==expected
        event=frames[name]
        assert 0<=event['time']-points[name]['time']<.36
        assert digest(path/(name+'.png'))==event['hash']
    assert points['ain']['slot']==[8,0,0,0,0]
    dest=OUT/'review'/(run+'-cart')
    dest.mkdir(parents=True,exist_ok=True)
    box=(352,177,1199,528)
    q=pair('同一托泵件怎样上船','红隼  /  1080p 隔离客户端实拍 · 作业页连续取样',[
        ((run+'/aup','取货  ·  货叉伸到托盘下方','一侧是循环泵组件，另一侧能看到小箱和绑带。'),
         (run+'/aback','收叉  ·  整托离架','托盘下的双叉缩回，货架上露出三道支承面。'),
         box,[(541,209,991,510)]),
        ((run+'/aturn','原地转向  ·  侧面','左侧大箱占 4 U，右侧是配套管路与备件。'),
         (run+'/adown','放低  ·  准备驶出仓库','四只 1 U 小箱转到前面，大箱仍紧靠在后面。'),
         box,[(672,214,907,503)])],
        '06-泵件取货.jpg',dest)
    store(dest/'sources.json',dict(plates=[q],run=run,units=[item['u'] for item in expected]))
    print(q['name'],q['sha256'])
if __name__=='__main__':trace(sys.argv[1])
