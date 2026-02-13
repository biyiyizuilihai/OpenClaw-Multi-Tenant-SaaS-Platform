import os
import shutil
import asyncio
import json
import re
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Request, Form, UploadFile, File
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import bcrypt
from starlette.middleware.sessions import SessionMiddleware
from contextlib import asynccontextmanager

from database import init_db, get_db, User
from saas_factory import OpenClawManager

# --- 初始化 ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    departments = ["marketing", "tech", "government"]
    for dept in departments:
        try:
            factory.create_agent(f"dept_{dept}", agent_type="department", dept_name=dept)
        except Exception as e:
            print(f"⚠️ 部门初始化警告: {e}")
    yield
    print("🛑 服务正在关闭...")

app = FastAPI(title="OpenClaw Enterprise SaaS", lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key="super-secret-key")
templates = Jinja2Templates(directory="views")
factory = OpenClawManager()

# 配置
MAX_QUOTA = 1 * 1024 * 1024 * 1024
STORAGE_ROOT = Path(__file__).resolve().parent / "storage"

# --- 辅助函数 ---
def get_user_workspace(username: str) -> Path:
    return STORAGE_ROOT / f"user_{username}"

def get_current_usage(path: Path) -> int:
    total = 0
    if not path.exists(): return 0
    for p in path.rglob('*'):
        if p.is_file():
            total += p.stat().st_size
    return total

def get_current_user(request: Request):
    user = request.session.get("user")
    if not user: return None
    return user

def get_agent_id(user: dict, target: str):
    if target == 'department':
        return f"dept_{user['department']}"
    return f"user_{user['username']}"

# --- 路由 ---

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    user = get_current_user(request)
    if not user: return RedirectResponse(url="/auth")
    
    ws_path = get_user_workspace(user['username'])
    files = []
    if ws_path.exists():
        files = [f.name for f in ws_path.iterdir() if f.is_file() and not f.name.endswith('.md')]
    
    usage = get_current_usage(ws_path)
    usage_mb = round(usage / (1024 * 1024), 2)
    quota_pct = min(100, int((usage / MAX_QUOTA) * 100))

    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "user": user,
        "files": files,
        "usage_mb": usage_mb,
        "quota_pct": quota_pct
    })

@app.get("/auth", response_class=HTMLResponse)
async def auth_page(request: Request):
    return templates.TemplateResponse("auth.html", {"request": request})

@app.post("/api/register")
async def register(username: str = Form(...), password: str = Form(...), department: str = Form(...), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).filter(User.username == username))
    if result.scalars().first(): return JSONResponse({"error": "用户名已存在"}, 400)
    
    hashed_pw = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    new_user = User(username=username, password_hash=hashed_pw, department=department)
    db.add(new_user)
    await db.commit()
    
    factory.create_agent(f"user_{username}", agent_type="personal")
    return JSONResponse({"success": True})

