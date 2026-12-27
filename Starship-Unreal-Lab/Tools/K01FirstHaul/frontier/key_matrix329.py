"""Compile the selected binding table against a tiny in-memory key/file adapter.
This covers resolver and parser boundaries, not OS keyboard or Slate routing.
"""
from pathlib import Path
import os,re,subprocess,tempfile,hashlib,sys,json
LAB=Path(__file__).resolve().parents[3]
EV=LAB/'Automation/Evidence/K01FirstHaul'
ADAPTER=r'''
#include <string>
#include <algorithm>
#include <map>
#include <vector>
#include <cwctype>
#include <iostream>
#include <cassert>
#define TEXT(x) L##x
using TCHAR=wchar_t;using int32=int;
constexpr int INDEX_NONE=-1;
template<class A>struct TArray:std::vector<A>{
 using std::vector<A>::vector;
 int Num()const{return (int)this->size();}
 int Find(const A&a)const{auto i=std::find(this->begin(),this->end(),a);return i==this->end()?-1:(int)(i-this->begin());}
 bool Contains(const A&a)const{return Find(a)!=-1;}
 bool IsValidIndex(int i)const{return i>=0&&i<Num();}
 template<class P>const A*FindByPredicate(P p)const{for(auto& a:*this)if(p(a))return &a;return nullptr;}
 void Add(A a){this->push_back(a);}
};
struct FString:std::wstring{
 using std::wstring::wstring;FString()=default;FString(const std::wstring&b):std::wstring(b){}
 int Len()const{return(int)size();}bool IsEmpty()const{return empty();}
 void Empty(){clear();}const TCHAR* operator*()const{return c_str();}
 FString Left(int n)const{return substr(0,n);}FString Mid(int a,int n=-1)const{return substr(a,n);}
 bool EndsWith(const FString&x)const{return ends_with(x);}
 void ParseIntoArray(TArray<FString>&a,const TCHAR*s,bool)const{
    size_t n=0,j;do{j=find(s,n);a.Add(substr(n,j-n));n=j+1;}while(j!=npos);}
};
template<class K,class V>struct TMap:std::map<K,V>{
 bool IsEmpty()const{return this->empty();}
 const V*Find(const K&k)const{auto i=this->find(k);return i==this->end()?nullptr:&i->second;}
 void Reset(){this->clear();}void Add(K k,V v){(*this)[k]=v;}
};
struct FKey{FString name;bool operator==(const FKey&k)const{return name==k.name;}
 FKey GetFName()const{return *this;}FString ToString()const{return name;}};
struct FChar{static bool IsWhitespace(TCHAR c){return iswspace(c)||c==0x3000;}};

namespace FPaths{FString GetPath(const FString& p){return p.substr(0,p.rfind(L"/"));}FString ProjectSavedDir(){return L"test/";}FString ConvertRelativePathToFull(FString x){return x;}FString Combine(FString x,FString y){return x+y;}}
bool fail=false;
std::map<FString,FString> mem;
struct IFileManager{
 static IFileManager&Get(){static IFileManager file;return file;}
 bool DirectoryExists(FString){return true;}bool MakeDirectory(FString,bool){return true;}
 bool IsReadOnly(FString){return false;}bool FileExists(FString p){return mem.contains(p);}
 size_t FileSize(FString p){return mem.at(p).size();}
 bool Move(FString p,FString t,bool,bool,bool,bool){if(fail)return false;mem[p]=mem.at(t);mem.erase(t);return true;}
 void Delete(FString p,bool,bool,bool){mem.erase(p);}
};
struct FFileHelper{
 enum class EEncodingOptions{ForceUTF8WithoutBOM};
 static bool LoadFileToString(FString&v,FString p){if(!mem.contains(p))return false;v=mem.at(p);return true;}
 static bool SaveStringToFile(FString v,FString p,EEncodingOptions){mem[p]=v;return true;}
};
'''
MAIN=r'''
int main(){
 using namespace WFKeys329;
 const auto def=Defaults();assert(def.Num()==12&&Candidates().Num()==28);
 int taken=0,success=0;FString err;
 for(int i=0;i<12;i++)for(FKey k:Candidates()){
    assert(Set(-1,EKeys::Invalid,err));
    bool conflict=def.Contains(k)&&def[i]!=k;
    assert(Set(i,k,err)==!conflict);
    if(conflict)++taken;else ++success;
    FBindingTable again;again.Read();
    assert(!again.Invalid&&again.Active==Local().Active);
    for(int j=0;j<12;j++)assert(Logical(again.Active[j])==def[j]);
    if(!conflict&&def[i]!=k) assert(Logical(def[i])==EKeys::Invalid);
 }
 assert(taken==132&&success==204);
 assert(Set(-1,EKeys::Invalid,err));
 assert(!Set(0,EKeys::W,err));
 assert(Set(0,EKeys::G,err)&&Set(5,EKeys::E,err)&&Set(4,EKeys::X,err)&&Set(9,EKeys::K,err));
 assert(Cap(L"E")==L"G"&&Cap(L"F2")==L"K");
 assert(Display(L"按 C 继续")==L"按 X 继续");
 assert(Display(L"X  减速")==L"E  减速");
 assert(Display(L"进入船内 · E")==L"进入船内 · G");
 assert(Display(L"空船启航   C")==L"空船启航   X");
 assert(Display(L"查看作业   F2")==L"查看作业   K");
 assert(Display(L"X 手动　C 导航")==L"E 手动　X 导航");
 assert(Display(L"冷却泵 C-02 2–8 °C 54 CR/U E04 55 C-03")==L"冷却泵 C-02 2–8 °C 54 CR/U E04 55 C-03");
 auto copy=mem;fail=true;assert(!Set(0,EKeys::L,err)&&mem==copy&&Cap(L"E")==L"G");fail=false;
 for(auto raw:{L"",L"K01-1|G",L"K01-1|E|E|M|J|C|X|V|R|F1|F2|F3|H",L"K01-1|W|F|M|J|C|X|V|R|F1|F2|F3|H",L"K01-2|E|F|M|J|C|X|V|R|F1|F2|F3|H"}){
    mem[Location()]=raw;FBindingTable bad;bad.Read();assert(bad.Invalid&&bad.Active==def&&mem[Location()]==raw);
 }
 std::cout<<success<<' '<<taken<<' '<<5;
}'''
def run(n):
    assert __debug__ and re.fullmatch('[0-9]{3}',n)
    src=(EV/('crossing'+n+'-play/selection/WayfarerCharacter.cpp')).read_text(encoding='utf-8-sig')
    body=Path(__file__).with_name('keys329.inl').read_text(encoding='utf-8-sig').strip()
    assert src.count(body)==1
    body=body[body.index('namespace WFKeys329'):]
    keys=sorted(set(re.findall(r'EKeys::([A-Za-z0-9]+)',body+MAIN)))
    enum='namespace EKeys{'+''.join('const FKey '+k+'{L"'+k+'"};\n'for k in keys)+'}\n'
    source=ADAPTER+enum+body+'\n'+MAIN
    pf=Path(os.environ['ProgramFiles(x86)'])
    vs=sorted((pf/'Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC').glob('*/bin/Hostx64/x64/cl.exe'))[-1].parents[3]
    sdk=pf/'Windows Kits/10'
    v=sorted((sdk/'Include').glob('*/ucrt/math.h'))[-1].parents[1].name
    cl=vs/'bin/Hostx64/x64/cl.exe'
    inc=[vs/'include',sdk/'Include'/v/'ucrt',sdk/'Include'/v/'shared',sdk/'Include'/v/'um']
    libs=[vs/'lib/x64',sdk/'Lib'/v/'ucrt/x64',sdk/'Lib'/v/'um/x64']
    with tempfile.TemporaryDirectory(dir=EV,prefix='keys-')as tmp:
        p=Path(tmp);(p/'test.cpp').write_text(source,'utf8')
        opts=dict(cwd=p,timeout=45,creationflags=subprocess.CREATE_NO_WINDOW)
        subprocess.run([cl,'/nologo','/MT','/std:c++20','/utf-8','/EHsc',*('/I'+str(a) for a in inc),
            'test.cpp','/link',*('/LIBPATH:'+str(a)for a in libs)],check=True,**opts)
        assert subprocess.check_output([p/'test.exe'],**opts)==b'204 132 5'
    print(json.dumps(dict(version=n,assignments=204,clashes=132,invalid=5,writeFailure=True,remappedLabels=True,isolated=True,body=hashlib.sha256(body.encode()).hexdigest())))
if __name__=='__main__':run(*sys.argv[1:])
