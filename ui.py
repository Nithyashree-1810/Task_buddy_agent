import gradio as gr
import requests
import threading
import time
import pandas as pd
from datetime import datetime

# =========================
# Start Flask backend
# =========================
def run_flask():
    import task_reminder_agent
    task_reminder_agent.app.run(debug=False, use_reloader=False)

flask_thread = threading.Thread(target=run_flask)
flask_thread.daemon = True
flask_thread.start()
time.sleep(2)  # wait for Flask to start

API_URL = "http://127.0.0.1:5000"

# =========================
# Helper functions
# =========================
def fetch_tasks(retries=5):
    """Fetch all tasks safely with retries"""
    for _ in range(retries):
        try:
            r = requests.get(f"{API_URL}/tasks")
            r.raise_for_status()
            tasks = r.json()
            if not tasks:
                return pd.DataFrame(columns=["ID","Description","Category","Due","Priority","Status"])
            df = pd.DataFrame(tasks)
            df = df[["id","description","category","due_ts","priority","status"]]
            df.columns = ["ID","Description","Category","Due","Priority","Status"]
            return df
        except Exception as e:
            time.sleep(1)
    return pd.DataFrame(columns=["ID","Description","Category","Due","Priority","Status"])

def add_task(description, category, due, priority, remind_before):
    payload = {
        "description": description,
        "category": category,
        "due": due,
        "priority": priority,
        "remind_before_minutes": remind_before
    }
    try:
        requests.post(f"{API_URL}/tasks", json=payload)
    except:
        pass
    return fetch_tasks()

def mark_done(task_id):
    payload = {"status": "done"}
    try:
        requests.put(f"{API_URL}/tasks/{task_id}", json=payload)
    except:
        pass
    return fetch_tasks()

def on_table_edit(df):
    if df is None:
        return fetch_tasks()
    for idx, row in df.iterrows():
        if str(row["Status"]).lower() == "done":
            mark_done(row["ID"])
    return fetch_tasks()

def style_table(df):
    """Return HTML styled table"""
    if df.empty:
        return "No tasks yet."
    html = '<table style="width:100%; border-collapse: collapse;">'
    html += '<tr style="background-color:#007BFF; color:white;">'
    for col in df.columns:
        html += f'<th style="padding:8px; border:1px solid #ddd;">{col}</th>'
    html += '</tr>'

    now = datetime.utcnow()
    for _, row in df.iterrows():
        due_dt = None
        try:
            if row["Due"]:
                due_dt = datetime.fromisoformat(row["Due"])
        except:
            pass

        # Color coding
        if row["Status"].lower() == "done":
            color = "#d3d3d3"  # gray
        elif due_dt and due_dt < now:
            color = "#f28b82"  # red for overdue
        elif due_dt and (due_dt - now).total_seconds() < 3600*24:
            color = "#fff475"  # yellow for upcoming
        else:
            color = "#ffffff"  # white for normal

        html += f'<tr style="background-color:{color};">'
        for col in df.columns:
            html += f'<td style="padding:8px; border:1px solid #ddd;">{row[col]}</td>'
        html += '</tr>'
    html += '</table>'
    return html

# =========================
# Gradio UI
# =========================
with gr.Blocks() as demo:
    gr.Markdown("## 🎯 Task Reminder Dashboard")

    with gr.Row():
        with gr.Column():
            description = gr.Textbox(label="Task Description")
            category = gr.Textbox(label="Category")
            due = gr.Textbox(label="Due Date (YYYY-MM-DD HH:MM)")
            priority = gr.Dropdown(["low","medium","high"], value="medium", label="Priority")
            remind_before = gr.Number(value=60, label="Remind Before (minutes)")
            add_btn = gr.Button("➕ Add Task")
            refresh_btn = gr.Button("🔄 Refresh Tasks")

        with gr.Column():
            task_table = gr.HTML(value=style_table(fetch_tasks()))

    # Event handlers
    add_btn.click(lambda d,c,due_,p,r: style_table(add_task(d,c,due_,p,r)),
                  inputs=[description, category, due, priority, remind_before],
                  outputs=task_table)
    refresh_btn.click(lambda: style_table(fetch_tasks()),
                      inputs=None,
                      outputs=task_table)

demo.launch()
