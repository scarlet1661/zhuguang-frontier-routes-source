from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def main():
    root = Path(__file__).resolve().parents[2]/'Automation/Evidence/K01RoofTurret842/review/clay'
    sheet = Image.new('RGB',(1600,580),(30,33,34))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',24)
    for index,(file,label) in enumerate([('01-broad-arm.png','宽臂侧 · 检修盖'),
                                         ('02-reverse-cheek.png','反侧 · 窄折臂')]):
        with Image.open(root/file) as source:
            frame = source.resize((800,533),Image.Resampling.LANCZOS)
        x=index*800
        sheet.paste(frame,(x,47))
        draw.text((x+16,6),label,font=font,fill=(238,240,240))
    sheet.save(root/'clay-pair.jpg',quality=92,subsampling=0)


if __name__=='__main__':
    main()