@app.post("/api/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).filter(User.username == username))
    user = result.scalars().first()
    if not user or not bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
        return JSONResponse({"error": "用户名或密码错误"}, 401)
    
    request.session["user"] = {"username": user.username, "department": user.department}
    return JSONResponse({"success": True})

@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/auth")

@app.post("/api/upload")
async def upload_file(request: Request, file: UploadFile = File(...)):
    user = get_current_user(request)
    if not user: return JSONResponse({"error": "未登录"}, 401)
    
    ws_path = get_user_workspace(user['username'])
    current_usage = get_current_usage(ws_path)
    file.file.seek(0, 2)
    file_size = file.file.tell()
    file.file.seek(0)
    
    if current_usage + file_size > MAX_QUOTA: return JSONResponse({"error": "空间不足"}, 403)
    
    file_path = ws_path / file.filename
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return JSONResponse({"success": True})

@app.post("/api/delete")
async def delete_file(request: Request, item: dict):
    user = get_current_user(request)
    ws_path = get_user_workspace(user['username'])
    file_path = ws_path / item.get("filename")
    if file_path.exists() and file_path.parent == ws_path:
        os.remove(file_path)
        return JSONResponse({"success": True})
    return JSONResponse({"error": "文件不存在"}, 404)

# --- 🔥 新增：获取会话列表 ---
@app.get("/api/sessions")
async def get_sessions(request: Request, target: str = 'personal'):
    user = get_current_user(request)
    if not user: return JSONResponse({"error": "未登录"}, 401)
    
    agent_id = get_agent_id(user, target)
    
    # OpenClaw 官方命令: openclaw sessions list --agent {id} --json
    try:
        proc = await asyncio.create_subprocess_exec(
            "openclaw", "sessions", "list",
            "--agent", agent_id,
            "--json",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()
        
        # 解析 JSON 输出
        try:
            output = stdout.decode().strip()
            # 有时候输出可能包含非JSON的日志前缀，尝试提取 JSON 数组
            if "[" in output:
                output = output[output.find("["):]
            sessions = json.loads(output)
            return JSONResponse({"sessions": sessions})
        except:
            # 如果解析失败，返回空列表 (可能是第一次还没会话)
            return JSONResponse({"sessions": []})
    except Exception as e:
        return JSONResponse({"error": str(e)}, 500)

# --- 🔥 新增：创建新会话 ---
# --- app.py 中的 create_session 修改版 ---
@app.post("/api/sessions/new")
async def create_session(request: Request, data: dict):
    user = get_current_user(request)
    target = data.get("target", "personal")
    agent_id = get_agent_id(user, target)
    
    try:
        # 使用 --json 参数
        proc = await asyncio.create_subprocess_exec(
            "openclaw", "session", "new",
            "--agent", agent_id,
            "--json",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await proc.communicate()
        output = stdout.decode().strip()
        
        # 调试日志：打印 OpenClaw 到底返回了什么
        print(f"DEBUG Session New Output: {output}")

        # 1. 尝试直接解析 JSON
        try:
             res_json = json.loads(output)
             # 有时候 json 包裹在数组里
             if isinstance(res_json, list) and len(res_json) > 0:
                 return JSONResponse({"session_id": res_json[0].get("id")})
             return JSONResponse({"session_id": res_json.get("id")})
        except:
             pass

        # 2. 如果 JSON 解析失败，尝试用正则提取 UUID
        # 匹配标准 UUID (例如: 123e4567-e89b-...)
        match = re.search(r'([a-f0-9\-]{36})', output)
        if match:
             return JSONResponse({"session_id": match.group(1)})
        
        # 3. 如果还是失败，但没有报错，可能是 OpenClaw 版本差异，
        # 我们返回一个由时间戳生成的伪 ID，强迫前端刷新
        import time
        fake_id = f"manual-{int(time.time())}"
        return JSONResponse({"session_id": fake_id})
             
    except Exception as e:
        print(f"Session Create Error: {e}")
        return JSONResponse({"error": str(e)}, 500)
# --- 🔥 修改：聊天接口 (支持 session_id) ---
@app.post("/api/chat")
async def chat(request: Request, data: dict):
    user = get_current_user(request)
    if not user: return JSONResponse({"error": "未登录"}, 401)
    
    message = data.get("message")
    target = data.get("target")
    session_id = data.get("session_id") # 接收前端传来的 ID
    
    agent_id = get_agent_id(user, target)
        
    cmd = ["openclaw", "agent", "--agent", agent_id, "--message", message]
    
    # 如果有 session_id，指定它。如果没有，OpenClaw 会默认使用最近的一个。
    if session_id:
        cmd.extend(["--session", session_id])
    
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        try:
            # 增加 60 秒超时，适应 Docker 冷启动
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=60.0)
        except asyncio.TimeoutError:
            try:
                proc.kill()
                await proc.wait()
            except:
                pass
            return JSONResponse({"error": "Agent 启动超时 (可能正在拉取镜像，请稍后再试)"}, 504)

        output = stdout.decode().strip()
        err_msg = stderr.decode().strip()

        # 捕获 Docker 相关严重错误
        if "permission denied" in err_msg.lower() or "docker not found" in err_msg.lower():
             print(f"Docker Error: {err_msg}")
             return JSONResponse({"error": "服务器 Docker 环境未就绪 (Permission Denied)"}, 500)

        if not output: output = err_msg or "No response"
            
        if "OpenClaw" in output and "◇" in output:
            output = output.split("◇")[-1].strip()
            
        return JSONResponse({"response": output, "agent": agent_id})
        
    except Exception as e:
        return JSONResponse({"error": str(e)}, 500)

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=15019)


