"""Adapt the already-used native/ordinary asset lane to the twelve tool parts."""
from prepare import L,E,read,write
import ast,sys
D=__import__('pathlib').Path(__file__).parent;old=L/'Tools/Workbay594'
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def save(name,s):
    p=D/name
    if p.exists():
        assert p.read_bytes()==s.encode(),name
        return
    if p.suffix=='.py':ast.parse(s)
    p.write_bytes(s.encode())
def adapt(name):return (old/name).read_text('utf8').replace('Workbay594','ServiceTools598').replace('workbay594','serviceTools598').replace('Inspection594/Workbay','Inspection598/ServiceTools').replace('WF594','WF598')
s=adapt('native.py')
s=s.replace("F='/Game/Wayfarer/Inspection598/ServiceTools'","F='/Game/Wayfarer/Inspection598/ServiceTools'")
s=s.replace("('BaseColor','BaseColor',u.TextureCompressionSettings.TC_DEFAULT,True),('Normal','Normal',u.TextureCompressionSettings.TC_NORMALMAP,False),('ORM','ORM',u.TextureCompressionSettings.TC_MASKS,False)","('BC','BaseColor',u.TextureCompressionSettings.TC_DEFAULT,True),('ORM','ORM',u.TextureCompressionSettings.TC_MASKS,False)")
s=s.replace("'T_D03_WorkbayB_'","'T_K0103_Tools_'").replace("T_D03_WorkbayB_","T_K0103_Tools_").replace('MI_D03_WorkbayB','MI_K0103_ToolSteel')
s=s.replace("[('BaseColor','BaseColor'),('Normal','Normal'),('ORM','ORM')]","[('BC','BaseColor'),('ORM','ORM')]")
s=rep(s,"    for k in ('RoughnessScale','MetallicScale'):","    edit.set_material_instance_texture_parameter_value(mi,'Normal',u.load_asset('/Engine/EngineMaterials/FlatNormal'))\n    for k in ('RoughnessScale','MetallicScale'):")
s=s.replace("==2048","==1024").replace("==['MI_K0103_ToolSteel']","==['mat_0026']")
save('native.py',s)
s=adapt('import_native.py').replace("==19","==15").replace("'15 meshes /3 LODs, 3 WorkbayB textures and private MI imported/reopened; production unchanged.'","'12 tools /3 LODs, 2 textures and private MI imported/reopened; production unchanged.'")
save('import_native.py',s)
s=adapt('verify_native.py').replace('60 LOD/source readbacks','48 LOD/source readbacks');save('verify_native.py',s)
for name in ('observer.inl','check_frames.py'):
    s=adapt(name).replace('WorkbayBasis594','ServiceToolsBasis598').replace('WFWorkbay594','WFServiceTools598').replace('exact 15 visual replacements','exact 12 visual replacements').replace('Parts.Num()==15','Parts.Num()==12').replace('==15','==12')
    save(name,s)
# Contact validation was run against the installed P3 clips, with original-solid
# containment protecting unchanged surroundings. Do not run a second equivalent
# generic proximity test whose open-tube classifier changes inherited contacts.
cpu=read(E/'cpu.json');a=read(E/'author-check.json')
write(E/'contacts.json',dict(passed=a['pass'],method='Read-only original-solid containment, original/candidate contacts, installed P3 clip clearance and all three LODs in tk_check.py',source=cpu['authorCheck'],pairs=a['clearance'],lods=a['lodClearance'],outsideSourceSolidMaxCm=max(x['outsideSourceSolidCm'] for x in a['files'].values()),limits='Author checker does not claim continuous dynamic collision; these are static visual NoCollision tools within original solids. Native source/candidate coordinates verified separately.'))
sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
q=plan.create([p.relative_to(L).as_posix() for p in D.glob('*') if p.is_file()],task='MAIN598',test_only=True,impacts=['audit','visual'],surfaces=2,scope_review='MAIN595 12 static tools, original-solid contained geometry,36 LODs and private2 textures/MI; no gameplay. Isolated native/reopen then one720 benefit gate,1080 only if useful. No P4/light/wheel rework.')
write(E/'scope-plan.json',q)
block='''## MAIN598 · 四把维修工具候选验收（Codex，2026-11-17）

MAIN595已冻结交齐：candidate-p0（63ae9329，69文件含清单），12件/36FBX，4064/2240/960三角；2张1024与1私有MI。冻结身份、当前源件/原生SHA/装配、逐FBX作者只读几何/UV/法线/原实体包容及现装P3夹具关系已复核通过。开始隔离原生导入与重开，不覆盖正式资产；证据ServiceTools598。

主项两试用完；叉头/杆/尾环改宽面、内凹槽和收边。阀轮备用一次无正常收益已停止，不要求再试。后续只验12件新增风险、混合原点、三LOD实际法线切线和普通rear/board两站位；720有收益才1080与桌面。作者CPU比游戏明显更亮，不能以CPU图替代接入结论。灯光/曝光/已验柜泵板框/碰撞/个人档/Unity/冻结包保持，当前桌面MAIN594。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.insert_before(p,'## MAIN597 ·',block,identity='## MAIN598 ·')
print('MAIN598 native scripts prepared; existing lane reused, counts and slots fixed to this package.')
