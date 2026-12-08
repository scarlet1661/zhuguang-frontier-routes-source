import sys,json
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01ForeFoot908 import review as base
out=here.parents[1]/'Automation/Evidence'/here.name
dest=out/'review';base.dest=dest

def main():
    base.panel([(label,dest/(k+'-'+angle+'.png'),None)
                for angle,view in [('side','低侧视'),('oblique','斜上方')]
                for k,label in [('old','改前 · '+view),('after','改后 · '+view)]],
               'clay-pair.jpg',530,279)
    r=json.loads((out/'result.json').read_bytes())
    before,after=Path(r['before']),Path(r['directory'])
    # Native 720p pixels in the first row. Use a separate tight crop for the
    # second row so both the lug root and the disappearing pointed tail are visible.
    a=Image.open(before/'rear-000.png').convert('RGB')
    b=Image.open(after/'rear-000.png').convert('RGB')
    board=Image.new('RGB',(1152,476),'#172024')
    pen=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    for column,(im,heading,detail) in enumerate([(a,'MAIN909 · 改前','旧侧板伸到脚掌后半段'),
                                                (b,'MAIN910 · 改后','短耳座收进底板上沿')]):
        x=column*576
        pen.text((x+8,4),heading,font=font,fill='#F2F2EF')
        board.paste(im.crop((113,478,689,707)),(x,39))
        pen.text((x+8,280),detail,font=font,fill='#F2F2EF')
        board.paste(im.crop((280,560,640,660)).resize((576,160),Image.Resampling.LANCZOS),(x,315))
    board.save(dest/'rear-compare.jpg',quality=96,subsampling=0)

if __name__=='__main__':main()
