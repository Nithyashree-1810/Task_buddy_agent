"""
Interactive Task Reminder Agent — Flask MCP + Scheduler + Chatbot
Single-file implementation
"""

from flask import Flask, request, jsonify, g
import sqlite3
from datetime import datetime, timedelta, timezone
import uuid
from dateutil import parser as dateparser
from apscheduler.schedulers.background import BackgroundScheduler
import threading
import requests

DB_PATH = 'task_reminder.db'
app = Flask(__name__)

# ============================================================
# DATABASE CONNECTION
# ============================================================
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db:
        db.close()


# ============================================================
# DATABASE INITIALIZATION
# ============================================================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id TEXT PRIMARY KEY,
        description TEXT NOT NULL,
        category TEXT,
        due_ts TIMESTAMP,
        priority TEXT,
        status TEXT DEFAULT 'pending',
        remind_before_minutes INTEGER DEFAULT 1440,
        reminded INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    c.execute("""
    CREATE TABLE IF NOT EXISTS memories (
        id TEXT PRIMARY KEY,
        key TEXT,
        value TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()

init_db()


# ============================================================
# ROOT ENDPOINT
# ============================================================
@app.route('/')
def index():
    return "Task Reminder MCP Server is running!"


# ============================================================
# TASK ENDPOINTS
# ============================================================
@app.route('/tasks', methods=['GET'])
def list_tasks():
    db = get_db()
    rows = db.execute("SELECT * FROM tasks ORDER BY due_ts IS NULL, due_ts").fetchall()
    return jsonify([dict(r) for r in rows])


@app.route('/tasks', methods=['POST'])
def add_task():
    data = request.get_json()
    description = data.get('description')
    category = data.get('category')
    priority = data.get('priority', 'medium')
    remind_before = int(data.get('remind_before_minutes', 1440))
    due = data.get('due')

    if not description:
        return jsonify({'error': 'description required'}), 400

    due_ts = None
    if due:
        try:
            parsed = dateparser.parse(due)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            due_ts = parsed.isoformat()
        except Exception as e:
            return jsonify({'error': 'invalid due', 'detail': str(e)}), 400

    task_id = str(uuid.uuid4())
    db = get_db()
    db.execute("""
        INSERT INTO tasks (id, description, category, due_ts, priority, remind_before_minutes)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (task_id, description, category, due_ts, priority, remind_before))
    db.commit()

    return jsonify({'id': task_id}), 201


@app.route('/tasks/<task_id>', methods=['GET'])
def get_task(task_id):
    db = get_db()
    row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not row:
        return jsonify({'error': 'task not found'}), 404
    return jsonify(dict(row))


@app.route('/tasks/<task_id>', methods=['PUT'])
def update_task(task_id):
    data = request.get_json()
    db = get_db()

    row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not row:
        return jsonify({'error': 'task not found'}), 404

    description = data.get('description', row['description'])
    category = data.get('category', row['category'])
    priority = data.get('priority', row['priority'])
    status = data.get('status', row['status'])
    remind_before = data.get('remind_before_minutes', row['remind_before_minutes'])

    due_ts = row['due_ts']
    if 'due' in data:
        if data['due'] is None:
            due_ts = None
        else:
            try:
                parsed = dateparser.parse(data['due'])
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=timezone.utc)
                due_ts = parsed.isoformat()
            except:
                return jsonify({'error': 'invalid due'}), 400

    db.execute("""
        UPDATE tasks SET description=?, category=?, priority=?, status=?, 
        remind_before_minutes=?, due_ts=? WHERE id=?
    """, (description, category, priority, status, remind_before, due_ts, task_id))
    db.commit()

    return jsonify({'updated': True})


@app.route('/tasks/<task_id>', methods=['DELETE'])
def delete_task(task_id):
    db = get_db()
    row = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if not row:
        return jsonify({'error': 'task not found'}), 404

    db.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    db.commit()

    return jsonify({'deleted': True})


@app.route('/tasks/upcoming', methods=['GET'])
def upcoming_tasks():
    db = get_db()
    now = datetime.now(timezone.utc)
    limit = now + timedelta(hours=24)
    rows = db.execute("SELECT * FROM tasks WHERE due_ts IS NOT NULL").fetchall()

    upcoming = []
    for r in rows:
        due_dt = dateparser.parse(r['due_ts'])
        if due_dt.tzinfo is None:
            due_dt = due_dt.replace(tzinfo=timezone.utc)
        if now <= due_dt <= limit:
            upcoming.append(dict(r))

    return jsonify(upcoming)


