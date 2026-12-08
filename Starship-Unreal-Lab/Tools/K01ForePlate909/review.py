import sys,json
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFoot908 import review as previous
from K01ForeFootCycle905.review import encode_cycle
from PIL import Image
import numpy as np
out=HERE.parents[1]/'Automation/Evidence'/HERE.name
dest=out/'review';previous.dest=dest
if __name__=='__main__':
    entries=[(s,dest/(tag+'.png'),None) for s,tag in [
        ('原底板 · 拆下俯视','old-top'),('梯形底板 · 拆下俯视','new-top'),
        ('原底板 · 装上轴座','old-angle'),('梯形底板 · 装上轴座','new-angle'),
        ('梯形底板 · 同角度去掉轴座','new-angle-alone'),('梯形底板 · 低侧视','new-side')]]
    previous.panel(entries,'clay.jpg',490,302)
    if (out/'result.json').exists():
        res=json.loads((out/'result.json').read_bytes());old=Path(res['before']);new=Path(res['directory'])
        shots=[]
        for title,box,name in [('侧后方 · 着地',(70,491,740,720),'rear-000'),
                               ('船腹斜前 · 着地',None,'cycle-000')]:
            for folder,label in [(old,'改前'),(new,'改后')]:
                shots.append((label+' · '+title,folder/(name+'.png'),box))
        previous.panel(shots,'in-game.jpg',610,318)
        encode_cycle(new,'cycle',dest/'belly-720.mp4')
        compared={}
        for name in ('rear-000','cycle-000','under-050','cycle-050'):
            before=np.asarray(Image.open(old/(name+'.png')).convert('RGB'),dtype=np.int16)
            after=np.asarray(Image.open(new/(name+'.png')).convert('RGB'),dtype=np.int16)
            difference=np.abs(after-before).max(axis=2)
            compared[name]={'pixelsOver8':int((difference>8).sum()),'pixels':int(difference.size)}
        (out/'image-diff.json').write_text(json.dumps(compared,indent=2))
