"""Show a lot's manufacturing trail without changing materials, saved state or turn rules."""
def one(t,k,v):
    if t.count(k)!=1:raise ValueError("unexpected rack implementation: "+k)
    return t.replace(k,v)
def install(change,read,unit):
    # Reuse the real allocator including holes left by sales of other cargo.
    # Tracking is parallel to the goods array, never by arrival date or by price.
    rack=unit('stock_flow308.inl').strip()
    assert rack in read("WayfarerCargo.cpp")
    rack=one(rack,'if(Empty==INDEX_NONE)Slots.Add(Good);','if(Empty==INDEX_NONE){Slots.Add(Good);labels.Add(origin);}')
    rack=one(rack,'else Slots[Empty]=Good;', 'else{Slots[Empty]=Good;labels[Empty]=origin;}')
    rack=one(rack,'Slots[K].Empty();break;', 'if(match)take(labels[K]);labels[K]=0;Slots[K].Empty();break;')
    body=one(unit('origin350.inl'),'/* TradeCells 308 */',rack)
    key='#include "WayfarerManufacturing446.inl"'
    change('Workbench298.inl',
        (key,key+'\n'+body+unit('workshop350.inl')),
        ('else Factory348(Mid,Right);','else Workshop350(Mid,Right);'),
        ('if(Cold)Row298(Detail,TEXT("设备占位"),TEXT("4 U"));',
         '''if(Cold)Row298(Detail,TEXT("设备占位"),TEXT("4 U"));
        if(Cold&&Owned&&G.Session.Dock()==TEXT("haven")){
            BenchAction(TEXT("refit:history"),TEXT("查看组件履历"),[this](){FactoryProduct446=TEXT("module");DockPage(TEXT("factory"));Rebuild();},true);
        }'''))
