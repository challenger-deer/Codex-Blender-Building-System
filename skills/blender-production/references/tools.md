# 只读检查与差异报告

从已选择的技能位置解析 scripts。下例在项目目录执行，使用 Blender 后台独立进程，替换实际工程、对象和产物名。先保存独立版本，使用不存在的输出路径。勿在已打开的交互进程重置场景。

```powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$tools = Join-Path $homeDir 'skills/blender-production/scripts'
$bl = if ($env:BLENDER_BIN) { $env:BLENDER_BIN } else { (Get-Command blender -ErrorAction Stop).Source }
& $bl -b --factory-startup --disable-autoexec ./before.blend --python-exit-code 7 --python "$tools/inspect_scene.py" -- --out ./before.json
& $bl -b --factory-startup --disable-autoexec ./after.blend --python-exit-code 7 --python "$tools/inspect_scene.py" -- --out ./after.json
python "$tools/check_delivery.py" ./after.json --before ./before.json --expect Wing materials --file ./after.blend --file ./preview.png
```

macOS/Linux 使用相同参数，将程序路径替换为实际的 blender、python3 和技能目录。先检查每一步的退出码，操作失败不能复用旧报告。

- [inspect_scene.py](../scripts/inspect_scene.py) 输出当前场景和帧的 JSON。默认统计网格边界，告警孤立线、多面共边、绕序不一致、零面积面、零行列式、空网格及部分文件缺失。`--closed` 追加边界和非流形顶点告警，仅在预期封闭的对象上用；`--object PartName` 可重复，名称必须精确。`--strict` 遇告警、缺失和待人工核查项在报告写出后抛错，结合 `--python-exit-code 7` 使用。
- [check_delivery.py](../scripts/check_delivery.py) 可单独检查一份报告。`--file` 只验证存在且非空；`--before` 按对象和设置字段比较同一范围的两份报告。必改项用 `--expect Wing materials`，未发生变化也会报错。材质槽参数变化属 materials，逐面分配索引变化属 face_materials，不要放开整个 mesh。可变但非必改时，仅在用户授权的精确对象与字段上使用 `--allow Wing materials`、`--allow-setting world` 等。字段放行仍须核对实际内容，不可为消除告警放宽范围。新增/移除对象对应 added/removed。输出中 changed 含已允许项，unexpected 是越界项。告警、待人工复核、未知字段、必改项未变、意外差异或空文件返回 1。Blender 版本不一致时拒绝比较。
- 比较时使用同一 Blender 版本、视图层、帧、对象范围和确定性输入。局部筛选不能证明未选对象保持不变。图像与链接依赖按整个文件扫描，序列与 UDIM 单列。求值网格包含坐标、连边、面角、材质索引与 UV 的指纹。节点只记录部分参数及连接，允许项也要手动复查。
- 脚本不修改或保存 blend。检查仅覆盖所列字段。未涵盖全部节点属性、外部文件内容变化、完整动画、实例展开、曲线转网格、非活动层、渲染时修改器、厚度、自交、重合顶点、法线整体内外或视觉质量。禁用自动执行可能影响驱动。大场景有内存与时间开销，可先缩小预检范围，保留项另行复核。
