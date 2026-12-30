> 归档案例。此处的本机、设备、版本和建议均指苏北小楼原项目。按本次用途选择适用段落，当前规范见 [总控](../../SKILL.md)。

# Blender 建模能力补充调研｜从参考图到可核验的建筑模型

**检索日期**　2026-12-30（本机日期）　｜　**适用环境**　Windows、Blender 5.3.1、Codex、社区 Blender MCP
**使用对象**　后续接手建模的 Agent 与项目负责人。可与同目录的 [Blender 建模工作流程与 Agent 执行规范](./Blender建模工作流程与Agent执行规范.md) 一起使用。

## 先看结论

保留现有 [arjun988/blender-skills](https://github.com/arjun988/blender-skills) 作为流程指南，另外补三类东西：**有来源的地域资料、可单独调用的建模脚本、可生成对照图与检查报告的工具**。优先试以下四项，第一轮不用重装 MCP，也不用训练模型。

| 优先级 | 选择 | 最值得取用的部分 | 对苏北小楼的直接价值 |
|---|---|---|---|
| 1 | [1Pio/blender-workbench](https://github.com/1Pio/blender-workbench) | 两个检查脚本、叠图、尺寸及几何诊断 | 把“看起来像”分解为轮廓、比例、门窗关键点的可复查差异 |
| 2 | [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | 优先选择 `blender-core` 和 `blender-asset-qa`，按需加 PBR | 检查黑缝、悬浮、反法线、缺贴图；和现有 95 项技能包同名但作者不同 |
| 3 | [pereljon/blender-for-architecture-skill](https://github.com/pereljon/blender-for-architecture-skill) | 建筑尺度、矢量图纸、几何检查、固定视图方案对比 | 把开间、门窗和层高集中到参数表，复查墙缝与落地 |
| 4 | [MartinRapcan/blender-claude-skill](https://github.com/MartinRapcan/blender-claude-skill) | `assembly.py` 和 `architecture.py` | 用墙面坐标、开口与装配关系代替散落的世界坐标 |

**证据边界**　查阅了项目 README、部分 SKILL.md、源码、测试记录、官方文档和地方资料。对 10 个公开 Python 文件仅用本机 `ast.parse` 做静态语法解析，没有安装、导入或执行这些第三方脚本。仓库自述兼容、作者测试通过、本机可运行是三种不同结论。本文没有给任何新插件标注“本机已跑通”。下文“推荐”是依据本项目的判断。

### 为什么优先补这些

本机抽查 `blender-director`、`archviz`、`blender-modeler`、`realistic-style`、`materials`、`lighting`、`rendering`、`qa-review`、`set-dressing`、`prop-artist` 共 10 个技能目录，统计到 30 份 Markdown，独立 Python 文件为 0。Markdown 内可能仍有代码片段，统计也不代表整个上游仓库。现有库对工作顺序和专业分工很有用；本次真正做出房屋、窗帘和院落的可运行代码是项目内的脚本。

本机显卡为 **GeForce MX450，2,048 MiB 显存**。建议初测使用 1K–2K 纹理、低分辨率试图、局部场景和 CPU 备选。多套 8K 贴图、大型神经重建和密集点云优先放到独立实验环境。2 GB 是设备条件，不是所有工具共有的最低配置。

## 1. 中国民居与苏北地域资料

### 1.1 按问题查，不把地域或年代混用

| 资料入口 | 已查到的内容 | 建模时怎么用 |
|---|---|---|
| [淮安市住建局《淮安江淮民居（农房）设计图集》](https://hazjj.huaian.gov.cn/gggs/tzgg/art/o/17698752/17720754417069O76yLzz.html) | 2026 年 2 月发布页提供三个 PDF 附件 | 首先匹配平面、立面、开间、门窗与屋面关系。记录分册、页码和户型，尺寸以图中标注为准 |
| [《江苏地域传统建筑元素资料手册》PDF，第 73 页附近](https://www.c-dwellings.com/pdf/%E3%80%8A%E6%B1%9F%E8%8B%8F%E5%9C%B0%E5%9F%9F%E4%BC%A0%E7%BB%9F%E5%BB%BA%E7%AD%91%E5%85%83%E7%B4%A0%E8%B5%84%E6%96%99%E6%89%8B%E5%86%8C%E3%80%8B.pdf#page=73) | 淮安墙体、清水砖、砖砌方式、山墙通风洞等图文 | 用来判断通风洞的地域语汇、檐口和砌法。原图是菱形组合孔时仍按原图还原 |
| [盐城市政府《盐城市乡村民居建筑风貌指引》PDF](https://wap.yancheng.gov.cn/module/download/downfile.jsp?classid=0&filename=e7dd0167a95045c190cf140b7741c8dd.pdf) | 该市乡村民居风貌与地域背景，前言引用苏北农房设计指引 | 判断地域分区、院落和周边环境。区分现状、建议方案与历史实物 |
| [江苏省农房设计方案汇编·淮安市，第 15 页](https://www.c-dwellings.com/images/article/files/20241216_16104000853.pdf#page=15) | 有前后庭院、种植、晾晒、屋面与花格等设计说明 | 复核晒场、菜地、生活动线是否自洽 |
| [江苏省农房设计方案汇编·盐城市，第 11 页](https://www.c-dwellings.com/images/article/files/20241216_16103811828.pdf#page=11) | 该例涉及檐口、门头、阳台、生产与生活入口的组织 | 用于比较农具放置、晾晒与出入关系 |
| 农房建设服务网 [徐州卷](https://www.c-dwellings.com/news_detail.php?id=270) · [宿迁卷](https://www.c-dwellings.com/news_detail.php?id=261) · [连云港卷](https://c-dwellings.com/news_detail.php?id=267) | 同系列分市资料入口 | 先按县市缩小范围，再比较同层数、同用途与同开间的案例 |
| [江苏省智慧方志馆介绍与访问线索](https://lib.njtech.edu.cn/info/1262/4570.htm) | 地方志、年鉴、图片和全文检索资源；访问权限以具体入口为准 | 查目标县 1990–2005 年的村镇建设、农民住宅、建房、村貌和地方年鉴彩图 |
| [中国传统村落数字博物馆](https://dmctv.cn/) · [三维实景说明](https://dmctv.cn/dimensional.aspx) | 村落、单体和构件不同尺度的数字记录 | 看巷道、院墙、山墙、屋脊关系。能在线浏览不代表能下载或分发模型 |
| [徐州地区苏北农房改善研究](https://xczjs.xml-journal.net/cn/article/doi/10.3969/j.issn.1009-1483.2024.08.008) | 研究农房改善与乡村空间重构 | 区分改善后的新社区与早期分散农宅，用于场景年代判断 |

**本案最重要的限制**　没有查到能直接生成“2000 年前后苏北粉白面砖、双层通廊、预制水泥花格栏杆农宅”的成熟专用 Skill，也没找到这栋房子的原测绘图。要复原年代感，先看原屋同年代照片与本地档案，再看同地区、同年代案例，最后才用现代图集和传统民居手册补缺。请把现代图集的建筑制式和个人老照片中的具体旧构件分开记录。

建议继续按县市名检索以下词组：`县志 村镇建设 农民住宅 1998`、`乡镇志 砖混楼房 村貌 2000`、`农村 水泥预制花格栏板 老照片`、`外墙 马赛克 面砖 绿钢窗 农宅`。这些是检索词，不是已查证的房屋年代证据。

每个关键构件建一行记录：`构件｜照片方位｜来源与页码｜实测或推算｜可信度｜采用值｜仍未知的部分`。原图可直接确认左右开窗不对称。门扇 2.1 米和面宽 10.2 米仍是本次假定与估算，不要因为找到了图集就改称实测。

### 1.2 古建筑生成项目的适用范围

- [blender-heritage-scenes](https://github.com/qiyuechen0929/blender-heritage-scenes) 展示北京天坛和佛山祖庙的低多边形 Blender 场景与分步脚本。可学习屋檐、柱列、成组建筑怎样拆分，本例的砖混农房不宜套用其形制。复制代码或资产前另查许可。
- [CHBIM Prototype](https://github.com/Chartreuse310/chbim-prototype) 采用 OpenSCAD 与 Python。项目在当前 README 中将能力限定为檐柱和参数柱网，完整大木构架仍属规划。适合研究模数，不能当完整古建生成器使用。
- [Heri-Agent 介绍仓库](https://github.com/YImingZHANG615/Heri-Agent-Ancient-Architecture-AI-System-intro) 提供从文献到规则参数再到 Blender 的研究思路。未核实能通过该介绍仓库取得完整可运行系统。
- `willimxp/ACA-Builder` 在第三方索引中仍有痕迹。本次访问所查 GitHub 仓库 API 和主分支 README 返回 404，未确认现行维护地址。暂不建议从转载压缩包直接安装，也不能仅凭 404 判断项目已停更。

## 2. 可以补进现有流程的 Agent Skills

### A. 参考图与几何核验

**[1Pio / blender-workbench](https://github.com/1Pio/blender-workbench)**　以 Codex 为目标，适合第一个试用，MIT。

- [compare.py](https://github.com/1Pio/blender-workbench/blob/main/scripts/compare.py) 输出并排图、轮廓叠图与 JSON 报告。可用遮罩、地标点和局部区域。脚本声明 Python 3.11 至 3.13，并固定了图像处理依赖。
- [scene_probe.py](https://github.com/1Pio/blender-workbench/blob/main/scripts/scene_probe.py) 在 Blender 内检查求值后的几何，可用于核对修改器结果。参考 [作者测试记录](https://github.com/1Pio/blender-workbench/blob/main/docs/validation.md)，作者列出的测试环境是 macOS ARM64、Blender 5.2.1 LTS。
- 本案不要把四宫格带树木和天空整张送进去。将四个视图分开，标注主体蒙版、屋脊、檐口、柱线、窗洞与台阶。只用 V5/V6 同机位成图可以比较光色，验证房屋形体时另出纯色主体轮廓。
- 同时报原始与对齐后的轮廓交并比。对齐后大幅改善提示先查机位或比例。即使轮廓重合，窗格、纵深、背面和材质也可能错。

**[RobLe3 / multiview-fit-loop](https://github.com/RobLe3/cc-blender-skill/blob/main/plugin/skills/multiview-fit-loop/SKILL.md)**　把渲染、对比、调整和再渲染连起来。尤其有价值的是先检查多张模板自身能否同时成立。它依赖同仓库的 [MCP 后端说明](https://github.com/RobLe3/cc-blender-skill/blob/main/plugin/skills/text-to-blender/references/mcp-backends.md)。初期取用流程，不把模板阈值直接套给有透视和遮挡的农房照片。

### B. 建筑参数化、装配与图纸输入

**[pereljon / blender-for-architecture-skill](https://github.com/pereljon/blender-for-architecture-skill)**　针对建筑和改造方案，MIT。目标 Blender 5.2 LTS，作者标注只在 macOS 测试。

- [场景模板](https://github.com/pereljon/blender-for-architecture-skill/blob/main/templates/scene_template.py) 将尺寸、视图和方案选项集中管理。适合生成不同开间和门窗分格的同机位对照图。
- [extract_plan.py](https://github.com/pereljon/blender-for-architecture-skill/blob/main/scripts/extract_plan.py) 处理矢量 PDF 中的墙线、门扇及开门弧。扫描件、照片、没有可用矢量线的 PDF 不能直接套用。提取结果保留人工校正记录。
- [checks.py](https://github.com/pereljon/blender-for-architecture-skill/blob/main/scripts/checks.py) 有共面、翻面、墙缝、接地、机位、净空六类检查。依赖该项目的数据结构和辅助函数。先试模板小场景，再适配本屋，不能假定随便打开一个旧工程即可全检。

**[MartinRapcan / blender-claude-skill](https://github.com/MartinRapcan/blender-claude-skill)**　MIT。面向 Claude，脚本和参考资料也可供 Codex 适配。按作者记录测试过 5.0.1、5.2.3 LTS。

- [assembly.py](https://github.com/MartinRapcan/blender-claude-skill/blob/main/blender/scripts/assembly.py) 管理局部坐标、连接和接触检查。
- [architecture.py](https://github.com/MartinRapcan/blender-claude-skill/blob/main/blender/scripts/architecture.py) 依赖前者，提供墙体、开口、窗框和立面构件。可先单独生成一段带门窗的墙，改变墙高和窗宽后检查洞口与窗框是否仍同步。
- 复用本项目时，优先把 `house.py` 中的墙段、梁、窗台、花格与屋坡整理成参数模块。原脚本会清空初始场景，严禁在正在编辑的工程中直接照跑。

### C. 自动质检、材质和最终预览

**[EL4CTEO / blender-skills](https://github.com/EL4CTEO/blender-skills)**　仓库声明支持 Blender 5.2 LTS 与 5.3，并列出了作者在 5.3.1 下的对照实验。仓库自述覆盖 28 项技能和 45 个后台工具。建议按需选模块。

| 模块 | 能补上的能力 | 接入注意 |
|---|---|---|
| [blender-core](https://github.com/EL4CTEO/blender-skills/blob/main/skills/blender-core/SKILL.md) | 启动后台 Blender、派发脚本和处理结果 | 保留同包依赖与目录层级，指定本机实际 Blender 路径 |
| [blender-asset-qa](https://github.com/EL4CTEO/blender-skills/blob/main/skills/blender-asset-qa/SKILL.md) | 共面闪烁、分离件、拓扑、UV、贴图和多角度检查 | 先用 `render` 档，按一个相互关联的组件检查。不要把院落全部物件当成一个封闭实体 |
| [blender-pbr-materials](https://github.com/EL4CTEO/blender-skills/blob/main/skills/blender-pbr-materials/SKILL.md) | 连接贴图、ORM、粗糙度、法线、位移、磨损 | 在材质副本和选中对象试验，保留原有程序化雨痕 |
| [blender-environment-kits](https://github.com/EL4CTEO/blender-skills/blob/main/skills/blender-environment-kits/SKILL.md) | 高度图、地形、坡度与高度蒙版、模块接缝 | 用于将来的场地项目。用户只允许改地面时不应顺带散布植被 |
| [blender-lighting-lookdev](https://github.com/EL4CTEO/blender-skills/blob/main/skills/blender-lighting-lookdev/SKILL.md) · [blender-weather-fx](https://github.com/EL4CTEO/blender-skills/blob/main/skills/blender-weather-fx/SKILL.md) | HDRI、材质对照、日照气氛、湿面和天气 | 气氛预设先在副本试，不能覆盖用户锁定的镜头与色彩管理 |

[qa_check.py](https://github.com/EL4CTEO/blender-skills/blob/main/skills/blender-asset-qa/scripts/qa_check.py) 和 [review_shots.py](https://github.com/EL4CTEO/blender-skills/blob/main/skills/blender-asset-qa/scripts/review_shots.py) 优先看检查结果和跳过项。成功运行与检查通过分开判断。Workbench 多角度图适合看结构，玻璃、雨痕和色彩仍需 Cycles 实际出图。

**[per-simmons / blender-production](https://github.com/per-simmons/blender-production)**　MIT。适合补充会话接管、设备探查、运行成本和渲染复验。先读 [probe_scene.py](https://github.com/per-simmons/blender-production/blob/master/scripts/probe_scene.py)。本机有多实例和桌面同名工程的历史，先核实目标场景比重复启动多个 MCP 服务更有价值。

## 3. 参数化建筑工具如何选

| 路线与来源 | 擅长 | 与当前项目的关系 |
|---|---|---|
| [Archipack 产品功能](https://blender-archipack.org/features) · [2.x 商店页](https://store.blender-archipack.org/l/ZRMyP) | 用界面快速建立墙、门窗、楼板、楼梯、屋面与桁架 | 适合人工频繁改户型。商店写有 5.0+ 产品线，未实测 5.3.1。付费版与 [旧 GitHub 源码](https://github.com/s-leger/archipack) 分开判断 |
| [Building Tools](https://github.com/ranjian0/building_tools) | 快速建筑体块、楼层、立面开口与屋顶 | 开源，项目说明标示 Blender 4.0 兼容。仅列作白模探索，先在隔离环境验证 5.3.1 |
| [Sverchok](https://github.com/nortikin/sverchok) | 用节点表达参数和几何关系 | 可用于可调花格、瓦垄、檐口及重复构件。README 列出 5.1 等版本，未据此推定 5.3.1 完全兼容。小楼现有 Array 能解决的部分保留原生实现 |
| [Bonsai](https://bonsaibim.org/download) + [IfcOpenShell 几何创建](https://docs.ifcopenshell.org/ifcopenshell-python/geometry_creation.html) | 有楼层归属、墙体、材料和开口等语义的 IFC 模型 | 有建筑数据交换、图纸或工程属性需求时再引入。只做外观静帧时，保持当前 bpy 参数脚本更省改造成本 |
| [IfcOpenShell 两点建墙](https://docs.ifcopenshell.org/autoapi/ifcopenshell/api/geometry/create_2pt_wall/index.html) · [开口与构件关系](https://docs.ifcopenshell.org/autoapi/ifcopenshell/api/feature/index.html) | 用端点、标高、墙高和厚度描述墙，表达洞口及填充关系 | 可将“墙上有窗”从视觉贴片升级为明确的构件关系。对已有纯网格需重新映射，不能自动得到可靠 BIM 语义 |
| [BIM / IFC 技能包](https://github.com/Impertio-Studio/Blender-Bonsai-ifcOpenshell-Sverchok-Claude-Skill-Package) | 作者列出 73 项指导，覆盖 Blender、Bonsai、IfcOpenShell、Sverchok | 先读 [bonsai-impl-modeling](https://github.com/Impertio-Studio/Blender-Bonsai-ifcOpenshell-Sverchok-Claude-Skill-Package/blob/main/skills/bonsai/impl/bonsai-impl-modeling/SKILL.md) 和 [ifcos-impl-geometry](https://github.com/Impertio-Studio/Blender-Bonsai-ifcOpenshell-Sverchok-Claude-Skill-Package/blob/main/skills/ifcopenshell/impl/ifcos-impl-geometry/SKILL.md)。原包针对 Claude，需适配 Codex 路径和工具名，不复制其 MCP 配置覆盖现有设置 |

**本案首选**　从 `house.py` 提炼四组参数：建筑总尺寸、各层标高、按立面列出的门窗洞口、屋面和外廊重复构件。把墙体局部原点和朝向存为数据。同一扇窗的洞口、窗框、窗台、玻璃和窗帘共用同一个窗位编号。自动测试把窗宽增减一次、层高改变一次，比较窗台、门楣和屋坡有无脱离。这样能判断参数化是否真正有效。

## 4. 照片测量与重建，先看输入是否够用

### 4.1 只有当前四宫格

四幅接近正视的照片之间缺少充分的连续重叠、绕角视图和实测标尺。照片可能经过独立裁切和透视调整。不能据此保证相机可解、模型有公制尺度、遮蔽处正确，或自动给出室内布局。

1. 保留原图，按白色分隔线拆出四幅，登记各自裁切范围。每幅单独定标，明确建筑左右和观察方向。
2. 对接近正交的图，先用四台正交相机匹配轮廓。正面标记柱脚、梁底、檐口、门窗角点。侧面重点标记山墙两端与屋脊。对照地面线时避开晒席、草丛和遮挡。
3. 对有清晰平行线收敛的照片，用 [fSpy 原理](https://fspy.io/basics/) 与 [官方示例](https://fspy.io/tutorial/) 估计焦距、相机姿态与位置，再用 [fSpy Blender 导入器](https://github.com/perarnia/fSpy-Blender) 或手动录入参数。消失点极远、几乎正投影时不要强套求解。导入器在本机 5.3.1 未实测。
4. 只要能获得一条可信实测尺寸，就先用它建立尺度，再用第二条独立尺寸检验。原先假定的门高不应同时当作校准值和通过验收的证据。
5. 每次只改一类参数：先镜头，再体块，再开口，最后材质。用叠图和关键点量出差异。前脸匹配后必须回看侧面。

### 4.2 能重新拍摄同一栋实物

- 参考 [Meshroom 拍摄指南](https://meshroom-manual.readthedocs.io/en/latest/capturing/capturing.html)。指南给出的采集参考是侧向重叠至少 60%、前向至少 80%。围绕建筑移动，转角要同时看见相邻两面，保持焦距稳定，优先均匀光线。玻璃、重复砖纹、移动树叶和纯色墙面需要特别检查。
- [COLMAP 教程](https://colmap.github.io/tutorial.html) 讲解从多视角重叠照片获取相机与点云。优先跑小规模稀疏重建，检查照片是否注册在同一个模型中，再决定是否做稠密重建。按 [官方 FAQ](https://colmap.github.io/faq.html) 和项目已知长度处理坐标、尺度。保留原始照片与相机信息。
- [Blender Photogrammetry Importer](https://github.com/SBCV/Blender-Addon-Photogrammetry-Importer) 的发布说明写明最新版本面向 Blender 5.0.2 起，可导入 COLMAP、Meshroom 等结果。适合把相机和点云作为 Blender 参照层，随后重建可编辑墙体、门窗和屋瓦。导入器本身不负责从四张照片求解模型。
- [VGGT](https://github.com/facebookresearch/vggt) 可研究少量图片下的相机、深度和三维点估计。标尺、跨视图一致性和隐藏几何仍需核验。代码和权重条款分开，仓库区分原权重与 Commercial 权重。2 GB 显存机器不建议把它作为第一条本地流程。
- [Blender 5.3 点云与 Gaussian Splat](https://docs.blender.org/manual/en/5.3/modeling/point_cloud/properties.html) 可作视觉参照。若交付要求一扇扇窗都能编辑，仍要为窗洞和构件建立几何。只得到可浏览的场景不代表完成这种交付。

**按现有条件的选择**　现在用正交拟合、局部透视校正和叠图。拿到绕拍后再评估 COLMAP。拿到实际测绘尺寸或矢量图纸后，优先用于校准和参数化。

## 5. 写实资产与地面光影

### 5.1 可以直接查阅的素材页

| 资源 | 建议用途 | 容易出现的问题 |
|---|---|---|
| [Poly Haven · Brick Wall 02](https://polyhaven.com/a/brick_wall_02) | 有旧化的红砖、灰缝、缺角和表面粗糙度 | 先核对砌法和砖长宽，贴图砖缝不要与已有程序砖缝重叠 |
| [ambientCG · Bricks 010](https://ambientcg.com/view?id=Bricks010) | 较规整的小红砖，可与旧砖对照 | 样本时代感和颜色需要对照原照片 |
| [Poly Haven · Clay Roof Tiles](https://polyhaven.com/a/clay_roof_tiles) | 烧制色差、粗糙度和旧瓦表面参照 | 房屋已有实体瓦片，勿叠加与实物错位的第二套瓦垄 |
| [Poly Haven · Concrete Floor Worn 02](https://polyhaven.com/a/concrete_floor_worn_02) | 晒场磨耗、骨料和细孔 | 让实际板块边界继续控制大缝，不把墙面纹理直接铺到地上 |
| [ambientCG · Ground 002](https://ambientcg.com/view?id=Ground002) | 泥土、砂砾和细石。页面给出约 1.65 × 1.5 米的样本范围 | 按样本尺寸设初始映射，先在 1 米参照物旁看颗粒 |
| [Poly Haven · Evening Field](https://polyhaven.com/a/evening_field) | 低反差的乡野傍晚天光和偏暖地平线 | 先单独看环境光，再决定是否保留原太阳，避免两个方向的硬影 |
| [Poly Haven · Autumn Field](https://polyhaven.com/a/autumn_field) | 清晨、秋季田野与较清晰阴影的另一组参照 | 这是晨间光线，不能把它标成实测的苏北午后环境 |

[Poly Haven 授权页](https://polyhaven.com/license) 说明其 HDRI、纹理和模型资产采用 CC0，站点其他内容与 API 使用另有条款。[ambientCG 授权页](https://docs.ambientcg.com/license/) 说明可下载资产采用 CC0 1.0。若从 [Blendkit / 原 BlenderKit](https://www.blenderkit.com/docs/licenses/) 获取物件，应区分 CC0 与 Royalty Free，尤其在向用户交付含原始资产的可编辑文件时。地方图集、案例照片和代码的许可不能套用素材站条款。

### 5.2 推荐用现有 V6 做小范围对照

- 先存基准图。只拷贝晒场材质，在同一相机、同一灯光、同一色彩管理下对比现有程序材质与 PBR 混合材质。下一轮才比较 HDRI。
- 颜色贴图按来源颜色空间读取。法线、粗糙度、高度等数据图按非颜色数据处理。先查通道定义和法线方向，再连接贴图。可参考 [PBR 实现说明](https://github.com/EL4CTEO/blender-skills/blob/main/skills/blender-pbr-materials/SKILL.md)。
- 保留 V6 原有的脚印区、干湿过渡和板块边界控制。真实图补颗粒与微细破损。车辙改变低频轮廓时用几何，细砂用法线或凹凸。
- 对低显存电脑，一次只换一组贴图。检查重复平铺、尺度错误和近景噪点。用 [Blender 渲染通道](https://docs.blender.org/manual/en/latest/render/layers/passes.html) 分看漫反射颜色、光照、法线和深度，定位发灰究竟来自材质还是照明。
- 记录每套资源的来源链接、作者、许可、实际覆盖尺寸、分辨率、映射方向、修改内容和打包状态。分包或新版本中再开一次，检查是否丢图。

## 6. 质量控制分四层

| 层级 | 工具 | 该回答的问题 |
|---|---|---|
| 单个网格 | [Blender Mesh Analysis](https://docs.blender.org/manual/en/latest/modeling/meshes/mesh_analysis.html)、[YL MeshCheckHUD](https://github.com/YLIANG021/YL-MeshCheckHUD) | 是否有极小面、重叠顶点、非流形、交叉或异常厚度？HUD 提供中文，作者标示支持 4.2–5.3 |
| 构件与装配 | 上面的 `checks.py`、`assembly.py`、`qa_check.py` | 墙体是否接合，栏板有无飞出，椅腿是否落地，窗台是否和洞口一致？ |
| 图像与参考 | `compare.py`、`scene_probe.py`、多视图对照 | 建筑宽高、山墙坡度、开间和窗线是否吻合？材质与照明是否误导轮廓判断？ |
| 特定交付目标 | [IfcTester](https://docs.ifcopenshell.org/ifctester.html)、[IfcClash](https://docs.ifcopenshell.org/ifcclash.html)、[3D Print Toolbox](https://extensions.blender.org/add-ons/print3d-toolbox/) | IFC 属性是否满足事先定义的 IDS，指定构件是否碰撞，打印实体是否需要封闭和厚度检查？仅对相应交付使用 |

**风险提醒**　[Blender 5.3 的 Mesh API](https://docs.blender.org/api/5.3/bpy.types.Mesh.html) 说明 `Mesh.validate()` 遇到无效几何会修正或移除内容。要求只读检查时，用副本执行可能修改数据的操作。地面、贴花、布料和建筑分件可以有用途明确的开放边。不要对整栋房屋做一键封闭或合并。

**本项目建议记录的指标**

1. 每面输出原始参考、同机位预览、遮罩、叠图与报告。轮廓交并比为交集面积除以并集面积，另记录平均轮廓距离和第 95 百分位距离。标注是否做过对齐和缩放。
2. 独立标记檐口、屋脊、圈梁、立柱、窗中心和台阶。用主体可见宽度归一化偏差，避免因图片尺寸不同而误判。被树木或柴堆遮住的边界不计入硬指标。
3. “工程没坏”“形状像”“表面好看”“满足交付”各自出结论。未注册的视图、跳过的检查、无法验证的结构单列。不要把不同指标加权凑成一个无法解释的精度分数。
4. 在 V6 已有快照基础上，今后可新增面索引、材质节点连接、纹理文件、世界与渲染参数差异。只有用户明确允许修改的项目可以变动。直垂布帘同列顶点的 X/Y 保持一致这一专用规则继续保留。

## 7. 推荐接入次序与验收

这是后续实验设计，本次没有对工程执行这些步骤。

| 顺序 | 新增内容 | 建议试验 | 通过条件 |
|---|---|---|---|
| 1 | 1Pio 的两个脚本 | 在 V4 的隔离副本用前、侧相机做轮廓对照。V4 比带植被的 V6 更好分离主体 | 输出可复查的叠图、相机参数与报告。能找出人为设置的开窗偏差 |
| 2 | EL4CTEO 的核心和质检 | 单独复制一个窗组或一把椅子，在测试件中引入悬空或重复面，另留完好原件当对照 | 能定位受影响对象。正常开放平面不被盲目修复，输出明确错误与跳过项 |
| 3 | 建筑模板和装配函数 | 独立生成一开间墙和窗，改变门宽、窗高和层高 | 开口、窗台和框架跟随参数，复开无丢失依赖 |
| 4 | 地方资料与实测标尺 | 选定地区、年代，按构件记录图集页码和证据等级 | 估算、推定、实测互不混淆；资料有矛盾时保留原图直接可见特征 |
| 5 | PBR 与照明 | 晒场做一次固定光源的材质对照，再做一次固定材质的环境光对照 | 结果可重渲染，没有重复砖缝、双重日影、明显贴图拉伸和异常内存占用 |
| 6 | 有新输入再扩展 | 矢量图纸走建筑脚本；有重叠绕拍走 COLMAP；需 IFC 属性时引入 Bonsai | 每一步能说明增加了什么可靠信息，技术路线与用户交付一致 |

### 与现有环境共存

- 保留当前 [社区 MCP](https://github.com/ahujasid/mcp-for-blender) 的可用连接。另有 [Blender Lab MCP](https://www.blender.org/lab/mcp-server/) 可研究。官方页面也明确警示模型生成的代码可直接执行。连接目标不明或未审阅脚本时，先用独立副本。
- 当前社区项目说明中有 Poly Haven 资产能力。以后先枚举本机服务实际提供的工具和开关，再决定是否需要额外插件。不要同时启动多个服务争用同一端口。
- 项目级试用优先于全局覆盖。安装前检查 `SKILL.md` 的 `name`、依赖目录和脚本入口。两个都叫 `blender-skills` 的仓库要分别存放；不要把多个 `references` 目录直接合并。选定版本后记录提交号和许可证。
- Claude 专用的宿主工具名、`.mcp.json`、`CLAUDE.md` 和命令行示例需要按 Codex 环境重审。不要直接替换现有配置或将完整访问权限授予未经审阅的插件。
- 从真实项目开始前，先在临时目录完成一次最小测试，检查源工程前后指纹、退出码、实际生成文件和报告。运行所需第三方 Python 依赖先隔离。涉及上传照片、付费或联网处理未公开项目时另行确认。

## 8. 核查记录与结论边界

本次对以下 10 个远程 Python 文件读取文本并做静态语法解析。均能解析，没有执行这些文件。能找到实现不代表在 Windows Blender 5.3.1 中能加载依赖、正确运行或适用于任意资产。

| 仓库 | 静态核查文件 | 核对重点 |
|---|---|---|
| 1Pio | `scripts/compare.py`、`scripts/scene_probe.py` | 蒙版提取、交并比、轮廓距离、求值几何 |
| pereljon | `scripts/checks.py`、`scripts/extract_plan.py` | 六类几何检查、门弧和墙线提取 |
| MartinRapcan | `blender/scripts/architecture.py`、`blender/scripts/assembly.py` | 墙体、窗、装配、审计 |
| EL4CTEO | `skills/blender-core/scripts/run_in_blender.py`、`skills/blender-asset-qa/scripts/qa_check.py`、`skills/blender-asset-qa/scripts/review_shots.py` | 后台入口、资产检查、多视角观察 |
| per-simmons | `scripts/probe_scene.py` | 场景与设备探查入口 |

**最终判断**　六类短板中，区域知识要靠图集和年代档案，参数化与质检有可复用的程序实现，表面质量有可用资产源，照片测量受采集与标尺限制。现有四面图可以支持更严谨的外观复原；没有实测与覆盖时，不应承诺真实结构精度。没有一套新技能能自动替代这些证据。
