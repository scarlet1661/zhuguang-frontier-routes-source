from pathlib import Path
from PIL import Image
import numpy as np, json
from numpy.lib.stride_tricks import sliding_window_view
here=Path(__file__).resolve().parent;ev=here.parents[1]/'Automation/Evidence'
im=Image.open(ev/'K01NoseJoints884/shipping/after-ba56b19ae82d/1080/haven-glass.png').convert('L')
src=Image.open('C:/Users/A/AppData/Local/Temp/codex-clipboard-90fb5b7b-323d-495d-a1fe-00e233d7ddd6.png').convert('L')
area=(1335,547,1460,670)
a=np.asarray(im.crop(area),np.float32)
results=[]
for ww in range(19,78):
    hh=round(ww*src.height/src.width);t=np.asarray(src.resize((ww,hh),Image.Resampling.LANCZOS),np.float32)
    t=t-t.mean(); windows=sliding_window_view(a,(hh,ww))
    prod=np.einsum('ijkl,kl->ij',windows,t)
    var=windows.var(axis=(2,3))*t.size
    corr=prod/np.sqrt(np.maximum(1,var)*(t*t).sum())
    y,x=np.unravel_index(corr.argmax(),corr.shape)
    results.append((float(corr[y,x]),[int(area[0]+x),int(area[1]+y),ww,hh]))
score,box=max(results)
print(src.size,score,box)
out=ev/here.name;out.mkdir(parents=True,exist_ok=True)
(out/'location.json').write_text(json.dumps(dict(score=score,xywh=box),indent=2))

