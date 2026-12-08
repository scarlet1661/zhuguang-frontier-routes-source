from pathlib import Path
p=Path(__file__).parent/'candidate/Private/WayfarerManufacturing.cpp'
s=p.read_text('utf-8')
def change(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a));s=s.replace(a,b)
change('bool Occupied(const Map& E)', '''bool OwnedJump(const Map& E)
{
    for(auto V:WFFleet::EquipmentRows(E)){const auto R=V->AsObject();
        if(S(R,"kind")==TEXT("module_fit")&&S(R,"recipe")==TEXT("jump_core_v1"))return true;}
    return false;
}
bool Occupied(const Map& E)''')
change('Map StartEntry(const Map& E)\n{', '''Map StartEntry(const Map& E,const FString& Recipe)
{
    if(!In(Recipe,{"cold_chain_v1","jump_core_v1"}))return nullptr;
    const bool Jump=Recipe==TEXT("jump_core_v1");
    const int Qty=Jump?JumpInput:Input,Price=Jump?JumpFee:Fee,Time=Jump?JumpCycles:Cycles;''')
change('ProcessingOccupied(E)||WFShipProfile::OwnedCold(E)||','ProcessingOccupied(E)||(Jump?OwnedJump(E):WFShipProfile::OwnedCold(E))||')
change('Cycle>MAX_int32-Cycles||I(Parts,"units")<Input','Cycle>MAX_int32-Time||I(Parts,"units")<Qty')
change('int64(I(Parts,"cost"))*Input','int64(I(Parts,"cost"))*Qty')
change('Cost>MAX_int32-Fee','Cost>MAX_int32-Price')
change('{"recipe","cold_chain_v1"},{"port","haven"},\n        {"cycle",Cycle},{"ready_cycle",Cycle+Cycles},{"input_units",Input},{"input_cost",Cost},{"fee",Fee},{"delta",-Fee}', '{"recipe",Recipe},{"port","haven"},\n        {"cycle",Cycle},{"ready_cycle",Cycle+Time},{"input_units",Qty},{"input_cost",Cost},{"fee",Price},{"delta",-Price}')
change('const auto J=M(Book(E),"job");\n    if(!Occupied(E)||I(J,"id")!=JobId||WFShipProfile::OwnedCold(E)', 'const auto J=M(Book(E),"job");const auto Recipe=S(J,"recipe");const bool Jump=Recipe==TEXT("jump_core_v1");\n    if(!Occupied(E)||!In(Recipe,{"cold_chain_v1","jump_core_v1"})||I(J,"id")!=JobId||(Jump?OwnedJump(E):WFShipProfile::OwnedCold(E))')
change('{"recipe","cold_chain_v1"},{"port","haven"},\n        {"cycle",I(M(E,"market"),"cycle")},{"from",WFShipProfile::Current(E)},{"to","cold_chain"}', '{"recipe",Recipe},{"port","haven"},\n        {"cycle",I(M(E,"market"),"cycle")},{"from",WFShipProfile::Current(E)},{"to",Jump?"jump_core":"cold_chain"}')
change('Start?StartEntry(E):','Start?StartEntry(E,S(Entry,"recipe")):')
change('I(Parts,"units")-Input','I(Parts,"units")-I(Entry,"input_units")')
change('Map Quote(const Map& D)\n{\n    const auto E=M(D,"economy");', '''Map Quote(const Map& D,const FString& Recipe)
{
    if(!In(Recipe,{"cold_chain_v1","jump_core_v1"}))return Reject("无法识别制造配方。");
    const bool Jump=Recipe==TEXT("jump_core_v1");
    const int Qty=Jump?JumpInput:Input,Price=Jump?JumpFee:Fee;
    const auto E=M(D,"economy");''')
change('if(WFFleet::Model(E)!=TEXT("kestrel_k01"))','if(!Jump&&WFFleet::Model(E)!=TEXT("kestrel_k01"))')
change('if(WFShipProfile::OwnedCold(E))return Reject("已拥有冷链组件。");','if(Jump?OwnedJump(E):WFShipProfile::OwnedCold(E))return Reject(Jump?"本船已安装跃迁核心。":"已拥有冷链组件。");')
change('if(I(M(M(E,"hold"),"parts"),"units")<Input)return Reject("需要自备 4 U 工程配件。");','if(I(M(M(E,"hold"),"parts"),"units")<Qty)return Reject(Jump?"需要自备 8 U 工程配件。":"需要自备 4 U 工程配件。");')
change('if(I(D,"credits")<Fee)return Reject("制造费不足，需要 150 CR。");','if(I(D,"credits")<Price)return Reject(Jump?"制造费不足，需要 600 CR。":"制造费不足，需要 150 CR。");')
change('const auto Event=StartEntry(E);','const auto Event=StartEntry(E,Recipe);')
change('{"price",Fee},{"revision"','{"price",Price},{"revision"')
change('{"recipe","cold_chain_v1"},{"port","haven"},{"remaining",Remaining}','{"recipe",Get(J,"recipe")},{"port","haven"},{"remaining",Remaining}')
change('S(R,"kind").StartsWith(TEXT("module_"))&&Number(Get(R,"rules"))&&N(R,"rules")>1', 'S(R,"kind").StartsWith(TEXT("module_"))&&((Number(Get(R,"rules"))&&N(R,"rules")>1)||!In(S(R,"recipe"),{"cold_chain_v1","jump_core_v1"}))')
p.write_text(s,encoding='utf-8',newline='\n')
print('Manufacturing second recipe added; legacy cold recipe values retained')
