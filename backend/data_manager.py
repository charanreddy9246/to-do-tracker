import json
import os
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
USERS_FILE = os.path.join(DATA_DIR, 'users.json')
TASKS_FILE = os.path.join(DATA_DIR, 'tasks.json')

class DataManager:
    def __init__(self):
        self._ensure_data_dir()
        self._ensure_file(USERS_FILE, {"users": []})
        self._ensure_file(TASKS_FILE, {"tasks": []})

    def _ensure_data_dir(self):
        if not os.path.exists(DATA_DIR):
            os.makedirs(DATA_DIR)

    def _ensure_file(self, filepath, default_content):
        if not os.path.exists(filepath):
            with open(filepath, 'w') as f:
                json.dump(default_content, f, indent=4)

    def _read_json(self, filepath):
        try:
            with open(filepath, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _write_json(self, filepath, data):
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=4)

    # User Methods
    def create_user(self, username, email, password):
        data = self._read_json(USERS_FILE)
        users = data.get("users", [])
        
        # Check if email already exists
        if any(u['email'] == email for u in users):
            return False, "Email already registered"
        
        hashed_password = generate_password_hash(password)
        new_user = {
            "username": username,
            "email": email,
            "password": hashed_password,
            "points": 0
        }
        users.append(new_user)
        self._write_json(USERS_FILE, {"users": users})
        return True, "User created successfully"

    def verify_user(self, email, password):
        data = self._read_json(USERS_FILE)
        users = data.get("users", [])
        for user in users:
            if user['email'] == email:
                if check_password_hash(user['password'], password):
                    return user
        return None

    def get_user_by_email(self, email):
        data = self._read_json(USERS_FILE)
        users = data.get("users", [])
        for user in users:
            if user['email'] == email:
                return user
        return None

    # Task Methods
    def get_tasks(self, user_email):
        data = self._read_json(TASKS_FILE)
        tasks = data.get("tasks", [])
        return [t for t in tasks if t['user_email'] == user_email]

    def add_task(self, user_email, title, description, due_date, due_time):
        data = self._read_json(TASKS_FILE)
        tasks = data.get("tasks", [])
        
        new_id = 1
        if tasks:
            new_id = max(t['id'] for t in tasks) + 1
            
        new_task = {
            "id": new_id,
            "user_email": user_email,
            "title": title,
            "description": description,
            "due_date": due_date,
            "due_time": due_time,
            "status": "pending",  # pending, in-progress, completed
            "created_at": datetime.now().isoformat()
        }
        tasks.append(new_task)
        self._write_json(TASKS_FILE, {"tasks": tasks})
        return new_task

    def update_task_status(self, task_id, user_email, new_status):
        data = self._read_json(TASKS_FILE)
        tasks = data.get("tasks", [])
        task_found = False
        points_awarded = 0
        
        for task in tasks:
            if task['id'] == task_id and task['user_email'] == user_email:
                old_status = task['status']
                task['status'] = new_status
                task_found = True
                
                # Reward logic: If completing a task for the first time
                if new_status == 'completed' and old_status != 'completed':
                    points_awarded = 10
                    self._add_points(user_email, points_awarded)
                elif old_status == 'completed' and new_status != 'completed':
                    # Optional: deduct points if un-completing? Let's keep it simple and not deduct for now to accept mistakes,
                    # or could deduct to prevent exploit. Let's deduct.
                    points_awarded = -10
                    self._add_points(user_email, points_awarded)
                break
                
        if task_found:
            self._write_json(TASKS_FILE, {"tasks": tasks})
            return True, points_awarded
        return False, 0

    def delete_task(self, task_id, user_email):
        data = self._read_json(TASKS_FILE)
        tasks = data.get("tasks", [])
        initial_len = len(tasks)
        tasks = [t for t in tasks if not (t['id'] == task_id and t['user_email'] == user_email)]
        
        if len(tasks) < initial_len:
            self._write_json(TASKS_FILE, {"tasks": tasks})
            return True
        return False

    def _add_points(self, user_email, points):
        data = self._read_json(USERS_FILE)
        users = data.get("users", [])
        for user in users:
            if user['email'] == user_email:
                user['points'] = user.get('points', 0) + points
                if user['points'] < 0: user['points'] = 0 # No negative points
                break
        self._write_json(USERS_FILE, {"users": users})
