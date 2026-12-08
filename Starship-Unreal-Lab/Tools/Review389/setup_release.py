"""Bind MAIN389 to the existing ordinary-client release guards."""
from pathlib import Path
import ast

HERE=Path(__file__).resolve().parent;LAB=HERE.parents[1]
for name in ('publish.py','review.py','desktop.ps1'):
    target=HERE/name
    assert not target.exists(),target
    text=(HERE.parent/'Review388'/name).read_text('utf8')
    text=text.replace('Review388','Review389').replace('Playable-388','Playable-389')
    text=text.replace('MAIN388','MAIN389').replace('==388','==389').replace('build(388)','build(389)').replace('install(387,388)','install(387,389)')
    if name=='desktop.ps1':text=text.replace('Version = 388','Version = 389').replace('version=388','version=389')
    if name=='review.py':
        text=text.replace("assert p['passed'] and m['normalSessionUnchanged'] and m['inputPassed']", "assert p['passed'] and m['normalSessionUnchanged'] and m['inputPassed']\n  assert m['focus389']['passed'] and m['focus389']['spaceReceivedByController'] and m['focus389']['focusNotButton']")
        text=text.replace("'实际 Slate 指针双击配平没有误触原位替换的恢复全推；", "'实际 Slate 按下、移出、松开后Enter/空格不执行按钮，空格到达PlayerController；复制演练物理状态验证上升映射。实际指针双击配平没有误触原位替换的恢复全推；")
    if name.endswith('.py'):ast.parse(text)
    target.write_text(text,'utf8')

p=LAB/'Tools/Session370/capture.py';text=p.read_text('utf8')
anchor="            (LAB/'Automation/Evidence/Review388/normal').resolve(): (388, 'Review388'),"
assert text.count(anchor)==1 and 'Review389' not in text
text=text.replace(anchor,anchor+"\n            (LAB/'Automation/Evidence/Review389/normal').resolve(): (389, 'Review389'),")
text=text.replace('normal_version==388','normal_version in (388,389)').replace('version==388 and phase==112','version in (388,389) and phase==112')
ast.parse(text);p.write_text(text,'utf8')

p=LAB/'Tools/Workflow/gpu_queue.py';text=p.read_text('utf8')
assert "'focus389'" not in text
text=text.replace('CLIENT_LANES={',"CLIENT_LANES={\n    'focus389':(389,EV/'Review389/normal','../Review389/publish.py','terminal',[113,112]),\n    'flight389':(389,EV/'Review389/normal','../Review389/publish.py','flight',[28,29]),\n    'freight389':(389,EV/'Review389/normal','../Review389/publish.py','flow',[0,1,2,3]),")
ast.parse(text);p.write_text(text,'utf8')
print('MAIN389 ordinary-client release bindings prepared; no build or GPU started.')
