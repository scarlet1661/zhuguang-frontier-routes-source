from pathlib import Path
import subprocess
from PIL import Image,ImageDraw,ImageFont
from stage import out,last,game
from K01RoofLadder931.review import read_frame
def main():
    curr=Path(game.read(out/'result.json')['directory']);old=Path(game.read(last.OUT/'result.json')['directory'])
    rev=out/'review';rev.mkdir(exist_ok=True)
    crop=(513,197,1537,773)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
    def sheet(frames,name,cols,width):
        height=width*9//16;band=39;rows=(len(frames)+cols-1)//cols
        im=Image.new('RGB',(cols*width,rows*(height+band)),'#182126');d=ImageDraw.Draw(im)
        for i,(p,label) in enumerate(frames):
            x,y=(i%cols)*width,(i//cols)*(height+band)
            d.text((x+9,y+4),label,font=font,fill='#eef1ed')
            im.paste(read_frame(p,crop).resize((width,height),Image.Resampling.LANCZOS),(x,y+band))
        im.save(rev/name,quality=94,subsampling=0)
    sheet([(old/'roof-000.png','MAIN931 · 梯节挂在舷外'),(curr/'cycle-120.png','MAIN932 · 收妥，盖板齐平')],'closed-pair.jpg',2,680)
    sheet([(curr/f'cycle-{n:03}.png',label) for n,label in [(0,'关闭'),(20,'舱盖侧滑'),(46,'梯节伸出'),(62,'完全展开'),(98,'梯节收回'),(120,'盖板归位')]],'cycle.jpg',3,480)
    movie=rev/'deploy-and-stow.mp4'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate','12','-i',str(curr/'cycle-%03d.png'),'-vf','crop=1024:576:513:197,setsar=1','-c:v','libx264','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
if __name__=='__main__':main()

