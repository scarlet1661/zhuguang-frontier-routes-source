"""Show matching Shipping frames and keep each full-size shot separately."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from K01PortFire923.review import banner
OUT = HERE.parents[1] / 'Automation/Evidence/K01AftPorts924'
DEST = OUT / 'review'

def directory(mode, field='directory'):
    return Path(json.loads((OUT / (mode + '.json')).read_bytes())[field])

def pair(left, right, names, output, resolution=(840, 472)):
    panels = []
    for path, (title, caption) in zip((left, right), names):
        with Image.open(path) as source:
            photo = source.convert('RGB').resize(resolution, Image.Resampling.LANCZOS)
        panels.append(banner(photo, title, caption))
    w,h = panels[0].size
    plate = Image.new('RGB', (2*w + 4, h), '#182127')
    for i, panel in enumerate(panels):
        plate.paste(panel,(i*(w+4),0))
    plate.save(DEST / output, quality=95,subsampling=0)

def main():
    DEST.mkdir(parents=True, exist_ok=True)
    before,after,near=directory('still','before'),directory('still'),directory('detail')
    pair(before/'right-09.png',after/'right-09.png',
         [('改前 · 左舷','向右平移'),('改后 · 左舷','向右平移')],'whole-port.jpg')
    pair(near/'right-00.png',near/'left-00.png',
         [('左舷尾口','待机'),('右舷尾口','待机')],'aft-pair.jpg')
    pair(near/'right-00.png',near/'right-09.png',
         [('待机','左舷尾部'),('向右平移','左舷尾部')],'aft-firing.jpg')
    panels=[]
    for name,title in [('side','侧视'),('quarter','尾斜'),('insert','尾斜 · 隐去船壳')]:
        with Image.open(DEST/'clay'/(name+'.png')) as im:
            panels.append(banner(im.convert('RGB').resize((540,309),Image.Resampling.LANCZOS),title,'灰模'))
    strip=Image.new('RGB',(1620,panels[0].height))
    for i,im in enumerate(panels):strip.paste(im,(540*i,0))
    strip.save(DEST/'three-clay-views.jpg',quality=96)
    enc=shutil.which('ffmpeg')
    path=DEST/'aft-strafe.mp4'
    shots=directory('film')
    cmd=[enc,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
         '-s','1280x792','-r','8','-i','pipe:0','-an','-c:v','libx264','-crf','17','-pix_fmt','yuv420p',
         '-movflags','+faststart',str(path)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for entry,title,side in [('left','向左平移','右舷'),('right','向右平移','左舷')]:
            for i in range(17):
                with Image.open(shots/f'{entry}-{i:02}.png') as im:
                    state = '待机' if i<4 else '前、后两口同时点火' if i<=11 else '松开'
                    proc.stdin.write(banner(im.convert('RGB'),title,side+'  ·  '+state).tobytes())
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('movie encoding failed')
    probe=subprocess.check_output([shutil.which('ffprobe'),'-v','error','-select_streams','v:0','-show_entries',
        'stream=width,height,nb_frames','-of','json',str(path)])
    stream=json.loads(probe)['streams'][0]
    assert (stream['width'],stream['height'],int(stream['nb_frames']))==(1280,792,34)

if __name__=='__main__':main()

