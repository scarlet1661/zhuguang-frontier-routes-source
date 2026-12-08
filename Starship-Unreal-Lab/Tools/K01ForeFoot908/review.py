"""Compare original Shipping frames on the same clock and make an untextured contact sheet."""
import io,json,subprocess,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFootViews906.review import LABELS,render_views
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
dest=OUT/'review'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
def panel(entries,path,width,height):
    cols=2;rows=(len(entries)+1)//2
    board=Image.new('RGB',(width*cols,(height+37)*rows),'#182024')
    draw=ImageDraw.Draw(board)
    for i,(name,p,box) in enumerate(entries):
        x=i%cols*width;y=i//cols*(height+37)
        with Image.open(p) as src:
            im=(src.crop(box) if box else src).convert('RGB')
            ratio=min(width/im.width,height/im.height)
            im=im.resize((round(im.width*ratio),round(im.height*ratio)),Image.Resampling.LANCZOS)
            board.paste(im,(x+(width-im.width)//2,y+36+(height-im.height)//2))
        draw.text((x+9,y+3),name,font=font,fill='white')
    board.save(dest/path,quality=94,subsampling=0)

def clay():
    panel([(label,dest/('clay-'+key+'.png'),None) for label,key in [
        ('正前斜视 · 整组','front'),('另一侧 · 双支柱','side'),
        ('去掉支柱 · 前掌、承力筋与导轨','sole'),('单独看内门 · 内侧压筋','door')]],'clay.jpg',520,390)

def main():
    data=json.loads((OUT/'result.json').read_bytes())
    old,new=map(Path,(data['before'],data['directory']))
    rows=[]
    for label,file,box in [
        ('主支柱上端','front-000',(450,312,720,507)),
        ('脚掌侧面','rear-000',(70,461,740,720)),
        ('舱门合拢','under-050',(235,0,1015,685))]:
        for name,folder in [('原来',old),('本轮',new)]:rows.append((name+' · '+label,folder/(file+'.png'),box))
    panel(rows,'details.jpg',510,290)
    render_views({k:new for k in LABELS},dest,set(LABELS))
    slow=[];board=Image.new('RGB',(1280,398),'#182024')
    d=ImageDraw.Draw(board)
    for x,title in [(10,'原来 · 双门同步'),(650,'本轮 · 错时启闭')]:d.text((x,1),title,font=font,fill='white')
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','image2pipe','-framerate','35','-c:v','mjpeg','-i','-',
         '-an','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(dest/'doors-comparison.mp4')]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        for i in range(101):
            for j,folder in enumerate((old,new)):
                with Image.open(folder/f'under-{i:03}.png') as im:board.paste(im.resize((640,360),Image.Resampling.LANCZOS),(j*640,36))
            jpg=io.BytesIO();board.save(jpg,format='JPEG',quality=92)
            for _ in range(20 if i in (0,50,100) else 1):enc.stdin.write(jpg.getvalue())
            if i%2==0:slow.append(board.resize((920,286),Image.Resampling.LANCZOS))
        enc.stdin.close()
        if enc.wait():raise RuntimeError('Comparison encode failed')
    times=[105]*51;times[0]=times[25]=times[-1]=750
    slow[0].save(dest/'doors-slow.gif',save_all=True,append_images=slow[1:],loop=0,duration=times,disposal=1)
if __name__=='__main__':
    clay()
    if '--clay' not in sys.argv:main()
