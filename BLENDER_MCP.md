# Blender 实时连接与 MCP 配置

[返回安装说明](README.md) · [新建项目接入](README.md#新建项目后怎么接入)

先确定需要的能力。安装 97 个技能、接入项目、连接 Blender 是独立操作。下列方案按需选择，无需全部安装。

| 需求 | 选择 | 边界 |
|---|---|---|
| 制作、检查、渲染磁盘上的工程副本 | 后台 Blender | 无需 MCP，读不到其他窗口的未保存修改 |
| 只读查看场景、相机、未保存状态和对象 | [随包只读窗口](README.md#blender-与实时查询) | 不用第三方插件，只能查加载了随包脚本的窗口 |
| 让客户端直接调用第三方 Blender 工具 | [原生 MCP](#原生-mcp) | 工具权限由服务端、插件及客户端决定，可能允许执行代码 |
| 已有本地 stdio 服务，希望几个客户端复用只读查询 | [脚本桥接](#脚本桥接) | 客户端须能运行本机 Python。不会在客户端工具列表中注册 MCP |

## 原生 MCP

下面以第三方 [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) 为例。它与本仓库独立发布。已有可用服务时先做第 3 步验证，避免重复注册。不要与随包的 `live_scene.py` 混用安装步骤。

### 1. 准备 Blender 端

1. 保存当前工作，在测试工程中验证。按 [uv 安装指南](https://docs.astral.sh/uv/getting-started/installation/) 安装 uv。打开新终端，执行 `uvx --version`。后续 uvx 命令首次运行通常需要联网下载第三方程序。
2. 确认信任上游后，按其[插件安装说明](https://github.com/ahujasid/mcp-for-blender#installation)执行 `uvx mcp-for-blender install-addon`。如果有多个 Blender 版本，核对插件安装到了实际使用的版本。
3. 在 Blender 的「编辑 → 偏好设置 → 插件」启用 **MCP for Blender**。在 3D 视图按 N 打开侧栏，找到同名面板。若服务未运行，点 **Start MCP Server**。默认连接本机端口 `9876`，自定义端口时客户端启动的服务也要使用匹配的 `BLENDER_PORT`。
4. 只对受信任的本机环境开放连接。第三方插件可能执行 Python。不要把端口暴露到公网，也不要为测试自动批准全部工具。

### 2. 在使用的客户端注册服务

四端可以分别保存配置。首次验证时只连接一个客户端、一个 Blender 窗口，切换客户端前先断开旧服务。下面均为本地 stdio 方式，`9876` 是服务连接 Blender 插件的端口，不能当作 HTTP MCP 地址。

**Codex**（已安装 Codex CLI）

```powershell
codex mcp list
# 没有同名配置再添加
codex mcp add blender -- uvx mcp-for-blender
codex mcp list
```

没有 CLI 时，可按 [Codex MCP 文档](https://developers.openai.com/codex/mcp/) 在用户配置目录的 `config.toml` 中合并下列段落。已通过 CLI 添加时跳过此项。不要覆盖整个文件或重复同名段落。

```toml
[mcp_servers.blender]
command = "uvx"
args = ["mcp-for-blender"]
env = { BLENDER_HOST = "127.0.0.1", BLENDER_PORT = "9876" }
```

**Claude Code**（用户级，供本机多个项目使用）

```powershell
claude mcp list
# 没有同名配置再添加
claude mcp add --transport stdio --scope user blender -- uvx mcp-for-blender
claude mcp list
```

在新会话用 `/mcp` 查看连接状态。范围和授权见 [Claude Code MCP 文档](https://code.claude.com/docs/en/mcp)。

**DSH 和 WorkBuddy**：先确认当前版本提供自定义本地 stdio 服务入口。若有，分别在 MCP 服务或自定义连接器设置中填写下表。各版本支持的入口可能不同，参考 [DSH MCP](https://github.com/deepseek-ai/deepseek-harness/blob/master/docs/subsystems/mcp.zh.md) 与 [WorkBuddy 连接器](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Connector)。若只支持远程 URL 或管理员禁用了自定义服务，可按下节使用脚本桥接进行只读查询。不要把 Codex 的 TOML 直接复制到其他客户端。

| 字段 | 值 |
|---|---|
| 名称 | `blender` |
| 传输方式 | `stdio` |
| 命令 | `uvx`，图形客户端找不到时用完整路径 |
| 参数 | 单个参数 `mcp-for-blender`，数组输入框填 `["mcp-for-blender"]` |
| 环境变量 | `BLENDER_HOST=127.0.0.1`、`BLENDER_PORT=9876`，端口与插件一致 |

### 3. 验证实际连接

重启客户端或重新加载 MCP，在测试项目新开会话发送：

> 只用当前客户端的原生 Blender MCP 查询场景，报告实际调用的工具、场景名和物体数量。若能列实例，先列出并核对目标。不要改动、保存或执行建模代码。没有可用工具就说明，不要改用后台脚本。

将结果同 Blender 当前窗口对照。服务出现在列表里只代表已注册。建议在空白测试场景手动添加一个对象，先不保存，重复查询以确认实时变化。服务未返回的字段应标为未知。

## 脚本桥接

用于已安装的可信本地服务。以下命令在本系统解压目录执行，示例使用 Codex，也可选 `claude`、`dsh`、`workbuddy` 或 `all`。不带 `--project` 不会接入新项目。

**选择一条适合本机的安装命令**，示例路径请替换为实际文件：

```powershell
# A. 已有本机专用的 blender-local 目录及配套 Blender 端
python -X utf8 install.py --agent codex --use-codex-bridge

# B. 已有独立的 stdio 服务程序
python -X utf8 install.py --agent codex --mcp "D:\Tools\mcp-for-blender.exe"

# C. 已有 Python 服务端及装好依赖的解释器
python -X utf8 install.py --agent codex --mcp "D:\Tools\venv\Scripts\python.exe" --mcp-script "D:\Tools\server.py"
```

A 依赖现有的 `CODEX_HOME/blender-local/server.py`、同目录的 `venv` 和配套的 Blender 端。普通 Codex 安装和本发行包都不附带这套私有服务。B 需要能直接运行的服务程序，不能只传 `uvx` 或把命令和参数拼成路径。C 的服务脚本由指定解释器执行。

设置保存在各客户端主目录的 `blender-production/runtime.json`，以后不带桥接参数更新会沿用原配置。要撤回本次写入可按 [README 回滚步骤](README.md#更新备份和回滚)操作。安装器回滚不会删除另行添加的原生 MCP 或第三方插件。

**验证脚本桥接**。使用安装输出中的脚本路径，以下为 Codex 示例：

```powershell
$codexDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$rt = Join-Path $codexDir 'skills/blender-production/scripts/runtime.py'
python -X utf8 $rt status
python -X utf8 $rt tools
```

先确认 `status` 显示 `configured (unprobed)`，表示已记录路径、尚未验证连接。若为 `not configured`，后续命令默认使用随包只读接口，不能证明 MCP 可用。不要加 `--local`，它会强制使用随包接口。

- `tools` 返回 `list_instances` 时，执行 `python -X utf8 $rt list_instances`，核对窗口，再执行 `python -X utf8 $rt get_scene_info --instance "实例编号"`。
- 只有单窗口接口时，执行 `python -X utf8 $rt get_scene_info`。支持 `list_objects` 时可把操作名换成该名称，按需加 `--start 0`。
- 这只验证独立 Python 脚本的只读查询。客户端原生 MCP 需要在客户端内单独验证。

## 常见问题

| 现象 | 检查方法 |
|---|---|
| 已有 97 个技能，找不到 MCP 工具 | 技能安装与原生服务注册分开检查。确认客户端已启用该服务并获授权 |
| 终端能运行 uvx，客户端找不到 | PowerShell 执行 `(Get-Command uvx).Source`，macOS / Linux 执行 `command -v uvx`，用绝对路径作为命令 |
| 能列工具，查不到场景 | 检查 Blender 插件、面板运行状态、端口和重复运行的服务。先排除多个客户端抢用同一连接 |
| `list_instances` 返回空列表 | 确认使用的是随包脚本还是已有桥接。随包接口只识别已加载 `live_scene.py` 的窗口 |
| 已接入项目，但新目录没有规则 | 参考[新建项目接入](README.md#新建项目后怎么接入)，无需重装 MCP |
