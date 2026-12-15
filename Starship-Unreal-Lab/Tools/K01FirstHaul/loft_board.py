"""Same sensor crop and same exposure across all of the web captures."""
from PIL import Image,ImageDraw,ImageFont
from lookout import CACHE
from pathlib import Path
import sys
def sheet(tag,names,views,filename,window=(78,113,1372,850),w=902):
    h=int(w*(window[3]-window[1])/(window[2]-window[0]))
    pad,gap=21,6
    height=54
    bg=(11,17,20)
    res=Image.new('RGB',(pad*2+len(views)*(w+gap)-gap,2*pad+len(names)*(height+h+gap)-gap),bg)
    d=ImageDraw.Draw(res)
    def font(name,size):return ImageFont.truetype('C:/Windows/Fonts/'+name,size)
    large=font('msyhbd.ttc',28);small=font('msyh.ttc',22)
    for j,(part,txt) in enumerate(names):
        y=pad+j*(height+h+gap)
        d.text((pad,y+4),txt,font=large,fill='#d6e4e5'if j==0 else '#f2ce88')
        for i,(view,name) in enumerate(views):
            x=pad+i*(w+gap)
            d.text((x+w,y+11),name,font=small,fill='#a0b6be',anchor='ra')
            p=CACHE/(tag+'-'+part+'-'+view+'.png')
            with Image.open(p)as a:
                assert a.size==(1536,864)
                res.paste(a.crop(window).resize((w,h),Image.Resampling.LANCZOS),(x,y+height))
    dest=CACHE/filename
    res.save(dest,quality=94,subsampling=0)
    print(dest.name,res.size)
if __name__=='__main__':
    tag=sys.argv[1]
    sheet(tag,[('base','原型  ·  现有上壳'),('tern','A  ·  内收折肩'),('kite','B  ·  双脊机背')],
       [('fore','登船侧　/　同源网页预览'),('aft','尾斜　/　同源网页预览')],tag+'-board.jpg')
