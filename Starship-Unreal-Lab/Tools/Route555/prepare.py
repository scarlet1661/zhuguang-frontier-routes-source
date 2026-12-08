import ast,hashlib,json,sys
from pathlib import Path
L=Path(__file__).resolve().parents[2]; E=L/'Automation/Evidence/Route555'; O=E/'normal'
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'));from Workflow import shared_markdown as md,plan
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def edit(name,pairs):
 p=L/name;s=p.read_text('utf8');back=E/'before'/name;assert not back.exists()
 for a,b in pairs:assert s.count(a)==1,(name,a);s=s.replace(a,b)
 back.parent.mkdir(parents=True,exist_ok=True);back.write_bytes(p.read_bytes());p.write_bytes(md.crlf(s));return name
def main():
 assert not O.exists()
 names=[edit('Tools/UI298/release.py',[("    config=HOST/'Config/DefaultGame.ini'",'''    if version>=555:
        # The ordinary host intentionally retains unrelated historical config.
        # Stage this exact new shader capability as well as the private material.
        key=b'r.Velocity.TemporalResponsiveness.Supported=1'
        source_engine=LAB/'Config/DefaultEngine.ini'
        assert source_engine.read_bytes().count(key)==1
        engine=HOST/'Config/DefaultEngine.ini'
        changes[engine]=engine.read_bytes()+b'\\n[/Script/Engine.RendererSettings]\\n'+key+b'\\n'
        write(OUT/'renderer-config.json',dict(sourceSHA=sha(source_engine),hostBeforeSHA=sha(engine),temporalSupport=1,scope='Only opt-in temporal responsiveness capability added to ordinary host'))
    config=HOST/'Config/DefaultGame.ini' ''')])]
 names.append(edit('Tools/Session370/capture.py',[
 ('(527,537,551,552,553,554)','(527,537,551,552,553,554,555)'),
 ('(551,552,553,554)','(551,552,553,554,555)'),
 ('(552,553,554)','(552,553,554,555)'),
 ("r.get('baseVersion') in (553,554)","r.get('baseVersion') in (553,554,555)"),
 ("if r.get('baseVersion')==554:","if r.get('baseVersion') in (554,555):"),
 ("if version in (553,554):return","if version in (553,554,555):return"),
 ('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Route555/normal').resolve(): (555, 'Route555'),"),
 ('548,549,550,551,552,553,554)','548,549,550,551,552,553,554,555)'),
 ("version in (553,554) and item.name", "version in (553,554,555) and item.name")]))
 for file in ('capture.py','finish.py'):
  s=(L/'Tools/Route554'/file).read_text('utf8').replace('Route554','Route555').replace('acceptance.verify(O,554)','acceptance.verify(O,555)').replace("task='MAIN554'","task='MAIN555'").replace('version=554','version=555').replace('Desktop MAIN554','Desktop MAIN555')
  p=Path(__file__).parent/file;assert not p.exists();p.write_bytes(s.encode())
 names=sorted(set(names)|{'Config/DefaultEngine.ini'}|{p.relative_to(L).as_posix() for p in Path(__file__).parent.glob('*.py')})
 q=plan.create(names,task='MAIN555',publish=True,impacts=['visual'],surfaces=2,baseline='Automation/Evidence/Route554/normal/static.json',scope_review='MAIN554 runtime audit correctly rejected temporalSupport=0: ordinary release stages only DefaultGame.ini and retained old host DefaultEngine.ini. Stage precisely the opted-in shader capability in host RendererSettings; all other host config retained/restored. Current C++ and native material reused. Same 1080 first, 720 only after visual improvement. No asset author change or gameplay change.')
 assert not q['fullRegression'];write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',read(L/'Automation/Evidence/Route554/normal/capture-plan.json'))
 for n in names:
  if n.endswith('.py'):ast.parse((L/n).read_bytes())
 write(O/'workflow-tests.json',dict(passed=True,syntax=True,inputHashes=q['inputs']))
 old=read(L/'Automation/Evidence/Route554/terminal/shipping/1080/phase-108.json')['presentationMetrics']
 assert next(f['instrument'] for f in old['nativeProjectionFrames'] if f['file']=='quantum-cockpit.png')['temporalSupport']==0
 write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],runtimeDisabledCapabilityRejected=True))
 write(L/'Automation/Evidence/Route554/failure-review.json',dict(passed=False,reason='Ordinary packaging omitted source DefaultEngine shader capability; runtime temporalSupport=0 assertion rejected candidate. No installation or duplicate 720 run.',fix='Stage this exact RendererSettings entry in existing ordinary host; preserve and restore unrelated config.'))
 block='''## MAIN555 · 普通封包引擎配置补接（Codex，2026-11-15）

MAIN554普通1080的运行时断言正确拒绝temporalSupport=0。根因是release.py仅更新DefaultGame.ini，继续沿用宿主旧DefaultEngine；源码配置没有进封包。现只把明确的TemporalResponsiveness能力行暂存到宿主RendererSettings，构建后恢复，不复制其它配置；原生材质/C++与背景证据复用。先1080确认数字改善，再720及发布，桌面550保持到通过。

不重跑554的720，不改或重做Claude资产、字体/布局/10Hz、全局TSR、个人档、Unity、冻结包；无OS输入窗口。失败原图、支持值0和封包遗漏分别保存在Route554，不能算通过。
'''
 for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN554 · 仪表历史拒绝功能编译开关补齐',block,identity='## MAIN555 · 普通封包引擎配置补接')
 print(q['requiredChecks'])
if __name__=='__main__':main()
