
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from pathlib import Path
from datetime import datetime
from sqlalchemy import inspect, text

app = Flask(__name__)

app.secret_key = "duemate-local-secret"

# Create instance folder if it does not exist
Path("instance").mkdir(exist_ok=True)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///duemate.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# =====================================
# DATABASE MODELS
# =====================================

class Subject(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    assignments = db.relationship(
        "Assignment",
        backref="subject_record",
        lazy=True
    )


class Assignment(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    title = db.Column(
        db.String(150),
        nullable=False
    )

    # Old database compatibility
    subject = db.Column(
        db.String(100),
        nullable=False
    )

    subject_id = db.Column(
        db.Integer,
        db.ForeignKey("subject.id"),
        nullable=True
    )

    description = db.Column(
        db.Text
    )

    due_date = db.Column(
        db.DateTime,
        nullable=False
    )

    priority = db.Column(
        db.String(20),
        default="Medium"
    )

    status = db.Column(
        db.String(20),
        default="Pending"
    )


class Reminder(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    title = db.Column(
        db.String(150),
        nullable=False
    )

    message = db.Column(
        db.Text
    )

    reminder_date = db.Column(
        db.DateTime,
        nullable=False
    )

    is_read = db.Column(
        db.Boolean,
        default=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.now
    )

    # Existing database compatibility
    subject = db.Column(
        db.String(100),
        nullable=False,
        default="General"
    )

    subject_id = db.Column(
        db.Integer,
        nullable=True
    )

    description = db.Column(
        db.Text
    )

    due_date = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.now
    )

    priority = db.Column(
        db.String(20),
        default="Medium"
    )

    status = db.Column(
        db.String(20),
        default="Pending"
    )
    # Supports the existing database column
    subject = db.Column(
        db.String(100),
        nullable=False,
        default="General"
    )

    message = db.Column(db.Text)

    reminder_date = db.Column(
        db.DateTime,
        nullable=False
    )

    is_read = db.Column(db.Boolean, default=False)

    created_at = db.Column(
        db.DateTime,
        default=datetime.now
    )

# =====================================
# DATABASE INITIALIZATION
# =====================================

def initialize_database():

    with app.app_context():

        # Create missing tables without deleting existing data
        db.create_all()

        inspector = inspect(db.engine)

        columns = [
            column["name"]
            for column in inspector.get_columns("assignment")
        ]

        # Add subject_id to older databases if missing
        if "subject_id" not in columns:

            with db.engine.begin() as connection:

                connection.execute(
                    text(
                        "ALTER TABLE assignment "
                        "ADD COLUMN subject_id INTEGER"
                    )
                )

        # Create Uncategorized subject if necessary
        uncategorized = Subject.query.filter_by(
            name="Uncategorized"
        ).first()

        if not uncategorized:

            uncategorized = Subject(
                name="Uncategorized"
            )

            db.session.add(uncategorized)
            db.session.commit()

        # Assign older assignments without a subject
        Assignment.query.filter(
            Assignment.subject_id.is_(None)
        ).update(
            {
                Assignment.subject_id: uncategorized.id
            },
            synchronize_session=False
        )

        db.session.commit()


# =====================================
# DASHBOARD
# =====================================

@app.route("/")
def home():

    assignments = Assignment.query.order_by(
        Assignment.due_date.asc()
    ).all()

    subjects = Subject.query.order_by(
        Subject.name.asc()
    ).all()
    
    # Get 3 upcoming custom reminders
    dashboard_reminders = Reminder.query.filter(
        Reminder.reminder_date >= datetime.now()
    ).order_by(
        Reminder.reminder_date.asc()
    ).limit(3).all()

    total = len(assignments)

    pending = sum(
        assignment.status == "Pending"
        for assignment in assignments
    )

    submitted = sum(
        assignment.status == "Submitted"
        for assignment in assignments
    )

    overdue = sum(
        assignment.status != "Submitted"
        and assignment.due_date < datetime.now()
        for assignment in assignments
    )

    selected_subject_id = request.args.get(
        "subject_id",
        type=int
    )

    return render_template(
        "index.html",
        assignments=assignments,
        subjects=subjects,
        total=total,
        pending=pending,
        submitted=submitted,
        overdue=overdue,
        selected_subject_id=selected_subject_id,
        dashboard_reminders=dashboard_reminders
    )


# =====================================
# ADD SUBJECT
# =====================================

@app.route("/add-subject", methods=["POST"])
def add_subject():

    name = request.form.get(
        "name", ""
    ).strip()

    if not name:

        flash("Please enter a subject name.")
        return redirect(url_for("home"))

    existing = Subject.query.filter_by(
        name=name
    ).first()

    if existing:

        flash("This subject already exists.")
        return redirect(url_for("home"))

    subject = Subject(name=name)

    db.session.add(subject)
    db.session.commit()

    flash("Subject added successfully!")

    return redirect(url_for("home"))


# =====================================
# SUBJECT DETAILS
# =====================================

@app.route("/subject/<int:id>")
def subject_detail(id):

    subject = db.get_or_404(
        Subject, id
    )

    assignments = Assignment.query.filter_by(
        subject_id=subject.id
    ).order_by(
        Assignment.due_date.asc()
    ).all()

    return render_template(
        "subject.html",
        subject=subject,
        assignments=assignments
    )


# =====================================
# ADD ASSIGNMENT
# =====================================

@app.route("/add", methods=["POST"])
def add_assignment():

    title = request.form.get(
        "title", ""
    ).strip()

    subject_name = request.form.get(
        "subject", ""
    ).strip()

    description = request.form.get(
        "description", ""
    ).strip()

    due_date_text = request.form.get(
        "due_date", ""
    ).strip()

    priority = request.form.get(
        "priority", "Medium"
    )

    # Validate required fields
    if not title or not subject_name or not due_date_text:

        flash("Please fill in all required fields.")
        return redirect(url_for("home"))

    # Validate priority
    if priority not in ["High", "Medium", "Low"]:

        flash("Invalid priority selected.")
        return redirect(url_for("home"))

    # Validate date
    try:

        due_date = datetime.strptime(
            due_date_text,
            "%d/%m/%Y"
        )

    except ValueError:

        flash("Invalid date! Use DD/MM/YYYY. Example: 05/01/2027")
        return redirect(url_for("home"))

    # Validate future date
    if due_date.date() < datetime.now().date():

        flash("Please select today or a future deadline.")
        return redirect(url_for("home"))

    # Find subject
    subject = Subject.query.filter_by(
        name=subject_name
    ).first()

    if not subject:

        flash("Please select an existing subject.")
        return redirect(url_for("home"))

    # Create assignment
    assignment = Assignment(
        title=title,
        subject=subject.name,
        subject_id=subject.id,
        description=description,
        due_date=due_date,
        priority=priority,
        status="Pending"
    )

    db.session.add(assignment)
    db.session.commit()

    flash("Assignment added successfully!")

    return_to_subject = request.form.get(
        "return_to_subject"
    )

    if return_to_subject == "yes":

        return redirect(
            url_for(
                "subject_detail",
                id=subject.id
            )
        )

    return redirect(url_for("home"))


# =====================================
# MARK ASSIGNMENT AS SUBMITTED
# =====================================

@app.route("/submit/<int:id>", methods=["POST"])
def submit_assignment(id):

    assignment = db.get_or_404(
        Assignment, id
    )

    assignment.status = "Submitted"

    db.session.commit()

    flash("Assignment marked as submitted!")

    if assignment.subject_id:

        return redirect(
            url_for(
                "subject_detail",
                id=assignment.subject_id
            )
        )

    return redirect(url_for("home"))


# =====================================
# DELETE ASSIGNMENT
# =====================================

@app.route("/delete/<int:id>", methods=["POST"])
def delete_assignment(id):

    assignment = db.get_or_404(
        Assignment, id
    )

    subject_id = assignment.subject_id

    db.session.delete(assignment)
    db.session.commit()

    flash("Assignment deleted successfully!")

    if subject_id:

        return redirect(
            url_for(
                "subject_detail",
                id=subject_id
            )
        )

    return redirect(url_for("home"))


# =====================================
# REMINDERS DASHBOARD
# =====================================

@app.route("/reminders")
def reminders():

    today = datetime.now().date()

    custom_reminders = Reminder.query.order_by(
        Reminder.reminder_date.asc()
    ).all()

    assignments = Assignment.query.filter_by(
        status="Pending"
    ).order_by(
        Assignment.due_date.asc()
    ).all()

    overdue_assignments = []
    due_today = []
    due_tomorrow = []
    upcoming_assignments = []

    for assignment in assignments:

        deadline = assignment.due_date.date()
        days_left = (deadline - today).days

        if days_left < 0:

            overdue_assignments.append(assignment)

        elif days_left == 0:

            due_today.append(assignment)

        elif days_left == 1:

            due_tomorrow.append(assignment)

        elif days_left <= 7:

            upcoming_assignments.append(assignment)

    unread_count = sum(
        not reminder.is_read
        for reminder in custom_reminders
    )

    return render_template(
        "reminders.html",
        custom_reminders=custom_reminders,
        overdue_assignments=overdue_assignments,
        due_today=due_today,
        due_tomorrow=due_tomorrow,
        upcoming_assignments=upcoming_assignments,
        unread_count=unread_count
    )
# =====================================
# ADD CUSTOM REMINDER
# =====================================

@app.route("/add-reminder", methods=["POST"])
def add_reminder():

    title = request.form.get(
        "title", ""
    ).strip()

    message = request.form.get(
        "message", ""
    ).strip()

    reminder_date_text = request.form.get(
        "reminder_date", ""
    ).strip()

    # Validate required fields
    if not title or not reminder_date_text:

        flash("Please enter a reminder title and date.")
        return redirect(url_for("reminders"))

    # British date format: DD/MM/YYYY
    try:

        reminder_date = datetime.strptime(
            reminder_date_text,
            "%d/%m/%Y"
        )

    except ValueError:

        flash("Enter date in DD/MM/YYYY format.")
        return redirect(url_for("reminders"))

    # Create custom reminder
    reminder = Reminder(

        title=title,

        subject="General",

        message=message,

        reminder_date=reminder_date,

        description=message,

        due_date=reminder_date,

        priority="Medium",

        status="Pending"
    )

    db.session.add(reminder)

    try:

        db.session.commit()

    except Exception:

        db.session.rollback()

        flash("Unable to save reminder. Please try again.")

        return redirect(url_for("reminders"))

    flash("Your reminder was created successfully!")

    return redirect(url_for("reminders"))

# =====================================
# MARK REMINDER AS READ
# =====================================

@app.route("/reminder/read/<int:id>", methods=["POST"])
def mark_reminder_read(id):

    reminder = db.get_or_404(
        Reminder, id
    )

    reminder.is_read = True

    db.session.commit()

    flash("Reminder marked as read.")

    return redirect(url_for("reminders"))


# =====================================
# DELETE CUSTOM REMINDER
# =====================================

@app.route("/reminder/delete/<int:id>", methods=["POST"])
def delete_reminder(id):

    reminder = db.get_or_404(
        Reminder, id
    )

    db.session.delete(reminder)
    db.session.commit()

    flash("Reminder dismissed.")

    return redirect(url_for("reminders"))


# =====================================
# RUN APPLICATION
# =====================================

if __name__ == "__main__":

    initialize_database()

    app.run(
        debug=True
    )
