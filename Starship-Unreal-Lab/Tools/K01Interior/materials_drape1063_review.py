"""Check same-client comparisons and label the original player frames for review."""
import sys
import json
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from accept1038 import root, read, sha, take

FONT = 'C:/Windows/Fonts/msyh.ttc'


def comparison(tag, before_tag, old, new, rows, after_tag=None, after_label='改后 · 同机位、同光照'):
    before, a, client, _ = take(before_tag, old)
    after, b, updated_client, _ = take(after_tag or tag, new)
    assert client == updated_client
    for shot,*_ in rows:
        frame,=[f for f in b if f[0]==shot]
        assert frame in a
    result = []
    width, column, row_height = 1220, 600, 289
    sheet = Image.new('RGB', (width, len(rows)*row_height+48), '#151c22')
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.truetype(FONT, 21)
    note = ImageFont.truetype(FONT, 17)
    for j, label in enumerate(('改前 · 隔离客户端实拍', after_label)):
        draw.text((10+610*j, 7), label, font=title, fill='white')
    for i, (shot, crop, box, label) in enumerate(rows):
        views = []
        y = 45+i*row_height
        for j, p in enumerate((before, after)):
            path = p/(shot+'.png')
            with Image.open(path) as src:
                assert src.size == (1920,1080)
                views.append(np.asarray(src.crop(box).convert('RGB'), dtype=np.int16))
                preview = src.crop(crop).convert('RGB')
            marker = tuple(x-crop[k%2] for k,x in enumerate(box))
            ImageDraw.Draw(preview).rectangle(marker, outline='#ffbe58', width=3)
            preview.thumbnail((column, row_height-35),Image.Resampling.LANCZOS)
            sheet.paste(preview, (10+j*610,y))
        diff = np.abs(views[1]-views[0])
        result.append(dict(view=shot, crop=crop, region=box, before=sha(before/(shot+'.png')),
                           after=sha(after/(shot+'.png')), meanAbsRGB=float(diff.mean()),
                           percentPixelsDeltaAbove3=float(100*(diff.max(axis=2)>3).mean())))
        draw.text((10, y+row_height-35),label,font=note,fill='white')
    out=root/'review/H19-H22'
    out.mkdir(exist_ok=True,parents=True)
    sheet.save(out/(tag+'.jpg'), quality=94)
    (out/(tag+'.json')).write_text(json.dumps(dict(client=client,before=old,after=new,regions=result),indent=2))
    print([(v['view'],round(v['meanAbsRGB'],2),round(v['percentPixelsDeltaAbove3'],1)) for v in result])


if __name__=='__main__':
    tag,old,new=sys.argv[1:]
    if tag in ('bed62','bedwhole63'):
        rows=[('pillow',(0,480,1920,1080),(480,748,1100,1060),'枕边余布由平摊改为两头落回床面的褶。看格纹在坡面转向的位置。'),
              ('berth',(0,280,1920,1080),(280,540,1580,981),'从通道看被面和床边，检查折褶是否像一道硬棱。')]
        comparison(tag,'tour20D61e',old,new,rows,'bedfoot62' if tag=='bedwhole63' else tag)
    elif tag=='bedfoot62':
        rows=[('pillow',(370,650,1370,1070),(620,758,1020,1028),'枕边 · 看格纹走过两道褶之间时是否突然转折。'),
              ('hem-low',(445,245,1410,820),(765,415,1115,685),'低机位 · 看褶谷底和向右返回床面的坡度。')]
        comparison(tag,tag,old,new,rows)
    elif tag=='dish68':
        rows=[('upper-out-83',(0,100,1920,1070),(43,370,711,810),'左侧四只碗 · 对照碗口是否通到内腔，以及叠放后露出多少碗壁。'),
              ('upper-out-83',(725,393,1435,860),(782,462,1355,738),'青釉碗 · 看内壁、卷唇和足圈实际落在下一只碗里的高度。')]
        comparison(tag,'appliancestrokecoatrack',old,new,rows,'appliancestrokecoatrack')
    elif tag=='duvet68':
        rows=[('hem-low',(623,421,1156,792),(833,560,937,660),'低机位 · 框中短暗折及相邻格纹，检查褶谷向两侧的过渡。'),
              ('pillow',(0,225,1920,1080),(560,638,1105,1041),'枕旁站姿 · 看整体起伏、枕被交界和床边滚线。')]
        comparison(tag,'bedfoot62',old,new,rows,'bedfoot62')
    elif tag=='whole67':
        rows=[('from-hold',(0,0,1920,1080),(540,135,1390,525),'货舱入口站姿 · 看通道灯罩、入口顶板和暗角。'),
              ('galley',(0,0,1920,1080),(400,185,1510,720),'备餐位 · 看吊柜折边在舱内反光下的可见度。')]
        comparison(tag,'tour20D61e',old,new,rows,'tour20D67','改后 · 同机位，更新灯具和饰面')
    elif tag=='galley66':
        rows=[('cabinet-a',(0,0,1920,960),(520,245,1320,750),'通道 · 看整对柜门的受光与折边。两侧均用同一客户端灯光。'),
              ('door-detail-a',(240,0,1370,1080),(475,750,740,1060),'柜门近景 · 看拉手下固定座及漆面折线的接触边。'),
              ('mug-a',(450,475,1430,1075),(591,858,1200,1020),'杯底近景 · 看釉层在哪里收住，以及露出的足圈怎样接到杯壁。')]
        comparison(tag,tag,old,new,rows)
    else:
        assert tag=='galley63'
        rows=[('door-graze-a',(0,100,1920,1000),(440,290,1230,680),'上柜门 · 斜看粉末涂层，检查高光变化。'),
              ('basin-a',(0,120,1920,1050),(490,470,1470,866),'水槽 · 看盆壁、盆底和卷边的拉丝走向。'),
              ('table-a',(0,0,1920,880),(95,34,545,633),'餐桌 · 看杯子的薄釉口沿、侧壁和露胎足圈。')]
        comparison(tag,tag,old,new,rows)
