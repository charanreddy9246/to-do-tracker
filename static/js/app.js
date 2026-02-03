document.addEventListener('DOMContentLoaded', () => {
    // Current user state
    let currentUser = null;

    // helper to extract page name
    const path = window.location.pathname;

    // Auth Logic
    const loginForm = document.getElementById('loginForm');
    const signupForm = document.getElementById('signupForm');

    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const email = document.getElementById('email').value;
            const password = document.getElementById('password').value;

            try {
                const res = await fetch('/api/auth/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email, password })
                });

                if (res.ok) {
                    window.location.href = '/dashboard';
                } else {
                    const data = await res.json();
                    alert(data.error || 'Login failed');
                }
            } catch (err) {
                console.error(err);
                alert('An error occurred');
            }
        });
    }

    if (signupForm) {
        signupForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const username = document.getElementById('username').value;
            const email = document.getElementById('email').value;
            const password = document.getElementById('password').value;

            try {
                const res = await fetch('/api/auth/signup', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ username, email, password })
                });

                if (res.ok) {
                    alert('Signup successful! Please login.');
                    window.location.href = '/login';
                } else {
                    const data = await res.json();
                    alert(data.error || 'Signup failed');
                }
            } catch (err) {
                console.error(err);
                alert('An error occurred');
            }
        });
    }

    // Dashboard Logic
    if (path.includes('dashboard')) {
        loadUser();
        loadTasks();

        // Modal logic
        const modal = document.getElementById('addTaskModal');
        const addBtn = document.getElementById('openAddTaskBtn');
        const closeBtn = document.querySelector('.close-btn');

        addBtn.addEventListener('click', () => modal.classList.add('active'));
        closeBtn.addEventListener('click', () => modal.classList.remove('active'));
        window.onclick = (e) => {
            if (e.target == modal) modal.classList.remove('active');
        };

        // Add Task Form
        const addTaskForm = document.getElementById('addTaskForm');
        addTaskForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const title = document.getElementById('taskTitle').value;
            const description = document.getElementById('taskDesc').value;
            const due_date = document.getElementById('taskDate').value;
            const due_time = document.getElementById('taskTime').value;

            try {
                const res = await fetch('/api/tasks', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ title, description, due_date, due_time })
                });

                if (res.ok) {
                    modal.classList.remove('active');
                    addTaskForm.reset();
                    loadTasks(); // reload
                } else {
                    alert('Failed to add task');
                }
            } catch (err) {
                console.error(err);
            }
        });
    }

    async function loadUser() {
        const res = await fetch('/api/user/me');
        if (res.ok) {
            currentUser = await res.json();
            document.getElementById('welcomeUser').textContent = `Welcome, ${currentUser.username}`;
            updatePoints(currentUser.points);
        }
    }

    function updatePoints(points) {
        // Animate points
        const pointsEl = document.getElementById('userPoints');
        const currentVal = parseInt(pointsEl.textContent) || 0;
        animateValue(pointsEl, currentVal, points, 1000);
    }

    async function loadTasks() {
        const res = await fetch('/api/tasks');
        if (res.ok) {
            const tasks = await res.json();
            renderTasks(tasks);
            updateStats(tasks);
        }
    }

    function renderTasks(tasks) {
        const container = document.getElementById('tasksContainer');
        container.innerHTML = '';

        tasks.forEach(task => {
            const el = document.createElement('div');
            el.className = `task-card animate-slide-in ${task.status}`;

            // Check overdue
            const now = new Date();
            const dueDate = new Date(`${task.due_date}T${task.due_time}`);
            if (task.status !== 'completed' && dueDate < now) {
                el.classList.add('overdue');
            }

            el.innerHTML = `
                <h3>${task.title}</h3>
                <div class="task-meta">
                    <span><i class="fas fa-calendar"></i> ${task.due_date}</span>
                    <span><i class="fas fa-clock"></i> ${task.due_time}</span>
                </div>
                <p>${task.description || ''}</p>
                <div class="task-actions">
                    <select class="status-select" onchange="updateTaskStatus(${task.id}, this.value)">
                        <option value="pending" ${task.status === 'pending' ? 'selected' : ''}>Pending</option>
                        <option value="in_progress" ${task.status === 'in_progress' ? 'selected' : ''}>In Progress</option>
                        <option value="completed" ${task.status === 'completed' ? 'selected' : ''}>Completed</option>
                    </select>
                    <button class="btn btn-danger btn-sm" onclick="deleteTask(${task.id})"><i class="fas fa-trash"></i></button>
                </div>
            `;
            container.appendChild(el);
        });
    }

    function updateStats(tasks) {
        const total = tasks.length;
        const completed = tasks.filter(t => t.status === 'completed').length;
        const pending = total - completed;

        animateValue(document.getElementById('totalTasks'), 0, total, 500);
        animateValue(document.getElementById('completedTasks'), 0, completed, 500);
        animateValue(document.getElementById('pendingTasks'), 0, pending, 500);
    }
});

// Global functions for inline calls
async function updateTaskStatus(taskId, newStatus) {
    try {
        const res = await fetch(`/api/tasks/${taskId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: newStatus })
        });

        if (res.ok) {
            const data = await res.json();
            if (data.points_awarded !== 0) {
                // refresh user to get new points total
                const userRes = await fetch('/api/user/me');
                if (userRes.ok) {
                    const user = await userRes.json();
                    // trigger animation via DOM update logic which isn't easily accessible here 
                    // without exposing updatePoints globally or reloading.
                    // Simple reload of display:
                    const pointsEl = document.getElementById('userPoints');
                    animateValue(pointsEl, parseInt(pointsEl.textContent), user.points, 1000);
                }

                // Show toast or alert for points
                if (data.points_awarded > 0) alert(`Compete! +${data.points_awarded} Points!`);
            }
            // re-load tasks to update visuals (overdue styling etc might depend on status if I changed logic, but mostly for consistency)
            // Ideally trigger a re-render. Since 'loadTasks' is inside closure, I might need to reload page or expose it.
            // For simplicity, let's just reload page or make loadTasks global.
            window.location.reload();
        }
    } catch (err) {
        console.error(err);
    }
}

async function deleteTask(taskId) {
    if (!confirm('Are you sure you want to delete this task?')) return;

    try {
        const res = await fetch(`/api/tasks/${taskId}`, { method: 'DELETE' });
        if (res.ok) {
            window.location.reload();
        }
    } catch (err) {
        console.error(err);
    }
}

function animateValue(obj, start, end, duration) {
    let startTimestamp = null;
    const step = (timestamp) => {
        if (!startTimestamp) startTimestamp = timestamp;
        const progress = Math.min((timestamp - startTimestamp) / duration, 1);
        obj.innerHTML = Math.floor(progress * (end - start) + start);
        if (progress < 1) {
            window.requestAnimationFrame(step);
        } else {
            obj.innerHTML = end;
        }
    };
    window.requestAnimationFrame(step);
}
