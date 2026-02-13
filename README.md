# 🦞 OpenClaw Multi-Tenant SaaS Platform (PoC)

**A Proof-of-Concept implementation of a multi-tenant AI SaaS platform using FastAPI and OpenClaw.**

This project demonstrates how to build a scalable AI service where every user gets their own persistent, isolated Agent. It implements a **"One User = One Docker Container"** architecture to ensure security and resource isolation.

> **⚠️ Current Status:**
> The business logic, user management, and prompt-level isolation are fully functional. However, due to breaking schema changes in **OpenClaw v2026.2.9**, the physical Docker sandbox fails to initialize (Agents currently run in host mode). **We are seeking community help to resolve the configuration schema issue.**

---

## 🏗️ Architecture

The platform separates **Logical Session State** from **Physical Execution Environments**:

* **Logical Layer (Session):** Managed by OpenClaw's session ID system. Each user has a unique context window.
* **Compute Layer (Docker):** (Goal) Each Agent runs in an ephemeral Docker container (`node:20-slim`).
* **Storage Layer (Bind Mounts):** Host directories (`./storage/user_id`) are mounted into containers at `/workspace`, ensuring data persistence even when containers are destroyed.

```mermaid
graph TD
    User[Web Client] -->|HTTP/WebSocket| API["FastAPI Backend (app.py)"]

    API -->|CLI Command| Gateway[OpenClaw Gateway]

    subgraph Host Server
        Gateway -- Spawns --> ContainerA[Docker Container (User A)]
        Gateway -- Spawns --> ContainerB[Docker Container (User B)]

        StorageA[./storage/user_a] <== Bind Mount ==> ContainerA
        StorageB[./storage/user_b] <== Bind Mount ==> ContainerB
    end

```

---

## ✨ Features

* **🔐 Multi-Tenancy System**:
* Full registration/login flow using SQLite + Bcrypt.
* Automatic workspace creation for new users.


* **🏭 Automated Agent Provisioning**:
* `saas_factory.py` automatically registers new agents into the OpenClaw global registry upon user signup.
* Triggers Gateway hot-reloads dynamically.


* **🎭 Identity Injection (Logical Isolation)**:
* System Prompts (`SOUL.md`) are injected to enforce agent identity.
* Agents believe they are running in `/workspace` and refuse to reveal host information (simulated security).


* **📂 Persistent Storage**:
* File upload/management system that maps directly to the Agent's execution context.



---

## 🚧 Current Limitations & Help Wanted

**The Core Issue: Docker Sandbox Configuration in v2026.2.9**

We have successfully generated the agent configurations, but the OpenClaw Gateway refuses to spin up Docker containers, defaulting to `runtime: direct` (host mode).

### The Technical Blocker

We are facing schema validation errors when trying to apply the Docker sandbox configuration. It appears v2026.2.9 has introduced strict validation logic that rejects previous configuration patterns.

**Attempts made:**

1. **Local Config (`agent/config.json`)**: Configuration is ignored by the Gateway; `openclaw sandbox explain` shows `mode: off`.
2. **Global Config (`openclaw.json`)**: Injecting Docker details (cpu, mounts) into the global registry triggers a **Schema Validation Error**:
> `Unrecognized keys: "ttl", "cpu", "mounts", "runtime"`


3. **Nested Tools Config**: Attempting to nest under `tools.sandbox` (as suggested by `fix-it` hints) has not yet yielded a working schema.

**🙏 Call for Contribution:**
If you have successfully configured a **Docker Sandbox** for a specific Agent in **OpenClaw 2026.2.x**, please check `saas_factory.py` and submit a PR with the correct JSON structure!

---

## 🚀 Getting Started

### Prerequisites

* Linux or macOS
* Python 3.10+
* Docker (Current user must have permission to run `docker` commands)
* **OpenClaw CLI v2026.2.9** installed and authenticated.

### Installation

1. **Clone the repository:**
```bash
git clone https://github.com/your-username/openclaw-saas-poc.git
cd openclaw-saas-poc

```


2. **Install Python dependencies:**
```bash
pip install fastapi uvicorn sqlalchemy aiosqlite bcrypt jinja2 python-multipart

```


3. **Prepare Docker Image:**
Pre-pull the base image to avoid timeouts during the first chat.
```bash
docker pull node:20-slim

```


4. **Run Environment Check:**
We provide a script to verify your Docker permissions and image status.
```bash
python3 check_env.py
# Output should be: ✅ All checks passed!

```



### Running the Platform

Start the FastAPI server:

```bash
python3 app.py

```

* **Access the UI:** Go to `http://localhost:15019`
* **Register a User:** This will trigger the `saas_factory` to create a new Agent.
* **Chat:** Start a conversation. The backend will attempt to spawn a Docker container for your session.

---

## 📂 Project Structure

* `app.py`: Main entry point. Handles HTTP/WebSocket requests and acts as the bridge between the Web UI and OpenClaw CLI.
* `saas_factory.py`: The "Factory" logic. Handles Agent registration, config generation (`config.json`), and Identity injection (`SOUL.md`).
* `check_env.py`: DevOps utility for environment verification.
* `database.py`: Async SQLite database setup.
* `views/`: HTML templates for the frontend.

---

## 📜 License

This project is licensed under the MIT License.

---

**Disclaimer:** This project is a Proof of Concept and is not yet ready for production use due to the sandbox configuration issues mentioned above. Use with caution.