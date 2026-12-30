# 先决定交付，再组合专业知识

**先读用户动词**。规划给工序和风险，审核给证据；局改先隔离对象、属性、材质与机位；从零制作先解决比例；还原则先判断参考图能证明什么。先从技能目录读取主技能的 SKILL.md，支持技能在相应阶段才读。安装包中的专业技能位于与本技能同级的目录。缺少技能时从已知步骤继续可验证的部分，按研究指南补缺。支持技能的示例预算、约定和固定轮次应服从当前交付。

## 按成品确定取舍

| 交付 | 优先确定 | 后续验证 |
|---|---|---|
| 静态照片级展示、可编辑工程 | 相机、观察距离、近景材质、分件与修改器 | 同机位试渲染、侧逆光和源件复开。无须默认合并、减面或绑定 |
| 树脂/FDM 打印 | 最终毫米尺寸、工艺、材料、拆件、装配方式和支撑面 | 读[打印](../workflows/print.md)。在导出副本验实体和切片 |
| 动画、机械演示 | 运动模式、帧率、范围、枢轴、中间帧和变形 | 读[运动](../workflows/motion.md)。动作优先于倒角、服装和静帧精修 |
| 实时引擎 | 引擎版本、距离和性能限制、实例、碰撞、坐标 | 按需选 asset-optimization、lod-pipeline、collision-proxy、export-pipeline 与 unity-export、unreal-export 或 godot-export；读[实时](../workflows/realtime.md) |
| 工业加工或有载荷要求 | 尺寸来源、公差、配合、目标格式、验证责任 | 区分视觉、运动演示和制造数据。依需转交参数化 CAD 与专业校核，未验证时不承诺制造适用性 |

## 按对象选择主技能

| 对象 | 优先选用 | 具体先查 |
|---|---|---|
| 飞机、车辆、船只 | vehicle-artist，配 hard-surface | 读[硬表面](../workflows/hard-surface.md)。具体型别、截面、特征线、舱段、活动部位 |
| 齿轮、机械臂、机甲、工业零件 | hard-surface，可动加 rigging，重复件可用 procedural-modeling | 传动关系、轴心、自由度、行程、边缘连续性 |
| 家具、生活用品、单体道具 | prop-artist 或 blender-modeler | 接触面、受力关系、握持和实际尺度 |
| 人物、手办、动物和幻想生物 | character-artist 或 creature-artist，按需 sculpting、hair-groom、cloth-sim | 读[有机形体](../workflows/organic.md)。姿态、重心、剪影、负空间、面部与体块 |
| 住宅、厂房、历史建筑 | archviz；中国乡村住宅再读 chinese-rural-architecture | 读[建筑与场景](../workflows/environment.md)。年代、尺度、开间、结构与使用痕迹 |
| 街区、地形、室内、植被 | environment-artist、scene-assembly，按需 set-dressing、geometry-nodes、vegetation-artist | 视线、路径、模块接缝、实例密度、远近层次 |
| 混合主体 | 按最影响验收的工作选主技能，拆成部件 | 机械义肢按转轴，软组织按变形；统一接口、尺寸、坐标和风格 |
| 未覆盖题材 | blender-modeler 加相近的工艺，再查专项资料 | 确认该物件最有辨识度的结构、使用方式、容易画错的地方 |

**风格是叠加条件**。赛博朋克选 sci-fi-punk-worlds；若要求霓虹复古再读 neon-retrofuturism。写实选 realistic-style，二次元选 anime-style，手绘选 hand-painted-style。先从构图、比例、色相占比和表面语言解释风格，避免整场统一发光或做旧。材质、纹理、UV、灯光、镜头、渲染和合成分别按需查 materials、texture-workflow、uv-workflow、lighting、camera-cinematography、rendering、compositing。

**处理多个交付物**。同一架飞机用于展示与游戏时保留高精可编辑母版，从副本制作引擎网格。机甲手办若只要渲染图，不启动打印验收。仅改赛博朋克街道灯光时，优先 lighting，保留镜头、建筑与人物；不能为了调色重做街区。
