# Blender Building System

让 Claude Code、DeepSeek Harness（DSH）、WorkBuddy 和 Codex 使用同一套 Blender 建模工作流。每个客户端一次安装 **97 个技能**，包括建模总控、中国农村建筑、95 个专业技能和 175 份上游参考资料。建模时根据用途和对象选读专业技能。跨客户端交接使用项目里的 `PROJECT_STATE.md` 和实际工程文件。

> **用户级规则自动追加，项目级规则手动复制。** 安装一次即可。新建建模项目时，直接[复制项目规则](#新建项目后怎么接入)，无需重复安装或运行 PowerShell。
>
> 安装技能不会自动配置 Blender MCP。后台制作无需 MCP。要查询或操作已打开的 Blender，请看[实时连接与 MCP 配置](BLENDER_MCP.md)。

## 快速安装

准备 Python 3.10+、要使用的客户端和 Blender。Windows 解压后双击 **[install.cmd](install.cmd)**，选择客户端，**「项目」留空**，点击「安装 / 更新」。图形界面需要 Tk。安装后开启新会话。

**Codex 用户级规则**会自动追加到 `~/.codex/AGENTS.md` 末尾。设置了 `CODEX_HOME` 时使用该目录。文件不存在就创建，已有内容保留。重复安装不会重复追加，升级只更新原有标记段。请勿把仓库根目录的 `AGENTS.md` 复制到项目，它是系统维护说明。

<details>
<summary>其他安装方式与各客户端目录</summary>

在解压目录任选一条命令。macOS / Linux 可将 `python` 换成 `python3`。

| 客户端 | 安装 / 更新 | 用户技能目录 | 用户级规则 |
|---|---|---|---|
| Codex | `python -X utf8 install.py --agent codex` | `~/.codex/skills` | `~/.codex/AGENTS.md` |
| DeepSeek Harness | `python -X utf8 install.py --agent dsh` | `~/.dsh/skills` | `~/.dsh/AGENTS.md` |
| Claude Code | `python -X utf8 install.py --agent claude` | `~/.claude/skills` | `~/.claude/CLAUDE.md` |
| WorkBuddy 桌面端 | `python -X utf8 install.py --agent workbuddy` | `~/.workbuddy/skills` | 随总控技能加载，确认技能已启用 |

`--agent all` 安装四端，`--agent auto` 按已有目录或命令检测，省略时默认 Codex。支持 `CLAUDE_CONFIG_DIR`、`DSH_HOME`、`CODEX_HOME`。若 Codex 规则未生效，检查实际用户目录及同级 `AGENTS.override.md`，参见[规则加载顺序](https://developers.openai.com/codex/guides/agents-md/)。

</details>

## 新建项目后怎么接入

在建模项目根目录新建 **`AGENTS.md`**，点击下面代码框右上角的复制按钮，粘贴并保存。文件已存在就追加到末尾，已有同名标记段时无需重复粘贴。然后从项目根目录开启新会话。普通项目跳过这一步。

```markdown
<!-- blender-production:start -->
## Blender 项目约定

本项目的三维资产工作从 `blender-production` 开始。定位当前资产目录及 PROJECT_STATE.md，多资产时按用户所指的文件或目录区分。检查工程版本、未保存修改和已有 Git 差异。若同名源文件互相冲突，先核对内容。不得仅按修改时间覆盖。
按用户要求选择制作、局改、验收或咨询。制作时先写明本轮目标、保持不变的部分与验收方式，使用独立版本；完成阶段或中断交接时更新对应状态文件。用户要求“先 Git”就在动手前完成本地提交并核实范围，未要求不自动提交或推送。仅在用户要求的范围内推进。
<!-- blender-production:end -->
```

Codex 和 DSH 共用这份 `AGENTS.md`。Claude Code 将同一段复制到项目根目录的 `CLAUDE.md`。WorkBuddy 在项目中创建 `.codebuddy/rules/blender-production.md`，复制以下完整内容：

<details>
<summary>展开 WorkBuddy 专用复制框</summary>

```markdown
---
alwaysApply: true
---

## Blender 建模与交付

收到 Blender 或三维资产制作、还原、局改、审核、渲染、打印准备、绑定、动画或导出任务时，先读取并应用 `blender-production` 的 SKILL.md。按技能列表中的位置定位；若列表里缺失，查 ~/.workbuddy下的 skills/blender-production/SKILL.md。按用途、对象、风格和本轮范围选所需专业技能。
接续建模或在建模项目中收到“继续”时，先查对应资产的 PROJECT_STATE.md，核对实际源工程、保留项和上次验收，再做本轮工作。缺工具或技能要说明并按已有证据处理。纯问答、软件开发及其他无关工作无需启动制作或修改文件。

## Blender 项目约定

本项目的三维资产工作从 `blender-production` 开始。定位当前资产目录及 PROJECT_STATE.md，多资产时按用户所指的文件或目录区分。检查工程版本、未保存修改和已有 Git 差异。若同名源文件互相冲突，先核对内容。不得仅按修改时间覆盖。
按用户要求选择制作、局改、验收或咨询。制作时先写明本轮目标、保持不变的部分与验收方式，使用独立版本；完成阶段或中断交接时更新对应状态文件。用户要求“先 Git”就在动手前完成本地提交并核实范围，未要求不自动提交或推送。仅在用户要求的范围内推进。
```

</details>

手动复制只添加项目规则。首次制作时可由助手按[交接模板](skills/blender-production/assets/PROJECT_STATE.md)建立 `PROJECT_STATE.md`，已有记录继续沿用。

## 安装后怎么用

新会话可以直接说「先规划一栋 2000 年前后的安徽巢湖农村自建房，暂不动工程」。应先读取总控，按选路表读取建筑及农村专项技能，区分参考依据与推测。接手时换客户端打开同一项目，说明资产并说「继续」，检查它是否先读交接记录、比对工程版本和上次验收。多个资产分别在子目录维护状态，避免多个客户端同时编辑同一份文件。

## Blender 与实时查询

[从零配置 Blender MCP、复用已有桥接和排查连接问题](BLENDER_MCP.md)。先选一种连接方式。下方 `launch` 和 `--local` 演示的是随包只读窗口，不能用来验证原生 MCP。

安装器离线分发技能及工具，不安装 Blender、驱动或第三方插件，不覆盖客户端的 MCP 配置。制作和渲染可通过后台 Blender 完成。安装时可用 `--blender "实际可执行文件路径"` 固定版本，未指定时依次检查 BLENDER_BIN、PATH 和常见目录。多版本时先选定目标。

安装完成后运行输出中的 `runtime.py status` 命令。以默认安装的 Claude Code 为例，PowerShell 下可执行：

```powershell
$rt = Join-Path $HOME '.claude/skills/blender-production/scripts/runtime.py'
python -X utf8 $rt status
python -X utf8 $rt launch
python -X utf8 $rt list_instances --local
python -X utf8 $rt get_scene_info --local --instance "上一步的实例编号"
python -X utf8 $rt list_objects --local --instance "上一步的实例编号" --start 0
```

- **随包只读窗口**。可选的 `launch` 单独启动 Blender，加载 [只读脚本](skills/blender-production/scripts/live_scene.py)。已有窗口保持不变，也可在 Blender 文本编辑器中打开并运行该脚本一次。脚本通过当前用户的 `~/.blender-production/live` 交换场景路径、未保存状态、相机和对象列表等信息，不开网络端口，不执行请求中的代码，不永久修改启动设置。窗口关闭后会话结束，异常退出可能留下过期文件。用 `--local` 明确查询这种会话。
- **已有 MCP**。原生工具优先。如果客户端能运行 Python，可在安装命令后加 `--mcp "可信的本地 stdio 服务程序路径"`，Python 服务使用 `--mcp "解释器路径" --mcp-script "服务脚本路径"`。已有受信任的 `CODEX_HOME/blender-local/venv` 和 `server.py` 时，可选 `--use-codex-bridge`。只记录可执行路径，不复制虚拟环境或账号。服务程序能以当前用户身份执行代码，只使用自己信任的来源。
- **验证桥接**。把上例的 `status` 改为 `tools`，随后省略 `--local` 查询 MCP。需要 stdio JSON-RPC 服务提供 `get_scene_info`，可选支持 `list_instances` 和 `list_objects`。多实例服务先列窗口再传 ID。该辅助程序只转发这三种查询，不授予模型写权限。后台检查只能证明磁盘副本的状态。未运行原生客户端时，文件检查和脚本测试无法证明会话能自动触发。
- **版本和场景诊断**。可运行 `python tools/doctor.py --blender "实际路径"`。使用第三方 mcp-for-blender 时，可在已装 mcp 包的 Python 环境加 `--mcp "服务程序路径" --port 9876` 测试对应插件。

## 更新、备份和回滚

安装器校验[离线依赖](dependencies/README.md)及技能入口。重复安装同版跳过相同文件。升级时使用新版仓库再执行原安装命令。各端全部预检通过才写入，发现同名异文或本地修改会停止。Codex、DSH、Claude Code 的规则仅合并标记段。WorkBuddy 使用独立项目规则。已有交接记录不会被安装覆盖。

首次写入或更新时会输出 Backup ID，备份在各客户端主目录的 `blender-production/backups/`。按更新的相反顺序回滚，使用原来的客户端选择和备份编号。旧版安装时若指定了项目，回滚时仍需选择原项目。手动粘贴的项目规则不由安装器回滚。自动检测的客户端集合也需一致。在初次安装后已编辑的文件会阻止回滚，先核对并单独保留自己的改动。回滚仅还原该批文件，保留备份和空目录。

```powershell
.\install.ps1 --agent all --rollback 备份编号 --dry-run
.\install.ps1 --agent all --rollback 备份编号
```

## 开发与验收

- `python -X utf8 install.py --agent all --root "../临时安装目录"` 将四个主目录隔离到指定位置，项目参数仍指向实际路径。单独测试 Codex 仍支持 `--codex-home`。
- `python -X utf8 -m unittest discover -s tests -v` 检查安装、升级、冲突保护、回滚和模拟 MCP。设置 BLENDER_BIN 可实测后台工程与随包只读接口。
- Codex 支持 `debug prompt-input` 时，用 `python tools/check_entry.py --project 项目目录` 检查新会话输入。各客户端分别按[实际任务验收表](tests/scenarios.md)验证，记录客户端和模型版本。自动检查无法证明美术质量。
- 核心资料包括[建模总控](skills/blender-production/SKILL.md)、[专业技能选择](skills/blender-production/references/routing.md)、[中国农村建筑](skills/chinese-rural-architecture/SKILL.md)、[制作与版本](skills/blender-production/references/production.md)、[检查与交付](skills/blender-production/references/verification.md)及[交接模板](skills/blender-production/assets/PROJECT_STATE.md)。仓库根目录 AGENTS.md 只用于维护本系统。

客户端接入参考 [Claude Code 技能](https://code.claude.com/docs/en/skills)、[DSH 技能](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/skill/skill-filesystem/README.zh.md)、[DSH 规则](https://github.com/deepseek-ai/deepseek-harness/blob/master/packages/context/agent-instructions/README.md)、[WorkBuddy 项目](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Project)、[Codex 项目规则](https://learn.chatgpt.com/docs/agent-configuration/agents-md)。
