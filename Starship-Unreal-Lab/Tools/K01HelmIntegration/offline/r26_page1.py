"""Record how source and large model files are stored now."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Tools/Workflow"))
from shared_markdown import atomic_write

PAGE = Path(__file__).resolve().parents[3] / "Docs/开发交接/当前.md"
raw = PAGE.read_bytes()
old = "源码备份在 GitHub 私有库 scarlet1661/zhuguang-frontier-routes-source；大型产物和可恢复冷数据在 Google Drive 的 AI 文件夹。".encode()
new = ("源码备份在 GitHub 私有库 scarlet1661/zhuguang-frontier-routes-source；大型产物和可恢复冷数据在 Google Drive 的 AI 文件夹。"
       "本机没有 git/gh 可执行文件，源码改由 Tools/Workflow/publish_sources_api.py 经 GitHub REST 推送并回读校验："
       "main 7c86f391d5b2，15417 个文件、69 个变更、2 个已移动文档删除，回执 Automation/Evidence/SourcePublish/github-main.json。"
       "R23–R26 的 .blend 均以 K01-R编号-源哈希前12位.blend 存于 Drive「逐光·驾驶舱可编辑模型」并逐个核过 SHA。").encode()
if new in raw:
    print("already")
elif raw.count(old) == 1:
    atomic_write(PAGE, raw.replace(old, new), expected=raw)
    print("ok")
else:
    raise SystemExit("storage sentence changed")
