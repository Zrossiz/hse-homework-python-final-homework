import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

from dotenv import load_dotenv

load_dotenv()


TASKS_FILE = os.getenv("TASKS_FILE", "tasks.txt")


class Task:
    def __init__(self, title, priority, task_id, is_done=False):
        self.title = title
        self.priority = priority
        self.id = task_id
        self.isDone = is_done

    def to_dict(self):
        return {
            "title": self.title,
            "priority": self.priority,
            "id": self.id,
            "isDone": self.isDone,
        }


class TaskManager:
    def __init__(self):
        self.tasks = []
        self.last_id = 0
        self.load_tasks()

    def load_tasks(self):
        if os.path.exists(TASKS_FILE):
            if os.path.getsize(TASKS_FILE) == 0:
                self.tasks = []
                return

            try:
                with open(TASKS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)

                if not isinstance(data, list):
                    self.tasks = []
                    return

                self.tasks = [
                    Task(t["title"], t["priority"], t["id"], t["isDone"]) for t in data
                ]
                if self.tasks:
                    self.last_id = max(t.id for t in self.tasks)

            except Exception:
                self.tasks = []
        else:
            self.tasks = []

    def save_tasks(self):
        with open(TASKS_FILE, "w", encoding="utf-8") as f:
            json.dump([t.to_dict() for t in self.tasks], f, indent=4)

    def create_task(self, title, priority):
        self.last_id += 1
        new_task = Task(title, priority, self.last_id)
        self.tasks.append(new_task)
        self.save_tasks()
        return new_task

    def get_all_tasks(self):
        return [t.to_dict() for t in self.tasks]

    def complete_task(self, task_id):
        for t in self.tasks:
            if t.id == task_id:
                t.isDone = True
                self.save_tasks()
                return True
        return False


task_manager = TaskManager()


class RequestHandler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def do_GET(self):
        if self.path == "/tasks":
            tasks = task_manager.get_all_tasks()
            self.send_json(tasks)
        else:
            self.send_error(404, "Not found")

    def do_POST(self):
        if self.path == "/tasks":
            content_length = int(self.headers["Content-Length"])
            body = self.rfile.read(content_length)
            data = json.loads(body)

            title = data.get("title")
            priority = data.get("priority")

            if not title or not priority:
                self.send_error(400, "Fields 'title' and 'priority' are required")
                return

            new_task = task_manager.create_task(title, priority)
            self.send_json(new_task.to_dict(), status=201)
            return

        if self.path.startswith("/tasks/") and self.path.endswith("/complete"):
            try:
                task_id = int(self.path.split("/")[2])
            except:
                self.send_error(400, "Invalid task ID")
                return

            if task_manager.complete_task(task_id):
                self.send_response(200)
                self.end_headers()
            else:
                self.send_error(404, "Task not found")
            return

        self.send_error(404, "Not found")


def run():
    server = HTTPServer(("0.0.0.0", 8080), RequestHandler)
    print("Server running at http://localhost:8080")
    server.serve_forever()


if __name__ == "__main__":
    run()
