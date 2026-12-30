import os
import sqlite3
import tempfile
from flask import Flask, request, jsonify, send_from_directory
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__, static_folder="static")
requests = Counter("cloudtask_requests_total", "API requests", ["method"])

DEFAULT_DB = os.path.join(tempfile.gettempdir(), "tasks.db")
DB = os.environ.get("DB_PATH", DEFAULT_DB)

def connect():
    db_dir = os.path.dirname(DB)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, title TEXT NOT NULL, done INTEGER DEFAULT 0)")
    return c

@app.get("/")
def home():
    return send_from_directory("static", "index.html")

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

@app.get("/api/tasks")
def tasks():
    requests.labels("GET").inc()
    with connect() as c:
        return jsonify([dict(r) for r in c.execute("SELECT * FROM tasks ORDER BY id")])

@app.post("/api/tasks")
def add():
    title = (request.get_json(silent=True) or {}).get("title", "").strip()
    if not title or len(title) > 200:
        return {"error": "Title must contain 1-200 characters"}, 400
    requests.labels("POST").inc()
    with connect() as c:
        cur = c.execute("INSERT INTO tasks(title) VALUES(?)", (title,))
        return {"id": cur.lastrowid, "title": title, "done": 0}, 201

@app.patch("/api/tasks/<int:task_id>")
def complete(task_id):
    with connect() as c:
        c.execute("UPDATE tasks SET done=1 WHERE id=?", (task_id,))
    return {"ok": True}

@app.delete("/api/tasks/<int:task_id>")
def delete(task_id):
    with connect() as c:
        c.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    return {"ok": True}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)