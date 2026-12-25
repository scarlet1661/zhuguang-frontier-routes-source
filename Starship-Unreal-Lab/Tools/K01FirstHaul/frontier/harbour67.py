"""ZG-FRONTIER-HARBOUR-67 启明港三联泊位进出港信号。

install(change,read,unit) 与 Tools/K01FirstHaul/frontier/install.py 同约定：
change('HangarSigns.cpp',(旧,新),...) 每段旧文本必须恰好出现一次；unit(名) 读同目录文件。
只动 WayfarerHangarSigns.cpp 四处，全是插入，不改也不删任何旧行。
要求底稿已是 297 加 66 终版（有 WFLane::HomeBay297 和 haven66）。不满足、已装过或
任一锚点不是恰好一次，都在第一次 change 之前抛 ValueError，不留半截。
撤回：从安装序列里去掉本模块即可，四处插入各自独立，旧件无改动。"""
SIGNS='HangarSigns.cpp'
UNITS=('pier_aspect.inl','pier_signals.inl','pier_runtime.inl','pier_api.inl')
LANE='namespace WFLane{int32 HomeBay297();}\n'
DAWN='UPrimitiveComponent* dawn(AWayfarerWorld& Owner,USceneComponent* Base,int Row,Shipyard* Stock,TArray<TWeakObjectPtr<UPrimitiveComponent>>& Parts){\n'
BUILT='        if(Parts.Num()-Before297!=2)return nullptr;\n    }\n'
ENTRY='bool AWayfarerWorld::InitializeHangarSigns(const TMap<FString,AActor*>& Actors)'
NEEDS=('int32 HomeBay297()','haven66(Owner,Base,PrimerStock,Parts);','const int32 Door297=WFLane::HomeBay297();',
       'struct Sister66{','void WFPresentSisterAt66(')
MARKS=('harbour67','Aspect67','Signal67','WFPresentPier67','PierSignal67')
def pairs(unit):
    body=''.join(unit(n) for n in UNITS[:3])
    return ((LANE,'#include "TimerManager.h"\n'+LANE),
            (DAWN,body+DAWN),
            (BUILT,BUILT+'    if(Row==1)harbour67(Owner,Base,PrimerStock,Piece,Door297);\n'),
            (ENTRY,unit(UNITS[3])+ENTRY))
def check(text,rows):
    """安装前的全部校验。返回空表示可装。"""
    faults=[]
    for m in MARKS:
        if m in text:faults.append('harbour67 is already installed (%s)'%m)
    for n in NEEDS:
        if text.count(n)<1:faults.append('base is not 297 with locks66: missing %s'%n[:48])
    for i,(old,new) in enumerate(rows):
        k=text.count(old)
        if k!=1:faults.append('anchor %d occurs %d times: %s'%(i,k,old.strip()[:56]))
        if not new.strip() or old not in new:faults.append('change %d would remove existing text'%i)
    return faults
def install(change,read,unit):
    text=read('Wayfarer'+SIGNS)
    rows=pairs(unit)
    for n in UNITS:
        if not unit(n).strip():raise ValueError('harbour67 unit is empty: '+n)
    faults=check(text,rows)
    if faults:raise ValueError('harbour67 refused: '+'; '.join(faults))
    change(SIGNS,*rows)
