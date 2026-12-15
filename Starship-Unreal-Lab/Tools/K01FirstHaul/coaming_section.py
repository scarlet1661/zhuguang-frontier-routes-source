"""Unfolded view cut at shoulder height. Draw the actual cross-sections, not a mockup."""
import numpy as np
import coaming as c
from PIL import Image,ImageDraw,ImageFont
D=2
im=Image.new('RGB',(1430*D,770*D),'#0d151a')
d=ImageDraw.Draw(im)
def text(x,y,s,t=20,fill='#e5efef',bold=False,axis='la'):
    f=ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',t*D)
    d.text((x*D,y*D),s,font=f,anchor=axis,fill=fill)
def line(pts,fill,w=1):d.line([(round(x*D),round(y*D)) for x,y in pts],fill=fill,width=int(w*D),joint='curve')
def section(V):
    a,b=V.min(axis=1)[:,2],V.max(axis=1)[:,2]
    for tri in V[(a<130)&(b>=130)]:
        points=[]
        for p,q in zip(tri,np.roll(tri,-1,axis=0)):
            if (p[2]<130)!=(q[2]<130):points.append((p+(q-p)*(130-p[2])/(q[2]-p[2]))[:2])
        if len(points)==2:yield points
H=c.Cabin()
def unpack(label):
    node=next(q for q in H.top["nodes"]if ('_'+label+'_') in q['name'])
    return np.concatenate([v[f][:,:,[0,2,1]]*100. for v,f,s in H.get(node['name'])])
pre=unpack('BoardingFrame81');v,f,stats=c.pocket()
post=v[f].reshape(-1,3,8)[:,:,[0,2,1]]*100
cloud,names=c.surfaces()
outer=cloud[cloud[:,10]==2,:9].reshape(-1,3,3)
outer=outer[outer[:,:,1].min(1)>315]
ink='#93aab0';gold='#fcb674';teal='#6ee0d0'
text(38,24,'红隼    /    登船门两侧的金属回边',33,bold=True)
text(1390,36,'同源网格剖面    ·    离甲板 1.30 m，俯视',19,ink,axis='ra')
text(38,84,'外壳已贴平，旧内衬仍按原来的船宽下料。下图只取门框和关门时的门扇，便于看清接头。',21)
for col,(frame,name,color) in enumerate([(pre,'原装配    /    两侧伸出船壳',gold),(post,'重新裁边    /    贴回密封条',teal)]):
    x0=33+col*693
    d.rounded_rectangle(tuple(v*D for v in (x0,153,x0+670,637)),radius=11*D,fill='#17242b')
    text(x0+23,173,name,24,color,True)
    text(x0+338,233,'舱  内',18,ink,axis='ma')
    conv=lambda x,y:(x0+335+x*2.08,315+(y-340.)*2.08)
    def draw(v,t,w):
        for segment in section(v):
            if all(abs(p[0])<=160 and 311<p[1]<422 for p in segment):line([conv(*p)for p in segment],t,w)
    for n in ['PortSkinAft84','PortSkinFwd84','n01115','n01127']:draw(unpack(n),'#90b9c7',2.7)
    for n in ['NativeFold811','NativeFold812']:draw(unpack(n),ink,2)
    draw(outer,'#ede6d3',4)
    draw(frame[:1424],ink,2)
    draw(frame[1424:],color,5)
    for j,side in enumerate([-1,1]):
        xx,yy=conv(side*112,351.251)
        if col==0:
            end=conv(0,[417,367][j])[1]
            line([(xx+12*side,yy),(xx+30*side,yy),(xx+30*side,end),(xx+12*side,end)],color,1.5)
            text(xx-8*side,end-4,f"{stats['oldOverrunAt130Cm'][j]:.1f} cm",20,color,True,'lb' if j==0 else 'rb')
        else:
            d.ellipse(((xx-14)*D,(yy-14)*D,(xx+14)*D,(yy+14)*D),outline=teal,width=D*2)
            line([(xx,yy+15),(xx,yy+54),(xx-22*side,yy+76)],teal,1.5)
            text(xx-side*31,yy+68,'后侧' if j==0 else '前侧',18,teal,False,'la' if j==0 else 'ra')
    text(x0+335,502,'舷 梯 侧',18,ink,axis='ma')
    for j,s in enumerate((['灰片露在门外，斜看挡住了门框。','舷梯不需要这两片侧挡板。'] if not col else ['新折边沿外壳原有的 31 个边界点转弯。','它和两扇门的滑动范围最近相隔 13.5 mm。'])):text(x0+22,549+j*33,s,20)
for i,(name,col) in enumerate([('外壳与密封条','#ede6d3'),('滑门','#90b9c7'),('旧回边',gold),('新回边',teal)]):
    x=39+[0,221,353,495][i];line([(x,697),(x+28,697)],col,5);text(x+39,680,name,20)
text(1390,687,'网格剖切，线宽放大以便阅读    /    尚待实机复看',17,ink,axis='ra')
im.resize((1430,770),Image.Resampling.LANCZOS).save(c.OUT/'lookout/door-section.png')
