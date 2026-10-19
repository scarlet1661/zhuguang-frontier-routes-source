# 逐光：边境航线并行协作约定

用户已授权保留原聊「逐光：边境航线」作为主控，并创建美术、玩法两个独立 worktree 聊天。详细任务见 `docs/并行开发.md`。本约定不授权额外创建聊天或调用付费外部模型。

- 先确认工作目录及 Git 状态；专项只能写自己的 worktree，不写原项目目录或另一专项目录。
- 原项目主控负责 v0.65 外壳收尾、公共入口、存档、打包清单、全局测试入口、正式发布与合入。专项不得覆盖正式 `build/Wayfarer.*`、桌面入口、个人存档或密钥配置。
- 美术首轮仅修改 `src/cabin_art.gd`、`src/workbay_art.gd`、`src/cargo_bay_art.gd`；玩法首轮仅修改 `src/mission_ui.gd`、`src/commerce_ui.gd`。专项检查与报告使用各自专有新文件。需要修改其他共享文件时，先记录具体所需修改，由主控接入；不得擅自扩展边界。
- 不在专项改 `src/hull_surface.gd`、`src/kestrel_art.gd`、`src/hull_form.gd`、`src/main.gd`、`src/ship.gd`、`src/mission.gd`、`src/economy.gd`、`scripts/pack.gd`、`scripts/headless_smoke_verify.gd` 或 `project.godot`。
- 后台工作不得弹原生窗口、抢焦点或操作鼠标键盘。禁止隐藏/离屏窗口式 Godot 渲染测试；不得绕过 `scripts/run-client-checks.ps1` 的限制。只使用经验证的 headless 入口及隔离测试存档；不把逻辑检查或 CPU 结构图称作 GPU 画面验收。
- 引擎复用本机既有 Godot 4.7.2，不重复下载；只读访问原项目工具与参考资料。需要本地运行依赖时复制必要的可执行文件到自己的 worktree，不能链接可写的 build 或用户数据。
- 各专项独立提交，记录基线提交、实际修改文件、验证证据和未验证项。不得提交密钥、个人存档、模型缓存、构建产物或全量历史证据。
- 主控合入前比较共同基线，保留本地未提交改动；按专项提交审查并整合，禁止整目录覆盖或 reset/clean 清除正常工作。
