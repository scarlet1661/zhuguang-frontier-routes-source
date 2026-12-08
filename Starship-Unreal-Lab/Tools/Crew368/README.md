# MAIN368 船员指令与重进验收

这是固定的测试入口，不是玩家启动器。只使用既有返港合成档；不读取个人档，不安装测试程序，不修改作者包。

## 运行

在 `Starship-Unreal-Lab` 下执行：

```powershell
python -B -X utf8 Tools/Drive336/verify.py --crew-entry
python -B -X utf8 Tools/Crew368/capture.py build
python -B -X utf8 Tools/Workflow/gpu_queue.py submit --lane crew-entry --version 368 --height 720
python -B -X utf8 Tools/Workflow/gpu_queue.py submit --lane crew-entry --version 368 --height 1080
python -B -X utf8 Tools/Workflow/gpu_queue.py drain --id <返回的任务号>
```

构建只接受当前源码对应的完整 CPU 回执。GPU 开始前必须没有用户游戏，并连续 20 秒 GPU 外部负载不高于 15%。测试中遇到用户游戏、持续外部高负载、窗口、端点、授权进程或停止文件即退出自有测试。不启动编辑器，不发送 OS 输入；使用 RenderOffScreen。

## 覆盖与限制

- 无图形阶段：9 条船员/派工命令，各分检查点拒写与指令提交拒写；核对内存、磁盘、钱、件、工单以及重试/重复命令。第二进程重新加载失败与成功档，不在失败后补存状态。
- Shipping 阶段 104–107：每档分辨率 20 张原图，含船员五种状态、派工/撤回/授权失败与重试、三次真实新进程首屏。同一测试档初始为启明港、919 CR、1 个抢修包。
- 第一个首屏之前不移动观察者；之后的机位由验收观察者入座，UI 通过现有 Slate 命令执行。机器人到岗使用现有实际移动逻辑；等待用固定步长推进，不宣称人工驾驶或自然时长体验。
- 既有待完成的接手后诊断台、石脊卸货、结算单不混进这批原图；本批不替代那些机位。
- 作者改进只读新回执和原图索引；测试源码、testOnly EXE 和原图不代表桌面已更新。

## 证据与恢复

证据写入 `Automation/Evidence/Crew368`：`native-current.json` 锁定当前 CPU 身份；`shipping/build.json` 锁定测试程序；720/1080 子目录保存每进程回执、原图及 SHA、跨进程状态。只有当前程序 SHA 的完整四阶段结果可复用。失败记录保留；修改后重试不能覆盖旧证据。

临时运行目录在 `Builds/Crew368-test-*` 内。只链接程序白名单，独立复制测试 EXE；不链接 Saved、PlayerData 或 UserData。退出时先保留测试档、截图和回执，再删除本次已结束的临时目录。共享编译缓存、当前候选、失败证据及冻结资源保留。
