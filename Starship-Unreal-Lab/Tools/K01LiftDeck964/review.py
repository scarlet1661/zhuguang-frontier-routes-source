"""Publish real Shipping captures as two short loops and a full-size still sheet."""
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

out=Path(__file__).resolve().parents[2]/"Automation/Evidence/K01LiftDeck964"
root=out/"shipping"/json.loads((out/"observer/build.json").read_bytes())["sha256"][:12]
review=out/"review"
review.mkdir(exist_ok=True)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",22)


def frame(src,caption,width):
    with Image.open(src) as pic:
        h=round(width*pic.height/pic.width)
        im=Image.new("RGB",(width,h+38),(26,31,32))
        im.paste(pic.convert("RGB").resize((width,h),Image.Resampling.LANCZOS),(0,0))
        ImageDraw.Draw(im).text((12,h+3),caption,fill="#eeefe9",font=font)
        return im


def loop(name,items):
    frames=[frame(root/view/file,caption,896) for view,file,caption,_ in items]
    frames[0].save(review/(name+".webp"),save_all=True,append_images=frames[1:],
                   duration=[ms for *_,ms in items],loop=0,quality=87,method=5)
    w,h=frames[0].size
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}",
         "-r","12","-i","-","-an","-c:v","libx264","-crf","18","-pix_fmt","yuv420p",
         "-movflags","+faststart",str(review/(name+".mp4"))]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for img,(*_,ms) in zip(frames,items):
            raw=img.tobytes()
            for _ in range(max(1,round(ms*.012))):proc.stdin.write(raw)
        proc.stdin.close()
        if proc.wait():raise RuntimeError("MP4 encoding failed")


def loading():
    items=[]
    for ms in (4900,5200,5500,5800,6100,6350,6550,6700,6800,6900,7000,7100,7200,7300,7400,7550):
        label="整件升台" if ms<6100 else "内门抬起" if ms<6700 else "搬运车送货过门"
        items.append(("exterior",f"wide-{ms}.png",label,650 if ms in (4900,6100,7000) else 145))
    for ms in (6550,6700,6800,6900,7000,7100):
        items.append(("door",f"wide-{ms}.png","从舱内回看门口",550 if ms==6550 else 160))
    if (root/"hold/wide-23000.png").exists():
        for ms in (9700,10300,10950,23000):
            items.append(("hold",f"wide-{ms}.png","货落到舱内货位",1000 if ms==23000 else 270))
    loop("load",items)


def stowing():
    view="belly" if (root/"belly/parked.png").is_file() else "exterior"
    items=[(view,f"stow-{i:02}.png","空台回收",600 if i==0 else 125) for i in range(25)]
    items.append((view,"parked.png","收进船腹",950))
    loop("stow",items)


def stills():
    panels=[("exterior","wide-4900.png","满台宽测试货上台"),
            ("door","wide-6900.png","从舱内看货过门"),
            ("hold","wide-23000.png","舱内货位"),
            ("belly","parked.png","空台收妥")]
    board=Image.new("RGB",(1280,796),(26,31,32))
    for i,(view,file,text) in enumerate(panels):
        board.paste(frame(root/view/file,text,640),((i%2)*640,(i//2)*398))
    board.save(review/"shipping.jpg",quality=94,subsampling=0)


if __name__=="__main__":
    loading()
    stowing()
    stills()
