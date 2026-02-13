---
name:ClawdBot 操作手册
description：ClawdBot 操作手册，包含基本操作、高级功能、故障排除等。
---

# 1. 核心架构原理
   - Clawdbot 是一个 AI Agent 运行环境 (Runner)。
   - 采用 Client-Gateway 架构：
     - Gateway (网关): 守护进程 (端口 18789)，负责 WebSocket 连接、鉴权、加载配置。它是系统的"心脏"。
     - Agent (智能体): 运行在沙箱中的执行单元。
     - Session (会话): 短期记忆，存储在内存/JSONL文件中。
     - Memory (记忆): 长期记忆，存储在 storage 目录的 Markdown 文件中。

# 2. 关键进程
   - node (clawdbot-gateway): 网关进程，通常占用 50-100MB 内存。
   - python (app.py): 如果使用 FastAPI 托管，这是业务服务器。

# 3. 配置文件层级
   - 全局注册表: ~/.clawdbot/clawdbot.json (定义有哪些 Agent)。
   - Agent 配置: ~/.clawdbot/agents/{id}/config.json (定义隔离、模型、技能)。
   - 身份设定: {workspace}/SOUL.md (定义性格、安全边界)。

# 4. 刷新与重载 (Reload)
   - 场景: 修改了 config.json 或 saas_factory.py 后。
   - 命令: `clawdbot gateway --force`
   - 效果: 网关会重新读取所有配置文件，不中断现有连接的情况下更新逻辑。

# 5. 内存管理
   - 长期运行可能导致 Context Window 溢出。
   - 解决方案: 删除 sessions 目录下的文件可重置短期记忆。


