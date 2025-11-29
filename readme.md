# 🧠 Task Reminder Agent  
**Flask MCP Server + Smart Scheduler + LLM-style Chatbot + Gradio Web UI**

The **Task Reminder Agent** is an intelligent task manager that supports:
- 🗂️ Task creation, listing, updating, deletion  
- ⏰ Automatic due-date reminders  
- 🤖 AI-style conversational task input  
- 🌐 REST API endpoints  
- 💬 Modern **Gradio Chat UI** for interactive task management  
- 🖥️ CLI Chatbot  
- 🧩 Long-term memory storage  

Everything works from a **single Python file** (`task_reminder_agent.py`) plus an optional **Gradio UI** file (`ui.py`).

---

## 🚀 Features

### ✔ 1. **Flask MCP REST API**
Provides endpoints for:
- `/tasks`  
- `/tasks/<id>`  
- `/tasks/upcoming`  
- `/memories`  

### ✔ 2. **Smart Scheduler**
Uses APScheduler to:
- Check due dates every 30 seconds  
- Send console reminders  
- Mark tasks as “reminded”  

### ✔ 3. **LLM-style AI Task Parser**
Simple agent behavior:
- “remind me”, “add” → create task  
- “show”, “what tasks” → show tasks  

### ✔ 4. **Interactive Chatbot**
Run directly in your terminal.

### ✔ 5. **Gradio UI (Web Chat Interface)**
A clean, modern interface built with Gradio:
- Chat with your agent  
- Add tasks  
- View tasks  
- Works like ChatGPT but for your task reminders  

---
# 📁 Project Structure


project/
│
├── task_reminder_agent.py ← Main backend + chatbot + API + scheduler
└── ui.py ← Gradio UI (Web Chat Interface)

---

# 🛠️ Installation

## 1️⃣ Install Python dependencies

Use your **real python** installation:

```bash
"C:\Program Files\Python312\python.exe" -m pip install flask apscheduler python-dateutil gradio requests

▶️ Running the System
1️⃣ Start the backend (API + Scheduler + CLI Chatbot)
python task_reminder_agent.py


This starts:

✔ Flask API

✔ Reminder scheduler

✔ Terminal Chatbot

You will see:

Task Reminder Agent is ready.
Chatbot is active.
Reminders will appear automatically in this terminal.

2️⃣ Run the Gradio Web Chat UI
"C:\Program Files\Python312\python.exe" ui.py


You will get a link:

Running on http://127.0.0.1:7860


Open it in a browser to use your ChatGPT-style Task Assistant.

💬 Gradio UI Preview

The UI supports:

Conversational input

Task creation

Listing tasks

Smart responses from the LLM agent
🔌 REST API Endpoints
## Task Endpoints
Endpoint	Method	Description
/tasks	GET	List all tasks
/tasks	POST	Create a task
/tasks/<id>	GET	Fetch a single task
/tasks/<id>	PUT	Update a task
/tasks/<id>	DELETE	Delete a task
/tasks/upcoming	GET	List tasks due soon

🔌 REST API Endpoints

## Task Endpoints


Endpoint    	Method	    Description
/tasks       	GET          List all tasks
/tasks	        POST	     Create a task
/tasks/<id>	    GET	       Fetch a single task
/tasks/<id>	    PUT	         Update a task
/tasks/<id>	   DELETE	     Delete a task
/tasks/upcoming	 GET	   List tasks due soon


🧠 Memory Endpoints


Endpoint	Method	   Description
/memories	GET	     Read stored long-term memories
/memories	POST	   Add a memory


🧱 Architecture Overview
[User]
  │
  ├── Terminal Chatbot
  ├── Gradio Web Chat UI
  │
[LLM-style Agent Client]
  │  (parses user intent)
  ▼
[Flask MCP Server]
  │
  ├── /tasks API
  ├── /memories API
  │
[SQLite Database] —— [APScheduler Reminder Engine]

🌐 Gradio UI Code (ui.py)
import gradio as gr
import requests

API_URL = "http://127.0.0.1:5000"

def chat(message, history):
    # send to local agent
    resp = requests.post(f"{API_URL}/chat", json={"message": message})
    return resp.json().get("reply", "Agent error.")


with gr.Blocks(title="Task Reminder Agent") as ui:
    gr.Markdown("# 🧠 Task Reminder Chatbot UI")
    chatbot = gr.Chatbot()
    msg = gr.Textbox(label="Your Message")

    def respond(message, chat_history):
        reply = chat(message, chat_history)
        chat_history.append((message, reply))
        return chat_history, ""

    msg.submit(respond, [msg, chatbot], [chatbot, msg])

ui.launch()
