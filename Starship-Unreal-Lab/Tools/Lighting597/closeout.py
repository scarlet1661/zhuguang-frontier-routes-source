"""Close an unhelpful lighting experiment without claiming a failed run passed."""
from probe import L,E,read,write,sha
import sys
sys.path.insert(0,str(L/'Tools'))
from Workflow import shared_markdown as md
assert sys.argv[1:]==['--reviewed']
out=E/'r3/720';safety=read(out/'client-safety.json')
assert safety['exitCode']==3 and not (out/'phase-108.json').exists()
images=[dict(path=str(p),sha256=sha(p),kind='isolated diagnostic; terminal report missing') for p in sorted(out.glob('*.png'))]
assert len(images)==4
d=read(L/'Automation/Evidence/Workbay594/desktop-installation.json')
assert sha(__import__('pathlib').Path(d['executable']))==d['executableSha256']
assert all(sha(__import__('pathlib').Path(x['path']))==x['sha256'] for x in d['links'])
inputs=read(E/'inputs.json')
for k in ('lightingSource','config'):
    item=inputs[k];path=__import__('pathlib').Path(item['path']);assert sha(path)==item.get('sha256',item.get('sha'))
findings=['四盏Task灯镜面权重0.5→1仅产生少量高光差异，两个正常工位的材料层次没有足够改善；不接入、不继续调系数。','service基线的载入通知随后消失，不计为美术差异。','4张隔离诊断图可供目视筛选；进程末尾exit3且缺phase回执，技术验收未通过，不能用于发布。','末尾firstDifference为未初始化Map，WFData将其包装为FJsonValueObject；疑似成功路径写JSON时触发失败，因停止此无收益路线，不为补通过数字再次封包。']
write(E/'review.json',dict(task='MAIN597',decision='stop-insufficient-visible-benefit',passed=False,technicalPassed=False,visualBenefit=False,installed=False,gpuVerified=False,images=images,findings=findings,desktop=594,desktopUnchanged=True,sourceAndConfigUnchanged=True,personalSaveAccessed=False))
write(E/'originals-for-claude.json',dict(task='MAIN597',kind='diagnostic only; incomplete terminal receipt',images=images,findings=findings))
write(E/'progress.json',dict(task='MAIN597',status='stopped-no-visible-benefit',technicalPassed=False,desktop=594,goalComplete=False,next='Review delivered MAIN595 tools; do not rerun stopped lighting probe.'))
block='''## MAIN597 · 红隼维修工作灯镜面分量诊断收口（Codex，2026-11-17）

已直接审阅两个正常工位的720p隔离前后4图：四盏Task灯SpecularScale从0.5到1只改变少量高光，没有明确减少塑料感，停止、不接入、不追加1080。灯位/亮度/曝光/正式光照源码与配置未改，桌面仍MAIN594，快捷方式字节未变。证据Lighting597/review.json；原图索引同目录originals-for-claude.json。

本次诊断不是完整通过：前两处保护误报已按真实相机关系定位（关闭的相机手电、随视角重排的星空）；r3产生4图后exit3，未写phase回执。末尾firstDifference为空Map是可疑失败点，不把缺回执写成成功；因画面本身已无收益，不为补检查数再次编译/实拍。个人档未访问，Unity/冻结包不动。

Claude MAIN595工具候选63ae9329已交，转MAIN598独立验收；阀轮备用无收益已停止，不要求重渲重包。MAIN577长期目标继续。

'''
for p in (L/'Docs/ArtRequests.md',L.parent/'Starship-Interior/docs/并行开发.md'):
    md.replace_section(p,'## MAIN597 ·','## MAIN596 ·',block)
print('Lighting597 closed: no install; desktop594 unchanged; four diagnostic images, not technical acceptance.')
