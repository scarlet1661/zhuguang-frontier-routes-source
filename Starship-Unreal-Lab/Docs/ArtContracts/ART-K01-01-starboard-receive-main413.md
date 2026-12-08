# MAIN413 · 右舷候选接收准备

MAIN412 的两件制作范围、预算和输出目录不变。此说明是工程接收工具的接法，不要求作者另做样板或重复出包。

## 作者数据沿用现有结构

`data/candidate.json` 继续使用 MAIN408 的 `parts`、`textures`、`materials`：

```json
{
  "parts": {
    "part_02488": {
      "fbx": "fbx/part_02488.fbx",
      "slotMaterials": {"mat_0237": "K01Starboard", "mat_0239": "K01Starboard"}
    },
    "part_02479": {
      "fbx": "fbx/part_02479.fbx",
      "slotMaterials": {"mat_0239": "K01Port", "mat_0237": "K01Port"}
    }
  },
  "textures": {"bc": "textures/T_K01Starboard_BC.png", "orm": "textures/T_K01Starboard_ORM.png"},
  "materials": {"K01Starboard": {}, "K01Port": {}}
}
```

右肩角色名可采用作者现有命名，工程按两件的槽位映射解析，不要求改名重包。`K01Port` 是复用角色，可以不放入 `materials`，不能给它增加新的粗糙度或金属度调整。右罩贴图仍按 MAIN412 引用冻结左舷文件，无需复制进新包。真实原生槽位顺序从 FBX 导入结果读，不能把 JSON 对象排列当作槽位顺序。

**MAIN414 兼容补充**：作者正在制作的 `work/starboard/b2/data/candidate.json` 将新贴图放在 `materials.<右肩角色>.bc/orm`，而非顶层 `textures`；接收工具同时支持这两种写法。如果两处同时声明，必须一致。`instance / parent / reused` 按已批准路径核对，角色名仍不强制修改。K01Port 的工作相对路径仅作为复用提示，工程从 MAIN412 固定的源路径与 SHA 解析，绝不按作者的 `../../../` 去打开未知目录。这是字段兼容确认，不是工作稿资源验收，不要求作者改模型或重包。

现装 `M_K01_Surface` 有 `BaseColor`、`ORM` 纹理参数，以及 `RoughnessScale`、`MetallicScale`，没有 Normal 输入。若作者确有必要交 `textures.n`，接收工具会标明需要右侧私有父材质扩展，**不会悄悄忽略法线图，也不会修改现装左舷母材质**。五资产预算只指无新增法线图的常规接法；扩展是否值得做要看实际候选。

## 工程入口

```text
python -B -X utf8 Tools/Exterior412/receive.py
python -B -X utf8 Tools/Exterior412/receive.py --sha <作者完整SHA256SUMS哈希>
```

未交齐只返回 awaiting-frozen-candidate；存在正式清单后必须提供完整 SHA，不能自动信任目录里的自述。完整清单、消费文件、范围与材料绑定通过后，在 `Automation/Evidence/Exterior412/receive/<sha>/input-plan.json` 写入只读接收结果。工具不运行作者代码、不启动 Unreal、不创建/覆盖引擎资产、不修改作者目录。

`nativeExecuted / gpuVerified / installed` 始终为 false。此步骤没有验证网格和贴图内容，之后仍需 MAIN412 规定的两件原生导入、几何/材质检查和受影响画面验收。没有候选时不提前封包、不拍旧船充作新验收。

## 本轮工具检查

只用一次可删除的合成小包，检查正常材料分流、错误槽序、误绑左图集、越界第三件、复用材质调参、路径逃逸、冻结文件变更、缺 ORM 和可选法线遗漏。证据在 `Automation/Evidence/Exterior412/tool-check/result.json`；这些不是实际美术验收。测试不读存档、不用GPU、不调用Blender，成功后移除合成文件。

给Claude：继续 MAIN412 两件主任务，备用仍为同包 UV/法线/导出收口。无需因本说明修改冻结左舷包或重做复用表；收到完整右侧候选后由工程接手。
