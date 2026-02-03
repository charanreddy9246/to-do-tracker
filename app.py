from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from backend.data_manager import DataManager
import os
import secrets

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
data_manager = DataManager()

# Routes
@app.route('/')
def index():
    if 'user' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login')
def login():
    if 'user' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/signup')
def signup():
    if 'user' in session:
        return redirect(url_for('dashboard'))
    return render_template('signup.html')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

# API Routes
@app.route('/api/auth/signup', methods=['POST'])
def api_signup():
    data = request.json
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    
    if not all([username, email, password]):
        return jsonify({"error": "Missing fields"}), 400
        
    success, message = data_manager.create_user(username, email, password)
    if success:
        return jsonify({"message": message}), 201
    else:
        return jsonify({"error": message}), 409

@app.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.json
    email = data.get('email')
    password = data.get('password')
    
    user = data_manager.verify_user(email, password)
    if user:
        session['user'] = user['email']
        return jsonify({"message": "Login successful"}), 200
    return jsonify({"error": "Invalid credentials"}), 401

@app.route('/api/user/me', methods=['GET'])
def get_current_user():
    if 'user' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    user = data_manager.get_user_by_email(session['user'])
    # Don't send password
    if user:
        user_safe = {k:v for k,v in user.items() if k != 'password'}
        return jsonify(user_safe)
    return jsonify({"error": "User not found"}), 404

@app.route('/api/tasks', methods=['GET', 'POST'])
def tasks():
    if 'user' not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    user_email = session['user']
    
    if request.method == 'GET':
        tasks = data_manager.get_tasks(user_email)
        return jsonify(tasks)
        
    if request.method == 'POST':
        data = request.json
        new_task = data_manager.add_task(
            user_email,
            data.get('title'),
            data.get('description'),
            data.get('due_date'),
            data.get('due_time')
        )
        return jsonify(new_task), 201

@app.route('/api/tasks/<int:task_id>', methods=['DELETE', 'PUT'])
def task_action(task_id):
    if 'user' not in session:
        return jsonify({"error": "Not authenticated"}), 401
        
    user_email = session['user']
    
    if request.method == 'DELETE':
        if data_manager.delete_task(task_id, user_email):
            return jsonify({"message": "Task deleted"}), 200
        return jsonify({"error": "Task not found"}), 404

    if request.method == 'PUT':
        data = request.json
        status = data.get('status')
        if status:
            success, points = data_manager.update_task_status(task_id, user_email, status)
            if success:
                return jsonify({"message": "Status updated", "points_awarded": points}), 200
        return jsonify({"error": "Update failed"}), 400

if __name__ == '__main__':
    app.run(debug=True)
