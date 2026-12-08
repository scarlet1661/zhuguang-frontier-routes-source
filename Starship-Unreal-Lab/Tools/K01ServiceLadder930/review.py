"""Produce the complete optical baseline movie plus a closer look at the actual handover."""
from pathlib import Path
import subprocess,math
from PIL import Image,ImageDraw,ImageFont
import client as c

def encode(folder,out,key,filters,rate):
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate',str(rate),'-i',str(folder/(key+'-%03d.png')),
                    '-vf',filters,'-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],check=True)

def review():
    record=c.game.read(c.OUT/'result.json');folder=Path(record['directory']);out=c.OUT/'review';out.mkdir(exist_ok=True)
    data=c.game.read(folder/'phase-110.json');samples=data['presentationMetrics']['samples']
    assert len(samples)==334 and data['passed'] and data['actualPackagedClient']
    play=c.game.read(c.OUT/'playable.json');assert c.game.digest(Path(play['executable']))==record['binary']
    encode(folder,out/'port-full-1080.mp4','service','setsar=1',12)
    encode(folder,out/'port-selection.mp4','service','crop=1024:576:513:197',12)
    encode(folder,out/'controller-swap-close.mp4','detail','setsar=1',12)
    encode(folder,out/'two-hand-withdrawal.mp4','hands','setsar=1',15/1.1)
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21)
    def film(key,i):
        with Image.open(folder/f'{key}-{i:03}.png') as frame:
            return frame.convert('RGB')
    def frame(key,i,size):
        f=film(key,i)
        if key=='service':f=f.crop((513,197,1537,773))
        if key=='grip':f=f.crop((939,286,1243,530))
        return f.resize(size,Image.Resampling.LANCZOS)
    layout=[('service',0,'收拢'),('service',49,'梯脚落地'),('service',70,'舱盖打开'),('detail',26,'旧控制器出轨'),('detail',52,'备件转入工作位'),('hands',15,'双手抽出')]
    board=Image.new('RGB',(1440,620),'#172025');d=ImageDraw.Draw(board)
    for j,(key,i,caption) in enumerate(layout):
        x,y=j%3*480,j//3*310
        board.paste(frame(key,i,(476,268)),(x,y));d.text((x+10,y+272),caption,font=font,fill='#f0f1e9')
    board.save(out/'service-steps.jpg',quality=93,subsampling=0)
    standing=film('grip',15).crop((940,285,1290,535)).resize((700,500),Image.Resampling.LANCZOS)
    standing.save(out/'standing.jpg',quality=94)
    staged=film('hands',15)
    staged.resize((960,540),Image.Resampling.LANCZOS).save(out/'hands.jpg',quality=94)
    baseline=Path(c.game.read(c.BASE/'result-1080.json')['directory'])/'fore-000.png'
    pair=Image.new('RGB',(1024,624),'#172025');p=ImageDraw.Draw(pair)
    for i,(f,label) in enumerate([(Image.open(baseline),'MAIN929 原船'),(film('service',81),'MAIN930 舷梯与检修口展开')]):
        pair.paste(f.convert('RGB').crop((513,197,1537,773)).resize((512,288),Image.Resampling.LANCZOS),(i*512,48))
        p.text((i*512+12,10),label,font=font,fill='#f0f1e9')
    pair.crop((0,0,1024,336)).save(out/'port-comparison.jpg',quality=94,subsampling=0)
    tmp=out/'video-palette.png'
    input_path=str(out/'port-selection.mp4')
    filter1='fps=8,scale=720:-1:flags=lanczos'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',input_path,'-vf',filter1+',palettegen=stats_mode=diff','-frames:v','1',str(tmp)],check=True)
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',input_path,'-i',str(tmp),'-lavfi',filter1+'[a];[a][1:v]paletteuse=dither=bayer:bayer_scale=3','-loop','0',str(out/'port-cycle.gif')],check=True)
    tmp.unlink()
    # Deck 317 x 102. Capsule clearances are measured to the working rectangle and the furthest solid point.
    metrics={ 'stageCm':[317,102], 'floorZCm':73.45,'capsuleDiameterCm':2*samples[100]['radiusCm'],'capsuleHeightCm':2*samples[100]['halfHeightCm'],
            'stageEdgeMarginCm':min(437-388,490-437)-samples[100]['radiusCm'],
            'cassetteStrokeCm':32,'deployedShelfReachYCm':-365-102*.34,
            'shelfToCapsuleCm':437-samples[100]['radiusCm']-(365+102*.34),
            'maxGripPointErrorCm':max(s['palmErrorCm'] for s in samples),
            'verifiedSupportFrames':sum(s['platformSupport'] for s in samples if 5<=s['seconds']<=12),
            'controlledFullShotFrames':217,'wholeShipFps':12,'savedSessionUnchanged':data['presentationMetrics']['normalSessionUnchanged'],
            'files':{p.name:p.stat().st_size for p in out.iterdir() if p.is_file() and p.suffix in ('.gif','.jpg','.mp4')}}
    c.game.write(out/'review.json',metrics)
if __name__=='__main__':review()

