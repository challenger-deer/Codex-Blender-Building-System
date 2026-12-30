# 四面校验与局改验收

## 可选的只读预检

[scripts/check_views.py](../scripts/check_views.py) 在 Blender 后台对已保存副本做预检，不生成相机、不渲染、不改存工程。无 MCP、无第三方 Python 依赖。可先检查安装路径。PowerShell 示例中替换副本路径及集合名，复制工程时保持外部依赖相对路径或注明缺失。

```powershell
$homeDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$skill = Join-Path $homeDir 'skills/chinese-rural-architecture'
$blender = if ($env:BLENDER_BIN) { $env:BLENDER_BIN } else { (Get-Command blender -ErrorAction Stop).Source }
$copy = (Resolve-Path -LiteralPath './house-copy.blend').Path
& $blender -b --factory-startup --disable-autoexec $copy --python-exit-code 7 --python "$skill/scripts/check_views.py" -- --collections COL_Structure COL_Walls COL_Roof --cameras CAM_Front CAM_Back CAM_Left CAM_Right
$LASTEXITCODE
```

- 只在独立进程用上述启动参数。选择本体集合及其子集合，排除地面、植被、参考物。相机依次在 −Y、+Y、−X、+X，水平正交、画面向上为 +Z；名称同例可省略相机参数。其他坐标或透视机位请按下节人工比对，不为脚本旋转原场景。
- 看退出码和本次 CRA_REPORT。0 且 warnings 为空仅表示已检查项无告警。7 可能是输入错误或需复查，有告警时先读报告。bounds_uv 依次为左、下、右、上，以左下为零、右上为一。各机位包围范围包含可见网格，即使其渲染开关关闭；包围盒越界可能是空角。visibility 后两值是视口可见与按集合路径估计的渲染开关；modifier 表示修改器两端开关不同。outside_frame、clip_depth、orientation、render_border 分别检查画幅、近远裁切、朝向和渲染框。
- 仅检查加载时场景、帧与活动层。skipped 包含非网格、双端隐藏或空网格。仅渲染可见的对象会告警且不计入包围盒。视口求值无法保证实例、几何节点、禁用自动运行后的驱动、分级细分、相机光线可见性、局部视图或合成效果。不检测缺窗、穿模、材料、遮挡或照片相似度。未保存的实时场景与副本可能不同。

## 实际比图

1. 每轮先看四面无材质图、转角与必要剖面。固定画幅和相机，用半透明叠图或关键点表比轮廓、地坪、檐脊、层线、柱网、洞口，最后看材质。查同一根管的转角、左右窗不对称和山墙孔透光。无源图的一面只能验几何自洽。
2. 试渲染检查玻璃退距、栏花投影、纹理尺度、砖缝、法线、闪烁和地面接触。低显存先降预览分辨率，必要时用 CPU。实体模式、Workbench 和材质预览不能证明最终灯光一致。
3. 对齐工程绝对路径及版本、场景、视图层、帧、活动相机、画幅与裁切。视口进相机渲染模式，核对场景灯光和世界、引擎、色彩变换、Look、曝光、简化、采样、降噪与合成；再查本地视图、隐藏备份、集合排除和修改器。等收敛后比较真实截图与同机位渲染；后台无实时视口就标未验。
4. 局改前列允许项，如“仅替换南墙面砖粗糙度”。记录保护对象世界矩阵、几何和材质节点/链接、相机参数、世界、灯光与可见性。检查共享材质、节点组和网格，必要时只给目标单用户副本。脚本显式给路径和对象白名单，先检查模式及命名，重复执行更新本轮对象或拒绝覆盖。比对前后数据与固定机位差分，区分反射、阴影连带变化与越界改动。
5. 另存新版本后重开，核对贴图和外链、关键物件数、图像时间与内容、同机位测试。记录实查范围、异常、跳过项与交付路径。
