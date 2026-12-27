"""T0006: exact LoadZone stroke output at 720p scale and final-frame visual checks.
Never touches the live client, user settings or game saves. Simulations use
the installed engine's shader matrices without copying engine assets into git.
"""
from pathlib import Path
import sys,math,re,json,subprocess,tempfile,os,hashlib
from PIL import Image,ImageDraw,ImageFont
import numpy as np
HERE=Path(__file__).resolve().parent
LAB=HERE.parents[2]
ROOT=LAB/'Automation/Evidence/K01FirstHaul'
TEST=ROOT/'tests'
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):return json.loads(f.read_text(encoding='utf-8-sig'))
def matrices():
    u=Path(read(ROOT/'crossing330-play/inputs.json')['engine']['root'])/'Shaders/Private/ColorDeficiency.ush'
    src=u.read_text(encoding='utf-8-sig')
    assert 'mul(Mat, SourceRGB)'in src and 'ColorVisionDeficiencySeverity * 3'in src
    out=[np.eye(3),np.array([[.2126,.7152,.0722]]*3)]
    for name in ('Protanomaly','Deuteranomaly'):
        table=src.split('float3 RGB_2_'+name+'[',1)[1].split('};',1)[0]
        vals=np.asarray([[float(i)for i in row.split(',')]for row in re.findall(r'float3\(([^)]+)\)',table)])
        assert vals.shape==(33,3) and np.allclose(vals[:3],np.eye(3))
        m=vals[-3:]
        assert np.all(np.abs(m.sum(axis=1)-1)<.00002)
        out.append(m)
    return digest(u),out
