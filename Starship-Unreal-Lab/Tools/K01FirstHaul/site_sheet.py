"""North kept off the sheet: +Y down is the ship's starboard and +X right is the port axis."""
from terrain_survey import *
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
D=2
@lru_cache(None)
def font(size,w):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if w else '')+'.ttc',int(D*size))
def main():
    im=Image.new("RGB",(1720*D,948*D),'#0c171f')
    p=ImageDraw.Draw(im)
    def label(x,y,t,size,col='#e3eced',bd=False,a='lm'):
        p.text((D*x,D*y),t,font=font(size,bd),fill=col,anchor=a)
    def bar(l,t,r,b,c):p.rectangle([l*D,t*D,r*D,b*D],fill=c)
    label(45,50,'地面港  /  两处实址与扩建范围',31,bd=True)
    label(1664,51,'等比例规划图     ·     俯视     ·     非实机画面',19,'#a6bbc4',a='rm')
    sky='#8fdde1'; warm='#ffb56a'; chalk='#eaf1ed'; old='#596f7c'; ink='#101f27';plants='#72b995'
    for mine in (0,1):
        s,a,data=scope(mine)
        left=40+mine*832; top=159; scale=1.485;cx=left+218; cy=top+272
        label(left,116,['青禾地表港','石脊矿港'][mine],25,bd=True)
        label(left+787,117,['青禾    /    半径 6,000 km','矿月    /    半径 1,800 km'][mine],18,'#acc4ce',a='rm')
        crop=Image.new('RGB',(D*790,D*579),ink);dc=ImageDraw.Draw(crop)
        def xy(x,y):return (round((cx-left+x*scale)*D),round((cy-top+y*scale)*D))
        def line(seq,col,width=1):
            dc.line([xy(*q)for q in seq],width=max(1,round(D*width)),fill=col,joint="curve")
        def rr(box,fill=None,out=None,w=1):dc.rectangle([xy(*box[:2]),xy(*box[2:])],fill=fill,outline=out,width=round(D*w))
        for x in range(-150,420,50):line([(x,-200),(x,210)],'#1d3541',.5)
        for y in range(-200,221,50):line([(-160,y),(440,y)],'#1d3541',.5)
        for u,layer in enumerate(data):
            for z in layer:
                x,y,b,X,Y,B=bounds(z)
                if X<-152 or x>400 or y>222 or Y<-205:continue
                # Envelope plan only, the FBX point set controls the extent.
                rr((x,y,X,Y),fill='#3d505d'if u else old,out='#7f959d'if not u else None,w=.6)
        rr([-70,-60,70,60],'#243e47',chalk,1.55)
        for i in range(-60,70,10):line([(i,-60),(i,60)],'#365966',.5)
        line([(-9,28),(0,28),(0,0)],warm,4)
        rr((3,11,7,13),sky)
        for i in range(-145,-23,10):line([(i,0),(i+6,0)],chalk,1.6)
        line([(-33,-4),(-27,0),(-33,4)],chalk,2)
        rr([a['hullMin'][0]/100,a['hullMin'][1]/100,a['hullMax'][0]/100,a['hullMax'][1]/100],chalk)
        for kind,w,track in routes(mine):line(track,sky if kind=="glass"else '#c88947' if kind=='belt' else warm,w*scale)
        for kind,x,y,r,b,h in lots(mine):
            c=plants if kind in ('house','cold','sort','pump','grain','cell')else sky if kind in ('locker','clean')else '#eab780' if kind in ('stock','screen','sift','ore','head','crusher')else '#9ba7c0'
            rr([x,y,r,b],'#1c3540'if kind=='lift' else c,c,1.35)
            if kind in ('tank','cell'):
                for z in range(int(y)+6,int(b),10):dc.ellipse((xy((x+r)/2-4,z-4),xy((x+r)/2+4,z+4)),outline=ink,width=2)
            elif kind=='lift':
                line([(x+10,(y+b)/2),(r-10,(y+b)/2)],c,.8);line([((x+r)/2,y+8),((x+r)/2,b-8)],c,.8)
            elif kind=='house':
                line([(x,(y+b)/2),(r,(y+b)/2)],'#377053',.85)
        im.paste(crop,(left*D,top*D))
        for t,x,y,tint in [
                ('原停机坪',0,-39,chalk),('140 × 120 m',0,-24,'#cedfdf'),('红隼',-28,13,chalk),
                ('进近',-110,-13,chalk),('50 m',-102,164,chalk)
            ]+([('育种温室',258,-142,plants),('采收棚',-23,-162,plants),('提升塔',121,-5,ink),('分拣',220,27,ink),('冷库',280,25,ink),('周转坪预留',145,181,'#c3d1e9')] if not mine else
            [('值守区',111,-136,sky),('生活物资接收',201,-44,'#c3d1e9'),('破碎',129,3,ink),('筛分',108,107,ink),('料仓',192,106,ink),('矿料周转坪预留',316,196,'#c3d1e9'),('原矿入仓',23,169,'#a0b7bd')]):
            label(cx+scale*x,cy+scale*y,t,16 if len(t)<10 else 14,tint,False,'mm')
        x0=cx-127*scale;y0=cy+179*scale
        bar(x0,y0,x0+50*scale,y0+1.4,chalk)
        for q in [0,25,50]:bar(x0+q*scale,y0-4,x0+q*scale+1,y0+5,chalk)
        label(left,773,['温室间留出采收通道，分拣和冷库紧挨转运区。','矿料在外围筛分和暂存，清洁补给从另一侧进。'][mine],18)
    for i,(t,c) in enumerate([('红隼与主坪',chalk),('种植与冷链',plants),('矿料处理','#eab780'),('货运路线',warm),('人员与洁净通道',sky),('预留设施','#9ba7c0')]):
        x=40+i*276
        bar(x,825,x+16,841,c);label(x+29,832,t,17,'#bed1d7')
    label(40,899,'实线白框是现用停机坪，白色小块按红隼原始外包尺寸绘制。彩色为规划，通行与额外停靠尚未开放。',18,'#91a8b4')
    im.resize((1720,948),Image.Resampling.LANCZOS).save(E/'two-sites.png')
if __name__=='__main__':main()
