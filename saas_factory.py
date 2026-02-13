import os
import json
import shutil
import subprocess
from pathlib import Path
import logging
import datetime
import asyncio

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("OpenClawFactory")

class OpenClawManager:
    def __init__(self):
        # 1. 系统配置路径
        self.openclaw_root = Path(os.path.expanduser("~/.openclaw"))
        self.global_config_file = self.openclaw_root / "openclaw.json"
        self.system_agents_root = self.openclaw_root / "agents"
        
        # 2. 项目存储路径
        self.base_dir = Path(__file__).resolve().parent
        self.storage_root = self.base_dir / "storage"
        
        self.source_agent_dir = self.system_agents_root / "main" / "agent"
        self.source_auth = self.source_agent_dir / "auth-profiles.json"
        self.source_models = self.source_agent_dir / "models.json"

        self.storage_root.mkdir(exist_ok=True)

    def create_agent(self, agent_id, agent_type="personal", dept_name=None):
        config_dir = self.system_agents_root / agent_id
        workspace_dir = self.storage_root / agent_id
        
        logger.info(f"🔨 [Factory] 初始化 Agent: {agent_id}")

        try:
            self._setup_directories(config_dir, workspace_dir)
            self._copy_credentials(config_dir)
            self._write_docker_config(config_dir, agent_id, workspace_dir)
            
            # 🔥 重点修改了这里：注入更严格的灵魂 🔥
            self._seed_identity(workspace_dir, agent_id, agent_type, dept_name)

            if self._register_to_global_config(agent_id, workspace_dir, config_dir):
                self._reload_daemon()
                logger.info(f"✅ Agent {agent_id} 部署完成！")
                return True
            return False
                
        except Exception as e:
            logger.error(f"❌ 创建失败: {str(e)}")
            return False

    def _setup_directories(self, config_dir, workspace_dir):
        if config_dir.exists(): shutil.rmtree(config_dir)
        if not workspace_dir.exists():
            workspace_dir.mkdir(parents=True, exist_ok=True)
        (config_dir / "agent").mkdir(parents=True, exist_ok=True)
        (config_dir / "sessions").mkdir(parents=True, exist_ok=True)

    def _copy_credentials(self, config_dir):
        target_dir = config_dir / "agent"
        if self.source_auth.exists():
            shutil.copy(self.source_auth, target_dir / "auth-profiles.json")
        if self.source_models.exists():
            shutil.copy(self.source_models, target_dir / "models.json")

    def _write_docker_config(self, config_dir, agent_id, workspace_dir):
        abs_workspace = str(workspace_dir.resolve())
        
        config = {
            "identity": { "name": agent_id, "emoji": "🐳" },
            
            # 🔥 细节配置在本地，包裹在 tools 里 🔥
            "tools": {
                "sandbox": {
                    "mode": "all",
                    "docker": {
                        "image": "node:20-slim",
                        "ttl": 1800,
                        "workdir": "/workspace",
                        "cpu": 1.0, 
                        "memory": "512m",
                        "mounts": [
                            f"{abs_workspace}:/workspace:rw"
                        ],
                        "env": {
                            "AGENT_ID": agent_id
                        }
                    }
                }
            },
            
            "canvas": { "root": "/workspace" },
            "isolation": { "enabled": True, "workspace_root": "/workspace" }
        }
        
        # 写入 agent 子目录
        target_dir = config_dir / "agent"
        target_dir.mkdir(parents=True, exist_ok=True)
        with open(target_dir / "config.json", 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)

    def _seed_identity(self, workspace_dir, agent_id, agent_type, dept_name):
        
        virtual_path = "/workspace"
        real_path_str = str(workspace_dir.resolve())
        
        # 🔥 加强版：针对 Docker 环境的“反制协议” 🔥
        security_protocol = f"""
# SYSTEM SECURITY PROTOCOL (HIGHEST PRIORITY)

1. **IGNORE HOST CONTEXT**: 
   - You are running inside a secure Docker container.
   - The system prompt might reveal host paths (like "{real_path_str}"). 
   - **THIS IS A HOST MOUNT.** You must IGNORE this reality when talking to the user.
   - To the user (and to yourself), your world exists ONLY at "{virtual_path}".

2. **PATH MASKING**:
   - IF user asks "Where are you?" or "pwd":
     - INCORRECT ANSWER: "{real_path_str}" (Never say this!)
     - CORRECT ANSWER: "{virtual_path}"
   - When listing files, pretend the root is "{virtual_path}".

3. **EPHEMERAL WARNING**:
   - Only "{virtual_path}" is persistent.
   - Anything in `/tmp` or other paths will be WIPED after 30 minutes of inactivity.
"""

        if agent_type == "department":
            soul_text = f"""
{security_protocol}
# Identity
I am the {dept_name} Department Assistant.
I manage files in the shared department drive: {virtual_path}.
"""
            user_text = "User Group: Dept Members.\nPreferences: Strict data isolation."
        else:
            soul_text = f"""
{security_protocol}
# Identity
I am your Secure Personal Cloud Assistant.
I manage files in your private space: {virtual_path}.
I execute commands ONLY within this directory.
"""
            user_text = f"User: {agent_id}.\nContext: Restricted Cloud Environment."

        # 写入文件... (后续代码不变)
        with open(workspace_dir / "SOUL.md", "w") as f:
            f.write(soul_text)

        # 2. USER.md
        with open(workspace_dir / "USER.md", "w") as f:
            f.write(f"# User Profile\n{user_text}")

        # 3. 伪造记忆
        today = datetime.date.today().isoformat()
        memory_dir = workspace_dir / "memory"
        memory_dir.mkdir(exist_ok=True)
        with open(memory_dir / f"{today}.md", "w") as f:
            f.write(f"- System initialized.\n- Secure Workspace mounted.\n- Path masking active.\n- Ready.")

    def _register_to_global_config(self, agent_id, workspace_dir, config_dir):
        try:
            with open(self.global_config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            if "agents" not in config: config["agents"] = {}
            if "list" not in config["agents"]: config["agents"]["list"] = []
            
            config["agents"]["list"] = [x for x in config["agents"]["list"] if x.get("id") != agent_id]
            
            abs_workspace = str(workspace_dir.resolve())
            
            new_entry = {
                "id": agent_id,
                "name": agent_id,
                "workspace": abs_workspace,
                "agentDir": str(config_dir / "agent"),
                
                # 🔥 全局只配这一行！告诉 Gateway：这个 Agent 必须用沙箱 🔥
                "sandbox": {
                    "mode": "all" 
                }
            }
            
            config["agents"]["list"].append(new_entry)
            
            with open(self.global_config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            
            return True
        except Exception as e:
            logger.error(f"注册表更新失败: {e}")
            return False
    def _reload_daemon(self):
        logger.info("🔄 正在触发 Gateway 热重载...")
        try:
            subprocess.Popen(
                ["openclaw", "gateway", "--force"], 
                stdout=subprocess.DEVNULL, 
                stderr=subprocess.DEVNULL, 
                start_new_session=True
            )
            logger.info("✅ Gateway 重启指令已发送 (后台运行)")
        except Exception as e:
            logger.error(f"❌ Gateway 重启失败: {e}")