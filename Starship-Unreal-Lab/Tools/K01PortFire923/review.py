"""Present the original Shipping frames with direction labels outside the game image."""
from pathlib import Path
import json
import math
import re
import shutil
import subprocess
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[2]/'Automation/Evidence/K01PortFire923'
DEST=ROOT/'review'
DIRECTIONS=[('up','上升','船腹四口向下喷射'),('down','下降','船背四口向上喷射'),
            ('left','向左舷平移','右舷单口向右喷射'),('right','向右舷平移','左舷单口向左喷射')]
FONT='C:/Windows/Fonts/msyh.ttc'

def font(size):
    return ImageFont.truetype(FONT,size)

def banner(im,label,detail,angle=False):
    w,h=im.size
    band=round(w*.056)
    page=Image.new('RGB',(w,h+band),'#182127')
    page.paste(im,(0,band))
    draw=ImageDraw.Draw(page)
    draw.text((w*.022,band*.48),label,font=font(round(band*.46)),fill='#fbf8ee',anchor='lm')
    draw.text((w*.978,band*.48),detail,font=font(round(band*.34)),fill='#cae1de',anchor='rm')
    return page

def run():
    DEST.mkdir(exist_ok=True)
    def frames(h):
        return Path(json.loads((ROOT/f'result-{h}.json').read_bytes())['directory'])
    shot_dir=frames(720)
    movie=DEST/'K01-maneuvers.mp4'
    cmd=[shutil.which('ffmpeg'),'-hide_banner','-loglevel','error','-y','-f','rawvideo',
         '-pixel_format','rgb24','-video_size','1280x792','-framerate','8','-i','pipe:0','-an',
         '-c:v','libx264','-pix_fmt','yuv420p','-crf','17','-preset','fast','-movflags','+faststart',str(movie)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
        for d,label,detail in DIRECTIONS:
            for i in range(17):
                with Image.open(shot_dir/f'{d}-{i:02}.png') as im:
                    status='待机' if i<4 else '点火' if i<=11 else '松键'
                    frame=banner(im.convert('RGB'),label,detail+'  ·  '+status)
                    p.stdin.write(frame.tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('movie encoding failed')
    probe=subprocess.check_output([shutil.which('ffprobe'),'-v','error','-select_streams','v:0','-show_entries',
        'stream=width,height,nb_frames','-of','json',str(movie)])
    stream=json.loads(probe)['streams'][0]
    assert (stream['width'],stream['height'],int(stream['nb_frames']))==(1280,792,68)
    gif=DEST/'K01-maneuvers.gif'
    subprocess.run([shutil.which('ffmpeg'),'-hide_banner','-loglevel','error','-y','-i',str(movie),'-filter_complex',
        '[0:v]scale=800:-2:flags=lanczos,split[g][p];[p]palettegen=max_colors=160:stats_mode=diff[pal];[g][pal]paletteuse=dither=bayer:bayer_scale=3',
        '-loop','0',str(gif)],check=True)
    with Image.open(gif) as preview: assert preview.n_frames>=32
    sheet=Image.new('RGB',(1440,892),'#182127')
    for n,(d,label,detail) in enumerate(DIRECTIONS):
        with Image.open(frames(1080)/f'{d}-09.png') as im:
            photo=banner(im.convert('RGB').resize((720,405),Image.Resampling.LANCZOS),label,detail)
            sheet.paste(photo,((n%2)*720,(n//2)*446))
    sheet.save(DEST/'four-directions.jpg',quality=96,subsampling=0)

    # Mark only actual visible-flag outlets in the stills. Use the viewpoint sampled
    # from the Shipping viewport and the witness position on the mounted skin.
    import numpy as np
    wide=json.loads((ROOT/'result-1080.json').read_bytes())
    fovs=wide['hfov']
    ports={p['name']:p['exit'] for p in json.loads((ROOT.parent/'K01Port18Study/client-model-r1/stations.json').read_bytes())}
    samples=json.loads((frames(1080)/'phase-110.json').read_bytes())['presentationMetrics']['samples']
    for n,(d,label,detail) in enumerate(DIRECTIONS):
        name=f'{d}-09.png'
        s=next(i for i in samples if i['file']==name)
        numbers=lambda t:np.array(list(map(float,re.findall(r'=([-\d.]+)',t))))
        eye=numbers(s['camera']);pitch,yaw,_=np.radians(numbers(s['rotation']))
        forward=np.array([math.cos(pitch)*math.cos(yaw),math.cos(pitch)*math.sin(yaw),math.sin(pitch)])
        right=np.array([-math.sin(yaw),math.cos(yaw),0]);up=np.cross(forward,right)
        focal=360/math.tan(math.radians(fovs[d]/2))
        draw=ImageDraw.Draw(sheet)
        for key in s['active']:
            v=np.array(ports[key])-eye
            x=360+focal*(v@right)/(v@forward)+720*(n%2)
            y=202.5-focal*(v@up)/(v@forward)+40+446*(n//2)
            for rad,color,width in [(11,'#162e34',3),(11,'#60f2da',1)]:
                draw.ellipse((x-rad,y-rad,x+rad,y+rad),outline=color,width=width)
    sheet.save(DEST/'lit-outlets.jpg',quality=96,subsampling=0)

if __name__=='__main__':run()

