import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret")

# ---- Database config (SQLite locally; Postgres on Render) ----
db_url = os.getenv("DATABASE_URL", "sqlite:///tasks.db")
# Heroku/Render sometimes provide postgres://, but SQLAlchemy wants postgresql://
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# ---- Model ----
class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.Time, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Task {self.title} {self.date} {self.time}>"

# ---- Routes ----
@app.route("/", methods=["GET"])
def index():
    # Optional date filter: /?date=YYYY-MM-DD
    date_str = request.args.get("date")
    q = Task.query
    if date_str:
        try:
            the_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            q = q.filter(Task.date == the_date)
        except ValueError:
            flash("Invalid date filter", "error")

    tasks = q.order_by(Task.date.desc(), Task.time.asc()).all()
    return render_template("index.html", tasks=tasks, date_filter=date_str or "")

@app.route("/add", methods=["POST"])
def add():
    title = request.form.get("title", "").strip()
    date_str = request.form.get("date", "").strip()
    time_str = request.form.get("time", "").strip()
    notes = request.form.get("notes", "").strip()

    if not title or not date_str or not time_str:
        flash("Task, Date, and Time are required.", "error")
        return redirect(url_for("index"))

    try:
        d = datetime.strptime(date_str, "%Y-%m-%d").date()
        t = datetime.strptime(time_str, "%H:%M").time()
    except ValueError:
        flash("Invalid date/time format.", "error")
        return redirect(url_for("index"))

    db.session.add(Task(title=title, date=d, time=t, notes=notes))
    db.session.commit()
    flash("Task added.", "success")
    return redirect(url_for("index"))

@app.route("/edit/<int:task_id>", methods=["GET", "POST"])
def edit(task_id):
    task = Task.query.get_or_404(task_id)
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        date_str = request.form.get("date", "").strip()
        time_str = request.form.get("time", "").strip()
        notes = request.form.get("notes", "").strip()

        if not title or not date_str or not time_str:
            flash("Task, Date, and Time are required.", "error")
            return redirect(url_for("edit", task_id=task_id))

        try:
            task.title = title
            task.date = datetime.strptime(date_str, "%Y-%m-%d").date()
            task.time = datetime.strptime(time_str, "%H:%M").time()
            task.notes = notes
            db.session.commit()
            flash("Task updated.", "success")
        except ValueError:
            flash("Invalid date/time format.", "error")

        return redirect(url_for("index"))

    # GET
    return render_template("edit.html", task=task)

@app.route("/delete/<int:task_id>", methods=["POST"])
def delete(task_id):
    task = Task.query.get_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    flash("Task deleted.", "success")
    return redirect(url_for("index"))

# Create tables on first run
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
