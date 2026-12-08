# MAIN374 · 作者包与诊断台材质验收

`review.py` 只读核对 UI-11 MAIN372 与 OPT-01 两份冻结包；所有复算、浏览器报告写入 `Automation/Evidence/Review374`。作者生成器不在冻结包内执行。浏览器沿用作者行为断言，关闭 GPU 并省去重复截图。

`capture.py` 从 Session373 的受保护运行器派生，仅使用历史 Crew368 合成档和 MAIN372 程序白名单。`build` 只在已有隔离宿主替换审计入口、加入材质类型头文件；完成或失败都恢复宿主源和程序。正式源码、Content、个人档不写入。

`material.inl` 在完整 Shipping 场景中定位唯一 `batch_013_part_02611`，只为该组件建立动态材质实例，不改共享 `MI_mat_0246`。固定三个相机和当前真实舱内照明；每组比较原材质与候选，最后恢复原材质。核对其它网格材质、组件变换、碰撞、投影和游戏状态不变。观察者定位，不是人工完整游玩；结果须实际审图后才可接受。

运行顺序：

1. `python -B -X utf8 Tools/Review374/review.py`
2. 包外 `r12_shots_cpu.js` 使用现有 Node / Playwright / 无窗口 Edge。
3. `python -B -X utf8 Tools/Review374/capture.py build`
4. `python -B -X utf8 Tools/Workflow/gpu_queue.py submit --lane material374 --version 374 --height 720`，1080 同理。
5. 用返回的 ID 定向 `drain --id ID`。没有用户游戏且连续 20 秒 GPU ≤15% 才运行，持续监测用户程序、窗口、输入、端点及授权进程。忙时保持 pending，不停用户程序。

两档各七张原图（原状/候选三组与恢复一张）。未经运行与审图不能宣称 GPU 通过，testOnly 程序不得安装、复制成正式包或发布。通过后再另行接入普通程序并按桌面发布门槛验证。

已发现的非阻断作者更正：`data/r12.json` 八个 Session372 引用的 toast 为空，但原生 phase 回执包含通知；原图 SHA 正确，无需重拍。准确值见本轮 `resources.json` 的 `metadataCorrections`。OPT-01 的 Tint ×0.4 属于美术参数候选，不能写成已证实的全局 sRGB 修复。
