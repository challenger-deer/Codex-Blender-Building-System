# Blender Production System

跨项目的 Codex 建模工作流。只说对象、用途和特殊要求，就可以从统一入口开始。安装目录与桌面文档互相独立。流程的权威源在本仓库 [blender-production](skills/blender-production/SKILL.md)，个人规则和进度留在各自项目。

## 新电脑与更新

准备 Python 3.10+、Codex 和 Blender。复制整个仓库、解压发行包或从本地 Git bundle 克隆。若使用 bundle，用 `git clone Blender-Production-System-v1.0.0.bundle Blender-Production-System`。进入包含 install.py 的目录。下列命令二选一，项目路径改成实际已有的工作目录。下列示例先安装全局规则，再接入项目，也可直接运行带 `--project` 的安装命令一次完成。未指定 `--project` 时只安装全局入口和技能。

**Windows PowerShell**

```powershell
python -X utf8 install.py --dry-run
.\install.ps1
.\install.ps1 --project '..\我的建模项目'
.\install.ps1 --check --project '..\我的建模项目'
```

若本机策略不执行 ps1，使用 `python -X utf8 install.py` 加相同参数即可。安装器不改变执行策略。

**macOS / Linux**

```sh
sh install.sh --dry-run
sh install.sh
sh install.sh --project ../my-models
sh install.sh --check --project ../my-models
```

- 以 CODEX_HOME 或默认用户目录下的 .codex 为目标。`--codex-home` 适合隔离试装。分发两项自定义技能和[已校验的离线依赖](dependencies/README.md)。已有同内容文件跳过，不写配置、MCP、插件、模型、账号或桌面。全局和项目规则仅合并有标记的小段。现有项目状态由人和 Agent 维护，安装器不重写。
- 启动新的 Codex 会话生效。开工前读取全局入口，已接入项目追加本地约定，按需选择专业技能。项目内用 [PROJECT_STATE.md 模板](skills/blender-production/assets/PROJECT_STATE.md) 保存短记录；多资产按子目录分别存放。Git 与用户当前要求优先核实。示例“只把左翼涂层改成哑光，其他不动”，无需用户背诵流程。
- 将源文件改在本仓库并重新运行安装命令。已安装副本出现用户改动时默认停止，先人工合并。安装是文件分发，不自动联网、不自动从云端同步。旧版退役文件会提示复核，避免误删除。换电脑时模型、贴图、项目进度与 Git 历史需随各自的项目迁移。旧项目若保留入口可直接复用。
- 真实写入前备份到 Codex 主目录下的 blender-production/backups/，输出 Backup ID。用 `python install.py --rollback 备份编号 --dry-run` 查看回退，确认后去掉 `--dry-run`。原命令有 `--project` 时传入同一个目录。手写的交接文件独立保留。多次更改按逆序回退。文件被后续修改时拒绝覆盖，先备份并核对。回退只还原该批文件，保留备份和空目录。回退记录限本机使用。

## 验证与故障定位

1. `python install.py --check` 只读检查分发状态。`python tools/check_entry.py --project 项目目录` 使用支持 debug prompt-input 的 Codex 可执行文件检查新会话输入，不发送聊天消息。可加 `--codex 可执行文件` 和 `--global-only`。若缺失，查看主目录、禁用项、上级仓库、项目权限、AGENTS.override.md 和指令大小。规则加载不等同于每次一定遵守，另做[任务验收](tests/scenarios.md)。
2. `python tools/doctor.py --blender 可执行文件` 核对版本。可用环境变量 BLENDER_BIN。若有本地 MCP，在可信的 MCP Python 环境中另加 `--mcp 服务端可执行文件 --port 实际端口` 查询正在监听的本地插件，默认端口 9876。该测试只发现场景信息，不更改模型，不自动安装插件。无 MCP 时用独立后台检查并标注实时窗口未验。
3. [检查命令与边界](skills/blender-production/references/tools.md)覆盖后台场景、几何、材质与交付差异。运行 `python -m unittest discover -s tests -v` 验证安装、升级、回退与冲突保护。设置 BLENDER_BIN 后还会生成临时场景测试 Blender 检查工具，未指定或找不到时标为跳过。自动检查不能证明美术质量、可打印性或实际工程精度。

## 文件入口

- [全局规则](templates/global.md)和[项目约定](templates/AGENTS.md)负责启动；本仓库根目录 AGENTS.md 只指导系统维护。
- [流程选择](skills/blender-production/references/routing.md)、[制作与版本](skills/blender-production/references/production.md)、[资料取证](skills/blender-production/references/research.md)、[阶段验收](skills/blender-production/references/verification.md)。
- [中国农村建筑](skills/chinese-rural-architecture/SKILL.md)保留苏北、巢湖、环巢湖和皖中资料。原桌面流程与选型指南已整理为[历史案例](skills/blender-production/references/cases/)，不作为其他资产的默认工序。

参考 [Codex 指令加载](https://learn.chatgpt.com/docs/agent-configuration/agents-md) 与 [技能选择](https://learn.chatgpt.com/docs/build-skills)。
