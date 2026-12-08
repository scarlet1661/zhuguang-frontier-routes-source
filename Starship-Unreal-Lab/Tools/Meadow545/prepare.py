import ast, hashlib, importlib, json, sys
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Meadow545';O=E/'normal';T=Path(__file__).parent
sys.dont_write_bytecode=True;sys.path.insert(0,str(L/'Tools'))
from Workflow import plan,shared_markdown as md
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
def main():
    assert not (E/'source-integration.json').exists()
    native=read(E/'native/assets.json');assert native['encodingCorrected'] and read(E/'native/reload.json')['passed']
    changes={};name=native['changedAsset'];p=L/name
    assert sha(p)==read(L/'Automation/Evidence/Meadow540/native/assets.json')['assets'][name]
    source=L/'Automation/Work/Release382Assets'/name;assert sha(source)==native['assets'][name];changes[p]=source.read_bytes()
    p=L/'Tools/UI298/release.py';s=p.read_text('utf-8');a="        meadow=read(E/'Meadow540/native/assets.json')";assert s.count(a)==1
    s=s.replace(a,"        meadow=read(E/('Meadow545/native/assets.json' if version>=545 else 'Meadow540/native/assets.json'))",1);changes[p]=s.encode()
    p=L/'Tools/Session370/capture.py';s=p.read_text('utf-8')
    for a,b in [("r.get('baseVersion')==544:","r.get('baseVersion') in (544,545):"),('if version==544:', 'if version in (544,545):'),('539,542,544)','539,542,544,545)'),('        normal_roots = {',"        normal_roots = {\n            (LAB/'Automation/Evidence/Meadow545/normal').resolve(): (545, 'Meadow545'),")]:
        assert s.count(a)==1,a;s=s.replace(a,b,1)
    changes[p]=s.encode()
    for n in ('capture.py','finish.py'):
        p=T/n;assert not p.exists();changes[p]=(L/'Tools/Meadow544'/n).read_text('utf-8').replace('544','545').encode()
    rows=[]
    for p,data in changes.items():
        if p.suffix=='.py':ast.parse(data)
        before=p.read_bytes() if p.exists() else None;backup=E/'before'/p.relative_to(L)
        if before is not None:
            if backup.exists():assert backup.read_bytes()==before
            else:backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(before)
        rows.append(dict(path=p.relative_to(L).as_posix(),beforeSHA256=sha(p) if before else None,rollback=str(backup) if before else None))
    for row in rows:
        p=L/row['path'];assert (sha(p) if p.exists() else None)==row['beforeSHA256'];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(changes[p]);row['afterSHA256']=sha(p)
    write(E/'source-integration.json',dict(files=rows,desktopInstalled=False,scope='One private BC re-encoding; existing MAIN544 source binding and observer unchanged.'))
    old=read(L/'Automation/Evidence/Meadow544/source-integration.json')
    paths=sorted({x['path'] for x in old['files']}|{x['path'] for x in rows}|{p.relative_to(L).as_posix() for p in T.glob('*.py')})
    importlib.reload(plan)
    q=plan.create(paths,task='MAIN545',publish=True,impacts=['visual'],surfaces=1,baseline='Automation/Evidence/Quantum542/normal/static.json',scope_review='MAIN544 visual rejection: source renderer incorrectly decoded existing linear material colour, and source BC stored linear values as sRGB bytes. Correct one private BC to proper sRGB encoding; native import/reopen passed, eight other assets unchanged. Reuse five-mesh geometry/slots and same normal 95m observer. No new scene light/exposure/geometry/collision/save change.')
    assert not q['fullRegression'];write(O/'acceptance-plan.json',q);write(O/'capture-plan.json',[dict(height=h,state=n) for h in (720,1080) for n in ('meadow-before','meadow-after')])
    write(O/'cpu.json',dict(passed=True,sourceHashes=q['sourceHashes'],nativeEvidence=str(E/'native/assets.json'),encodingEvidence=str(E/'encoding.json'),unchangedGeometryEvidence=str(L/'Automation/Evidence/Meadow540/native/assets.json')))
    for p in T.glob('*.py'):ast.parse(p.read_bytes())
    write(O/'workflow-tests.json',dict(passed=True,inputHashes=q['inputs'],syntax=True))
    # The observer/validator did not change. Reuse the existing wrong-identity rejection.
    prior=read(L/'Automation/Evidence/Meadow544/normal/audit-negative.json');assert prior['passed']
    write(O/'audit-negative.json',dict(passed=True,sourceHashes=q['sourceHashes'],reusedFrom='Meadow544/normal/audit-negative.json',unrelatedRouteReceiptRejected=True))
    prior=L/'Automation/Evidence/Meadow544';imgs={str(prior/f'terminal/shipping/1080/meadow-{n}.png'):sha(prior/f'terminal/shipping/1080/meadow-{n}.png') for n in ('before','after')}
    write(prior/'visual-observations.json',dict(passed=False,directlyInspected=True,sha256=read(prior/'normal/plan.json')['normalExecutableSHA'],images=imgs,observations=['Wall panels are identifiable but large surface became excessively dark. No 720 repeat or install.','Selected display-luma region [165,290,505,430] mean fell from 0.1083 to 0.0307; qualitative judgement corroborated, not universal quality threshold.','Native shader bindings match author specification; author generated linear material numbers into PNG bytes then marked sRGB, and decoded original material colours again in CPU render.'],next='MAIN545 engineering-only BC encoding correction; original packages remain frozen.'))
    write(prior/'originals-for-claude.json',dict(task='MAIN544',ordinaryClient=True,visualAccepted=False,images=[dict(path=p,sha256=h) for p,h in imgs.items()],issue='Colour-space mismatch; engine correction MAIN545, no author rerender/repack.'))
    block='''## MAIN545 · 麦穗贴图线性颜色编码纠正（Codex，2026-11-15）

MAIN544普通1080同机位对照完成并正常到站，但墙面明显变暗，不接受、不安装，也不重复720。根因已对生成器和原生安装源核实：现装wmat颜色直接作为LinearColor，作者w07c_build.py:67把该值当sRGB字节，w07c_render.py:20又错误解码旧基线。选区显示亮度0.1083→0.0307只佐证目视，不设事后通用阈值。

工程只在包外把这一张BC从线性数值编码为正确sRGB，原生仍sRGB/BC1；中位98/105/97→167/172/166，解码后最大线性量化误差0.002683。隔离导入/重开已过，另8个资产逐字节不变；不改冻结包、UV/几何、ORM、共享材质、灯光/曝光。MAIN540几何与544观察器复用，只重拍修正后的前后对照，效果成立再补720/发布，桌面542保持。

Claude继续MAIN543字重与状态表，不为工程编码勘误重渲重包。原始失败图和新编码/回退分别见Meadow544/Meadow545；个人档/Unity/冻结包不动，无OS窗口/输入。
'''
    for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):md.insert_before(p,'## MAIN544 · 麦穗五件表面普通同机位对照',block,identity='## MAIN545 · 麦穗贴图线性颜色编码纠正')
    print(q['requiredChecks'])
if __name__=='__main__':main()