# ============================================================
# MEMORY ENDPOINTS
# ============================================================
@app.route('/memories', methods=['GET'])
def list_memories():
    db = get_db()
    rows = db.execute("SELECT * FROM memories ORDER BY created_at DESC").fetchall()
    return jsonify([dict(r) for r in rows])


@app.route('/memories', methods=['POST'])
def add_memory():
    data = request.get_json()
    key = data.get('key')
    value = data.get('value')

    if not key or not value:
        return jsonify({'error': 'key and value required'}), 400

    mem_id = str(uuid.uuid4())
    db = get_db()
    db.execute("INSERT INTO memories (id, key, value) VALUES (?, ?, ?)",
               (mem_id, key, value))
    db.commit()

    return jsonify({'id': mem_id}), 201


# ============================================================
# REMINDER SCHEDULER
# ============================================================
def send_reminder(task):
    msg = f"REMINDER: {task['description']} is due at {task['due_ts']} (priority: {task['priority']})"
    print("\n" + msg + "\n")

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE tasks SET reminded = 1 WHERE id=?", (task['id'],))
    conn.commit()
    conn.close()


def check_and_send_reminders():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()

        rows = c.execute("""
            SELECT * FROM tasks
            WHERE due_ts IS NOT NULL AND status != 'done' AND reminded = 0
        """).fetchall()

        now = datetime.now(timezone.utc)

        for r in rows:
            due_dt = dateparser.parse(r['due_ts'])
            if due_dt.tzinfo is None:
                due_dt = due_dt.replace(tzinfo=timezone.utc)

            remind_time = due_dt - timedelta(minutes=r['remind_before_minutes'])

            if remind_time <= now:
                send_reminder(dict(r))

        conn.close()
    except Exception as e:
        print("Error in reminder check:", e)


scheduler = BackgroundScheduler()
scheduler.add_job(check_and_send_reminders, 'interval', seconds=30)
scheduler.start()


# ============================================================
# LLM AGENT
# ============================================================
def agent_client(user_message):
    text = user_message.lower()

    if "remind me" in text or "add task" in text:
        return {
            'action': 'create_task',
            'description': user_message,
            'due': None,
            'category': 'general',
            'priority': 'medium',
            'remind_before_minutes': 60
        }

    if "show" in text or "list" in text:
        return {'action': 'list_tasks'}

    return {'action': 'clarify', 'message': 'I didn’t understand, can you rephrase?'}


# ============================================================
# CHAT ENDPOINT FOR UI
# ============================================================
@app.route('/chat', methods=['POST'])
def chat_api():
    data = request.get_json()
    message = data.get('message')

    if not message:
        return jsonify({'error': 'message required'}), 400

    response = agent_client(message)

    if response['action'] == 'create_task':
        r = requests.post("http://127.0.0.1:5000/tasks", json=response)
        return jsonify(r.json())

    if response['action'] == 'list_tasks':
        r = requests.get("http://127.0.0.1:5000/tasks")
        return jsonify(r.json())

    return jsonify({'message': response['message']})


# ============================================================
# TERMINAL CHATBOT
# ============================================================
def run_chatbot():
    print("=== Task Reminder Chatbot ===")
    print("Type 'exit' to quit.")

    while True:
        msg = input("\nYou: ")
        if msg.lower() in ('exit', 'quit'):
            print("Goodbye!")
            break

        resp = agent_client(msg)

        if resp['action'] == 'create_task':
            r = requests.post("http://127.0.0.1:5000/tasks", json=resp)
            print("Agent:", r.text)

        elif resp['action'] == 'list_tasks':
            r = requests.get("http://127.0.0.1:5000/tasks")
            print("Agent:", r.json())

        else:
            print("Agent:", resp['message'])


# ============================================================
# MAIN ENTRYPOINT
# ============================================================
if __name__ == "__main__":
    print("Task Reminder Agent is running...")
    print("Reminders will appear here.\n")

    def run_flask():
        app.run(debug=True, use_reloader=False)

    t = threading.Thread(target=run_flask)
    t.daemon = True
    t.start()

    run_chatbot()
