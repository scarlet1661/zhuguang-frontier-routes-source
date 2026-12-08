"""Present the final paired Shipping frames at the exact crop reported by the player."""
from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont

ev=Path(__file__).resolve().parents[2]/'Automation/Evidence'
new=ev/'K01RoofWalk989'
dest=new/'review';dest.mkdir(exist_ok=True)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
sheet=Image.new('RGB',(1016,286),(24,30,32))
draw=ImageDraw.Draw(sheet)
for i,(root,title) in enumerate([(ev/'K01GrilleSeat988','改前 · MAIN988 实拍'),(new,'修后 · MAIN989 隔离实拍')]):
    sel=Path(json.loads((root/'selected-assets.json').read_bytes())['directory'])
    view=root/'shipping'/sel.name/'1080'
    phase=json.loads((view/'phase-110.json').read_bytes())
    assert phase['actualPackagedClient'] and phase['passed']
    img=Image.open(view/'roof-service.png')
    assert img.size==(1920,1080)
    x=8+508*i
    draw.text((x,3),title,font=font,fill='#f2ebe5')
    sheet.paste(img.crop((526,296,797,431)).resize((492,246),Image.Resampling.LANCZOS),(x,35))
sheet.save(dest/'roof-walk-comparison.png')
