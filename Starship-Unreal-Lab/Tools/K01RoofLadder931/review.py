from pathlib import Path
import json,subprocess
from PIL import Image,ImageDraw,ImageFont
import client as c

def read_frame(path,crop=None):
    with Image.open(path) as im:
        image=im.convert('RGB')
        return image.crop(crop) if crop else image

def movie(folder,out,key,fps,vfilter):
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate',str(fps),'-i',str(folder/(key+'-%03d.png')),'-vf',vfilter+',setsar=1','-vcodec','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True)

def main():
    record=c.game.read(c.OUT/'result.json')
    folder=Path(record['directory'])
    old=Path(c.game.read(c.BASE/'result.json')['directory'])
    out=c.OUT/'review';out.mkdir(exist_ok=True)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
    crop=(513,197,1537,773)
    board=Image.new('RGB',(1360,848),'#182126');draw=ImageDraw.Draw(board)
    for j,(src,caption) in enumerate([(old/'service-000.png','改前 · 上置检修口收拢'),(folder/'roof-000.png','改后 · 低位检修口关闭'),
                                      (old/'service-081.png','改前 · 站板与检修口展开'),(folder/'roof-027.png','改后 · 通顶舷梯与低位检修口展开')]):
        x,y=j%2*680,j//2*424;draw.text((x+9,y+5),caption,font=font,fill='#f2f3ec')
        board.paste(read_frame(src,crop).resize((680,383),Image.Resampling.LANCZOS),(x,y+38))
    board.save(out/'same-camera.jpg',quality=94,subsampling=0)
    for name in ['top','pocket','hands','climb-036']:
        read_frame(folder/(name+'.png')).resize((960,540),Image.Resampling.LANCZOS).save(out/(name+'.jpg'),quality=93,subsampling=0)
    movie(folder,out/'roof-and-service.mp4','roof',4,'crop=1024:576:513:197')
    movie(folder,out/'climb.mp4','climb',6,'scale=1280:720')
    d=c.game.read(folder/'phase-110.json')
    m=d['presentationMetrics']['samples'][-1]
    c.game.write(out/'review.json',{**{k:m[k] for k in ['climbed','descended','roofSupport','maxMoveCm','upEnd','downEnd','palmError','hit']},'normalEntry':d['presentationMetrics']['normalEntry'],'cameraMatches':73,'record':str(folder),'inspectionGeometry':c.game.read(c.OUT/'layout.json')})
if __name__=='__main__':main()

