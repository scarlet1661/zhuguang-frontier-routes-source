# 源码导航

[返回项目首页](../README.md)

先看 [Unreal 项目文件](../Starship-Unreal-Lab/逐光：边境航线.uproject) 和 [WayfarerRuntime 插件](../Starship-Unreal-Lab/Plugins/WayfarerRuntime/WayfarerRuntime.uplugin)，接着按问题找代码。

| 想了解的内容 | 从这里开始 |
| --- | --- |
| 飞船、世界和玩家交互 | [运行时模块](../Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/) |
| 红隼、空间站和首趟航线的组装 | [K01FirstHaul](../Starship-Unreal-Lab/Tools/K01FirstHaul/) |
| 隔离启动和版本组装 | [启动器](../Starship-Unreal-Lab/Tools/K01FirstHaul/Departure.cs) · [版本组装脚本](../Starship-Unreal-Lab/Tools/K01FirstHaul/edition.py) |
| 航线和泊位 | [货运航线](../Starship-Unreal-Lab/Server/freight_lane.py) · [泊位分配](../Starship-Unreal-Lab/Server/lane_berths.py) |
| 交货与回单 | [结算逻辑](../Starship-Unreal-Lab/Server/freight_receipts.py) · [联机验证工具](../Starship-Unreal-Lab/Tools/SharedFreightLane/) |
| 项目设计与历史取舍 | [开发资料](../Starship-Unreal-Lab/Docs/) |

目录中的工作批次编号用于查找开发证据。玩家安装的版本以 [发布页](https://github.com/scarlet1661/zhuguang-frontier-routes-source/releases) 的版号和说明为准。历史笔记可能引用仅在作者机器存在的目录、缓存和构建结果。

## 目录约定

- 保留三个工程的原始目录，方便按提交检索旧路径和脚本依赖。
- 对外分发的 Windows 安装包及校验和放在对应的 Release 下。
- 本地试玩档、账号配置、缓存、未授权的第三方原件和私有交付物不纳入新增提交。
