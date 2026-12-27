"""Compile the real gesture gate against threshold, exit and ownership vectors."""
from pathlib import Path
import subprocess, tempfile, os
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]/'Automation/Evidence/K01FirstHaul'
IN="""
#include <cassert>
#include <cstdio>
#include <limits>\n#include <initializer_list>
using int32=int;
using uint32=unsigned;
const int INDEX_NONE=-1;
"""
OUT="""
int main(){
  int count=0;
  for(int threshold: {1,2,4,5,8,16,32}){
    for(int scale: {-1,1}){
      for(int who: {0,8}){
        FDeckPress334 s;
        assert(!s.Owns(who,39));
        s.Begin(who,39,402,215,threshold*threshold);
        assert(!s.Owns(1,39)&&!s.Owns(who,40)&&s.Owns(who,39));
        assert(s.Check(402+scale*(threshold-.25),215,true));
        assert(!s.Check(402+scale*threshold,215,true));
        assert(!s.Check(402,215,true));
        s.Reset(); assert(!s.Owns(who,39));
        s.Begin(who,39,402,215,threshold*threshold);
        assert(!s.Check(402,215,false)&&!s.Check(402,215,true));
        s.Begin(who,39,402,215,threshold*threshold);
        assert(!s.Check(402+scale*.75*threshold,215+scale*.75*threshold,true));
        s.Begin(who,39,402,215,threshold*threshold);
        assert(!s.Check(402,std::numeric_limits<double>::quiet_NaN(),true));
        s.Begin(who,39,402,215,threshold*threshold);
        assert(s.Check(402,215,true));
        ++count;
      }
    }
  }
  printf("%d",count);
}
"""
def boundaries():
    pf=Path(os.environ['ProgramFiles(x86)'])
    vs=sorted((pf/'Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC').glob('*/bin/Hostx64/x64/cl.exe'))[-1].parents[3]
    sdk=pf/'Windows Kits/10'
    v=sorted((sdk/'Include').glob('*/ucrt/math.h'))[-1].parents[1].name
    cl=vs/'bin/Hostx64/x64/cl.exe'
    inc=[vs/'include',sdk/'Include'/v/'ucrt',sdk/'Include'/v/'shared',sdk/'Include'/v/'um']
    libs=[vs/'lib/x64',sdk/'Lib'/v/'ucrt/x64',sdk/'Lib'/v/'um/x64']
    with tempfile.TemporaryDirectory(dir=ROOT,prefix='press-probe-')as tmp:
        f=Path(tmp)
        (f/'check.cpp').write_text(IN+(HERE/'press334.inl').read_text(encoding='utf-8')+OUT,'utf8')
        opts=dict(cwd=f,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW)
        subprocess.run([cl,'/nologo','/MT','/std:c++20','/utf-8','/EHsc',*('/I'+str(a) for a in inc),
            'check.cpp','/link',*('/LIBPATH:'+str(a)for a in libs)],check=True,**opts)
        result=subprocess.check_output([f/'check.exe'],**opts).decode('ascii')
    assert not f.exists()
    assert result=='28'
    print("28 ownership and travel groups passed")
if __name__=="__main__":boundaries()
