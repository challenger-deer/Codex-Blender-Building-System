# 依赖边界

- 离线包来自 [arjun988/blender-skills 对应提交](https://github.com/arjun988/blender-skills/tree/7738b6a02d974a4c6c40ae071ac9e5976b104f26/.claude/skills)。仅保留 .claude/skills 中与原机一致的 95 个入口与 175 份 Markdown 资料，使用 LF。许可证见 [MIT 原文](LICENSE.blender-skills.txt)，版本、提交与包校验值见 [lock.json](lock.json)。不运行上游初始化器，不引入上游 MCP 配置。
- [previous.json](previous.json) 只记录旧版自定义农村建筑入口及校验示例的原文件摘要。内容完全匹配才可迁移入口末尾空行与可移植路径示例。其他同名异文默认停止，先核对差异。升级锁定包需对照源版本、授权及现有用户变体，在临时目录运行完整测试。
- 系统安装使用 Python 3.10+ 标准库。Blender、驱动、插件和受信任的 MCP 桥接单独准备。本机验证组合为 Blender 5.3.1、[MCP for Blender](https://github.com/ahujasid/mcp-for-blender) 的 mcp-for-blender 2.7.1、插件 2.11 与 Python mcp 1.30.0。其他组合先检查实际能力。不迁移本机虚拟环境、认证或密钥。
