"""Encode matched Shipping and cutaway frames at the in-game landing rate."""
import json
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from motion import CASE, OUT, STEPS, art, verify

FPS=21
TIMELINE=[0]*11+list(range(STEPS+1))+[STEPS]*15+list(range(STEPS+1,2*STEPS+1))+[2*STEPS]*10


def movie(path,size,frames):
    cmd=[shutil.which('ffmpeg'),'-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24',
         '-video_size',f'{size[0]}x{size[1]}','-framerate',str(FPS),'-i','pipe:0','-an','-c:v','libx264',
         '-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(path)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for frame in frames:
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('Could not encode '+str(path))
    stream=json.loads(subprocess.check_output([shutil.which('ffprobe'),'-v','error','-select_streams','v',
        '-show_entries','stream=nb_frames,width,height,r_frame_rate','-of','json',str(path)]))['streams'][0]
    assert (int(stream['nb_frames']),stream['width'],stream['height'])==(len(TIMELINE),*size)


def main():
    asset=art.game.read(CASE/'selected-assets.json')['directory']
    folder=OUT/'shipping'/Path(asset).name/'720'
    phase=art.game.read(folder/'phase-110.json')
    verify(phase['presentationMetrics'])
    assert phase['actualPackagedClient'] and not phase['personalSaveAccessed']
    dest=CASE/'review/motion'
    dest.mkdir(parents=True,exist_ok=True)
    images=art.game.read(folder/'captures.json')['images']
    def live(i):
        name=f'gear-{i:03}.png'
        with Image.open(folder/name) as pic:
            return pic.convert('RGB')
    assert all(art.game.digest(folder/k)==v for k,v in images.items())
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
    small=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
    def dual(i):
        board=Image.new('RGB',(1280,424),(25,31,33))
        draw=ImageDraw.Draw(board)
        draw.text((16,8),'隔离客户端实拍',font=font,fill='#eeeade')
        draw.text((659,8),'隐去罩壳 · 同步灰模',font=font,fill='#eeeade')
        board.paste(live(i).resize((632,356),Image.Resampling.LANCZOS),(4,42))
        with Image.open(OUT/'clay'/f'clay-{min(i,2*STEPS-i):03}.png') as pic:
            board.paste(pic.convert('RGB').resize((632,356),Image.Resampling.LANCZOS),(644,42))
        label='落地' if i in (0,2*STEPS) else '已收起' if i==STEPS else '收起' if i<STEPS else '放下'
        draw.text((16,398),label,font=small,fill='#c9cfcc')
        return board
    movie(dest/'landing-gear-720p.mp4',(1280,720),(live(i) for i in TIMELINE))
    movie(dest/'landing-gear-comparison.mp4',(1280,424),(dual(i) for i in TIMELINE))
    # Use a common palette throughout the loop so fixed panels don't flicker.
    sample=Image.new('RGB',(640,212*4))
    for j,i in enumerate([0,10,18,30]):
        sample.paste(dual(i).resize((640,212)),(0,212*j))
    palette=sample.quantize(256)
    previews={i:dual(i).resize((960,318),Image.Resampling.LANCZOS).quantize(palette=palette,dither=Image.Dither.NONE)
              for i in set(TIMELINE)}
    seq=[previews[i] for i in TIMELINE]
    dur=[10*(round((i+1)*100/FPS)-round(i*100/FPS)) for i in range(len(seq))]
    seq[0].save(dest/'landing-gear.gif',save_all=True,append_images=seq[1:],duration=dur,loop=0,optimize=False)
    assert len({art.game.digest(folder/f'gear-{i:03}.png') for i in range(STEPS+1)})>STEPS*.6
    with Image.open(dest/'landing-gear.gif') as im:
        assert im.is_animated and im.n_frames>STEPS
    art.game.write(dest/'receipt.json',dict(source=str(folder),capture='isolated Shipping mechanism inspection',
        details='actual SetLanding/Advance; fixed camera; cutaway shows the retracted geometry behind shutters',
        framesCaptured=len(images),framesEncoded=len(seq),fps=FPS,travelSeconds=STEPS/FPS))
    print(dest)


if __name__=='__main__':
    main()
