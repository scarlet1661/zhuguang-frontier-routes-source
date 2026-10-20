# Claude 接手入口

先读本目录 AGENTS.md 和 README.md，再读 ../Starship-Interior/docs/并行开发.md 的 MAIN-082。沿用现有日志，不另建平行进度账本。你修改后记录具体资产、原因、已执行检查和未验证项，供 Codex 接着整合。

后续所有游戏更新以 Unity 为主；主游戏入口为 Assets/Wayfarer/Scenes/Wayfarer.unity。保留原船 Generated/Kestrel.prefab 与三站 World 资源的人工编辑，Runtime 内为玩法和表现。两个旧 worktree 已按用户要求暂停，不自行恢复派活。不要把 Lab 静态查看场景当主游戏，或用生成器重建覆盖已迁移资源。

直接编辑已生成 Prefab/材质/场景，不重新生成整艘船覆盖人工美术。不要改 Godot 正式版或用户存档。后台修改可使用 Tools/Send-UnityCommand.ps1；坐标/旋转/版本检查/备份规则见 README。不要抢焦点、调用原生输入、打开额外窗口或绕过编辑器忙碌保护。