def simulated(img,m):
    rgb=np.array(img.convert('RGB'),dtype=np.float32)/255
    light=np.where(rgb<.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    t=np.clip(light@m.T.astype('float32'),0,1)
    return Image.fromarray(np.rint(255*np.where(t<.0031308,12.92*t,1.055*t**(1/2.4)-.055)).astype('uint8'))
IN=r'''
#include <cstdio>
#include <algorithm>
#include <initializer_list>
struct PV{float x,y;};
struct Q {int X,Y,Z;};
namespace FMath{using std::clamp;int Clamp(int a,int b,int c){return clamp(a,b,c);}}
enum class EPrismInk {LoadZone};
int mark(float w,float h,float Reading,Q Terminal,bool Live) {
 constexpr auto Scene=EPrismInk::LoadZone;
 constexpr int z=0,fire=1,lead=2,salt=3,ice=4,coal=5;
 auto line=[](float x,float y,float a,float b,int c,float o,float p){
   std::printf("%.3f %.3f %.3f %.3f %d %.3f %.3f\n",x,y,a,b,c,o,p);
 };
 auto path=[&](std::initializer_list<PV> list,int c,float o,float p){
   auto a=*list.begin();
   for(auto t=list.begin()+1;t!=list.end();++t){line(a.x,a.y,t->x,t->y,c,o,p);a=*t;}
 };
'''
OUT=r'''
 return 0;
}
int main(){
  for(int width:{144,199,254})for(auto mode:{0,1,2,3,4,5,6}){
    std::printf("# %d %d\n",width,mode);
    Q cells[7]={{0,0,0},{0,0,8},{0,8,0},{8,0,0},{8,0,8},{3,2,1},{4,4,0}};
    if(mark(float(width),17,8,cells[mode],mode==4)!=3)return 3;
  }
}
'''
def strokes():
    pf=Path(os.environ['ProgramFiles(x86)'])
    vs=sorted((pf/'Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC').glob('*/bin/Hostx64/x64/cl.exe'))[-1].parents[3]
    sdk=pf/'Windows Kits/10'
    v=sorted((sdk/'Include').glob('*/ucrt/math.h'))[-1].parents[1].name
    cl=vs/'bin/Hostx64/x64/cl.exe'
    inc=[vs/'include',sdk/'Include'/v/'ucrt',sdk/'Include'/v/'shared',sdk/'Include'/v/'um']
    libs=[vs/'lib/x64',sdk/'Lib'/v/'ucrt/x64',sdk/'Lib'/v/'um/x64']
    with tempfile.TemporaryDirectory(dir=ROOT,prefix='slot-ink-')as tmp:
        f=Path(tmp)
        (f/'check.cpp').write_text(IN+(HERE/'slot_ink333.inl').read_text(encoding='utf-8')+OUT,'utf8')
        opts=dict(cwd=f,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW)
        subprocess.run([cl,'/nologo','/MT','/std:c++20','/utf-8','/EHsc',*('/I'+str(a) for a in inc),
            'check.cpp','/link',*('/LIBPATH:'+str(a)for a in libs)],check=True,**opts)
        result=subprocess.check_output([f/'check.exe'],**opts).decode('ascii')
    assert not f.exists()
    items={}
    for l in result.splitlines():
        if l.startswith('#'):
            key=tuple(map(int,l.split()[1:]));items[key]=[]
        else:items[key].append(tuple(map(float,l.split())))
    assert len(items)==21
    return items
def paint(w,edges):
    scale=8
    dst=Image.new('RGB',(w*scale,17*scale),(24,27,33))
    d=ImageDraw.Draw(dst)
    shades=['000000','ff8554','b0b1bb','f9f7f2','adcec6','101216']
    for x,y,u,v,c,o,p in edges:
        col=tuple(round(a*o+b*(1-o))for a,b in zip(bytes.fromhex(shades[int(c)]),(24,27,33)))
        assert min(x,u)>=0 and max(x,u)<=w and min(y,v)>=0 and max(y,v)<=17
        d.line((x*scale,y*scale,u*scale,v*scale),fill=col,width=round(p*scale))
    return dst.resize((round(w*2/3),11),Image.Resampling.LANCZOS)
def font(sz,b=False):return ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/('msyhbd.ttc' if b else 'msyh.ttc')),sz)
def study(folder):
    h,views=matrices()
    items=strokes()
    test=Image.new('RGB',(1010,437),'#0e151e')
    d=ImageDraw.Draw(test)
    d.text((23,15),'货位  /  720p  形状校样',font=font(24,True),fill='#f5f8f9')
    d.text((576,21),'生产图元离线绘制    ·    非客户端画面',font=font(18),fill='#adc6d8')
    checks=[]
    for j,(view,kind) in enumerate(zip(views,['常规','灰度','红色觉模拟','绿色觉模拟'])):
        d.text((189+j*204,75),kind,font=font(16),fill='#c8d6e2')
        for w in [144,199,254]:
            seen=[]
            for k,title in enumerate(['空位','试装','预留 / 待取','在位','试卸','混合','部分到位']):
                area=simulated(paint(w,items[w,k]),view)
                if w==254:
                    y=122+41*k
                    if not j:d.text((25,y-7),title,font=font(17),fill='#edf1f6')
                    test.paste(area,(189+j*204,y))
                pixels=np.asarray(area.convert('L'))
                seen.append(pixels)
            ink=[a>95 for a in seen]
            assert len({b.tobytes()for b in ink})==len(ink)
            assert ink[3].mean()>.46 and ink[0].mean()<.22
            for k in range(8):
                middle=int((k+.5)*ink[0].shape[1]/8)
                assert ink[3][5,middle]and not ink[2][5,middle]and not ink[1][5,middle]
                assert ink[2][:4,middle].any() and ink[2][-4:,middle].any()
            checks.append([j,w,len(ink)])
    assert folder.parent==TEST and folder.resolve()==folder
    folder.mkdir(exist_ok=False)
    test.save(folder/'ink.png')
    row=dict(body=digest(HERE/'slot_ink333.inl'),ue59=h,strokeCases=checks,client=False,realPlayers=0)
    (folder/'study.json').write_text(json.dumps(row,indent=2),'utf8')
    print('stroke variants',sum(k[-1]for k in checks),digest(folder/'ink.png')[:12])
if __name__=='__main__' and len(sys.argv)==2:
    assert __debug__ and re.fullmatch('slots[0-9]{3}-study',sys.argv[1])
    study(TEST/sys.argv[1])
