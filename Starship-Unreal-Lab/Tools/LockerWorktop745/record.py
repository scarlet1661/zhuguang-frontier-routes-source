"""Compare the paired ordinary-camera captures and record the installed tabletop."""
import hashlib
import json
import os
from pathlib import Path
import sys
from PIL import Image,ImageDraw,ImageFont

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/'Tools'))
from Workflow.shared_markdown import insert_before

OUT=LAB/'Automation/Evidence/LockerWorktop745'
OLD=OUT.parent/'LockerDrawer744'
REVIEW=OUT/'review'
REVIEW.mkdir(exist_ok=True)

def read(path):
    return json.loads(path.read_bytes())

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def make_strip(name,panels,width):
    font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',22)
    with Image.open(panels[0][1]) as img:
        height=round(width*img.height/img.width)
    board=Image.new('RGB',(len(panels)*width,height+44),'#22282b')
    draw=ImageDraw.Draw(board)
    for i,(label,path) in enumerate(panels):
        with Image.open(path) as img:
            board.paste(img.convert('RGB').resize((width,height),Image.Resampling.LANCZOS),(i*width,44))
        draw.text((i*width+14,6),label,font=font,fill='#eef0ed')
    board.save(REVIEW/name)

def boards():
    for h in (720,1080):
        folders=[out/'normal/shipping'/str(h) for out in (OLD,OUT)]
        records=[read(p/'captures.json') for p in folders]
        assert all(not r['testOnly'] for r in records)
        for old,new in zip(records[0]['samples'],records[1]['samples'],strict=True):
            assert all(old[k]==new[k] for k in ('file','cameraLocal','targetLocal','rackVisible'))
            name=new['file']
            for folder,record in zip(folders,records):
                assert sha(folder/name)==record['images'][name]
            if h==720 and name in ('locker-closed.png','locker-open-stock.png'):
                make_strip('compare-'+name,[
                    ('MAIN744　原台板上放置抽屉',folders[0]/name),
                    ('MAIN745　原台面换成备件台，支架居中、屏幕在前',folders[1]/name)],1280)
    make_strip('grey-three-views.png',[
        ('拉出　前侧斜视',OUT/'grey/01-open-front.png'),
        ('取件后　正上方',OUT/'grey/02-plan-empty.png'),
        ('拉出　后侧斜视',OUT/'grey/03-rear.png')],640)

def record_installation():
    done=read(OUT/'desktop-installation.json')
    assert done['version']==745 and read(OUT/'normal/acceptance-verified.json')['passed']
    title='## MAIN745 · 红隼 C-02 备件台替换原台面'
    body=('备件台沿用原台面 45 × 65 cm 的占地与 96 cm 台面标高。收起时托座位于台面中心，'
          '朝向操作者的玻璃屏净宽 42.6 cm，左右各留 1.2 cm。拉开 26.5 cm 后可看到后方固定接液盘和线束。'
          '普通客户端 720p、1080p 各检查了收起、带芯拉出、领芯和离开后收回。桌面版 MAIN745 沿用原存档入口，保留 MAIN744 程序回退。')
    for doc in (LAB/'Docs/ArtRequests.md',LAB.parent/'Starship-Interior/docs/并行开发.md'):
        links=' · '.join('['+name+'](<'+os.path.relpath(file,doc.parent).replace(os.sep,'/')+'>)' for name,file in [
            ('收起同机位',REVIEW/'compare-locker-closed.png'),('拉出同机位',REVIEW/'compare-locker-open-stock.png'),
            ('灰模三视角',REVIEW/'grey-three-views.png'),('桌面回执',OUT/'desktop-installation.json')])
        insert_before(doc,'## MAIN744 · 红隼 C-02 一体接液盘抽屉已更新桌面',
                      title+'\n\n'+body+'\n\n'+links,identity=title)

if __name__=='__main__':
    for command in sys.argv[1:]:
        {'boards':boards,'record':record_installation}[command]()
