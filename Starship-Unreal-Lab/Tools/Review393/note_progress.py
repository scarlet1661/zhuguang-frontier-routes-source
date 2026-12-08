"""Record source/author progress separately from unperformed GPU acceptance."""
import json
from pathlib import Path
L=Path(__file__).resolve().parents[2];E=L/'Automation/Evidence/Review393'
def read(p):return json.loads(p.read_bytes())
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
write(E/'author-review.json',dict(task='MAIN393',package=read(E/'package.json')['manifestSHA'],
    cpuDesignInspected=True,views=18,heights=[720,1080],authorBlockingRepairs=[],
    observations=['运行态只留状态、真实读数和当前动作；暂停与结果集中出口。',
    '未见文本溢出，轻载起始状态卡覆盖船首下缘的少量像素仍需实际客户端核对。',
    '作者轻载结束图为源码推导，工程将运行到实际结果补图。'],
    unrealVerified=False,gpuVerified=False,installed=False,
    limit='Author CPU design review only; no replacement for Shipping acceptance.'))
write(E/'attempts.json',dict(attempts=[dict(path='native-client/170550-196216',
    nativeAssertionsPassed=True,acceptedForRelease=False,
    reason='During the build, the in-turn Shipping audit was completed in production source. Source identity guard rejected this otherwise passing native run. Rerun against stable final source required.',
    hostRestored=True)]))
p=L/'Docs/美术资源与优化清单.md';t=p.read_text('utf8')
t=t.replace('已更新桌面MAIN390；MAIN391接入契约已就绪，三种旧窗格候选目录尚未出现，等待作者交齐',
    '桌面保持MAIN390；MAIN393已只读验收candidate-legacy-p0并接入三种紧凑界面源码，普通客户端两档实拍与发布正在验收')
p.write_text(t,'utf8')
