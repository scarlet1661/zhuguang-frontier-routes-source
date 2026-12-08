"""Encode the raw Shipping frames at their recorded cadence, then repeat in slow motion."""
from pathlib import Path
import json, shutil, subprocess, sys
from PIL import Image
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01PortFire923.review import banner
OUT=HERE.parents[1]/'Automation/Evidence/K01JetFade925'
DEST=OUT/'review'
def main():
    DEST.mkdir(exist_ok=True)
    def frames(mode):return Path(json.loads((OUT/(mode+'.json')).read_bytes())['directory'])
    near,wide=frames('near'),frames('whole')
    stills=[(0,'待机'),(4,'按下 60 ms'),(8,'按下 140 ms'),(12,'松开 60 ms'),(16,'松开 140 ms'),(22,'余焰熄灭')]
    panels=[]
    for t,label in stills:
        with Image.open(near/f'right-{t:02}.png') as photo:
            cut=photo.crop((530,335,1310,790)).resize((460,268),Image.Resampling.LANCZOS)
            panels.append(banner(cut,label,'左舷尾口'))
    sheet=Image.new('RGB',(3*460,2*panels[0].height))
    for i,p in enumerate(panels):sheet.paste(p,(460*(i%3),p.height*(i//3)))
    sheet.save(DEST/'ignition-release.jpg',quality=95,subsampling=0)
    groups=[('up','上升'),('down','下降'),('right','向右平移'),('left','向左平移 · 松开后再次点火')]
    ffmpeg=shutil.which('ffmpeg')
    movie=DEST/'jet-fade.mp4'
    cmd=[ffmpeg,'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x792',
         '-framerate','25','-i','pipe:0','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','17','-preset','fast','-movflags','+faststart',str(movie)]
    total=0
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        for folder,d,label,repeat in [(near,'right','尾口近景',1),(near,'right','尾口近景',4)]+[(wide,d,lab,2) for d,lab in groups]:
            speed={1:'原速',2:'1/2 速',4:'1/4 速'}[repeat]
            for t in range(0,33,2):
                if t<2:state='待机'
                elif t<10:state='按下'
                elif d=='left' and 14<=t<=17:state='再次按下'
                else:state='松开'
                with Image.open(folder/f'{d}-{t:02}.png') as photo:
                    picture=photo.convert('RGB')
                    if picture.size!=(1280,720):picture=picture.resize((1280,720),Image.Resampling.LANCZOS)
                    data=banner(picture,label,speed+'  ·  '+state).tobytes()
                for _ in range(repeat):enc.stdin.write(data)
                total+=repeat
        enc.stdin.close()
        if enc.wait():raise RuntimeError('video encoding failed')
    prefix=[ffmpeg,'-hide_banner','-loglevel','error','-y','-i',str(movie)]
    subprocess.run(prefix+['-ss','0.68','-t','2.72','-vf',
        'fps=12.5,scale=680:-2:flags=lanczos,split[g][p];[p]palettegen=max_colors=144[pal];[g][pal]paletteuse=dither=bayer:bayer_scale=3',
        '-loop','0',str(DEST/'slow-preview.gif')],check=True)
    stream=json.loads(subprocess.check_output([shutil.which('ffprobe'),'-v','error','-show_streams','-of','json',str(movie)]))['streams'][0]
    assert int(stream['nb_frames'])==total and stream['r_frame_rate']=='25/1'
    with Image.open(DEST/'slow-preview.gif') as preview:assert preview.n_frames>=15
if __name__=='__main__':main()

