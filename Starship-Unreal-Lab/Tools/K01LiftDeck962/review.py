"""Put the two native captures at identical scale beside the accepted MAIN961 frames."""
from pathlib import Path
import json
from PIL import Image, ImageDraw, ImageFont

out = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01LiftDeck962"
paths = json.loads((out/"captures.json").read_bytes())
review = out/"review"
review.mkdir(exist_ok=True)
font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 19)


def pair(file, views):
    width, height = views[0][1].size
    board = Image.new("RGB", (2*width+8,height+38), "#202627")
    draw = ImageDraw.Draw(board)
    for i,(caption,img) in enumerate(views):
        x=i*(width+8)
        draw.text((x+10,6),caption,font=font,fill="#efeee8")
        board.paste(img,(x,38))
    board.save(review/(file+".jpg"),quality=95,subsampling=0)


for file,state in [("raising","空台"),("load-rise","8 U 载货")]:
    pair(file, [(label+" · "+state,Image.open(Path(paths[k])/(file+".png")).convert("RGB")
           .crop((100,115,615,497))) for k,label in (("before","MAIN961"),("after","MAIN962"))])
pair("grey",[(title,Image.open(review/(name+".png")).convert("RGB").resize((520,272),Image.Resampling.LANCZOS))
    for name,title in (("grey-stowed","货台灰模 · 前斜"),("grey-wiping","货台灰模 · 反向斜视"))])
