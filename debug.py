# debug_factory.py
from saas_factory import ClawdbotManager

factory = ClawdbotManager()
print("正在生成 user_毕晓宇 的强隔离配置...")

# 强制重新创建 agent，写入最新的 AGENTS.md 和 config.json
success = factory.create_agent("user_毕晓宇", agent_type="personal")

if success:
    print("✅ 配置生成成功！")
    print(f"配置文件路径: {factory.system_agents_root}/user_毕晓宇/config.json")
else:
    print("❌ 生成失败，请检查报错。")