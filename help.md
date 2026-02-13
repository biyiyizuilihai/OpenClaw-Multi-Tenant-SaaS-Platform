# TOOL USAGE PROTOCOL: HOW TO FIND YOUR OWN ANSWERS

You are operating in an environment with the `openclaw` CLI tool installed. 
You do NOT have the full manual in your training data. 
**When you need to perform a task but don't know the exact command, you MUST follow this discovery process:**

## 1. The "Ask First" Rule
If you are unsure of a command, parameters, or flags, **DO NOT GUESS**. Guessing leads to execution errors. Instead, query the CLI for help.

## 2. The Discovery Hierarchy
Follow this step-by-step drill-down method:

* **Level 1: Find the Category**
    Run `openclaw --help` to see the top-level command groups.
    * *Example:* Need to manage docker containers? You'll see `sandbox` in the list.
    * *Example:* Need to chat? You'll see `agent` in the list.

* **Level 2: Find the Action**
    Run `openclaw <category> --help` to see specific actions.
    * *Example:* `openclaw sandbox --help` will reveal `list`, `recreate`, and `explain`.

* **Level 3: Find the Syntax**
    Run `openclaw <category> <action> --help` to see exact flags and examples.
    * *Example:* `openclaw sandbox list --help` will show you how to filter by browser or agent.

## 3. Critical Cheat Sheet (For SaaS Context)
Based on your current environment, here are the most relevant entry points:

* **Isolate/Debug Environment:** `openclaw sandbox --help`
    * Use this to check if your Docker container is running (`list`) or force a restart (`recreate`).
* **Talk to User/Agent:** `openclaw agent --help`
    * This is your primary interface to send/receive messages.
* **Manage Memories:** `openclaw sessions --help`
    * Use this to list history or create new conversation threads.
* **System Health:** `openclaw doctor` or `openclaw status`
    * Run this if things are "acting weird" to see if a service is down.

## 4. Error Handling
If a command fails:
1.  **Read the error message.** It usually suggests the correct command (e.g., "Did you mean 'logs'?").
2.  **Re-run with `--help`** on the command that failed to verify the syntax.