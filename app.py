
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


# -------------------------------
# DATABASE MODELS
# -------------------------------

class Subject(db.Model):
    id = db.Column(db.Integer, primary_key=True)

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

    id = db.Column(db.Integer, primary_key=True)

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

    description = db.Column(db.Text)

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


# -------------------------------
# DATABASE INITIALIZATION
# -------------------------------

def initialize_database():

    with app.app_context():

        db.create_all()

        # Check whether subject_id already exists
        inspector = inspect(db.engine)

        columns = [
            column["name"]
            for column in inspector.get_columns("assignment")
        ]

        # Add subject_id to an older database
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

        # Move older assignments into Uncategorized
        Assignment.query.filter(
            Assignment.subject_id.is_(None)
        ).update(
            {
                Assignment.subject_id: uncategorized.id
            },
            synchronize_session=False
        )

        db.session.commit()


# -------------------------------
# DASHBOARD
# -------------------------------

@app.route("/")
def home():

    assignments = Assignment.query.order_by(
        Assignment.due_date.asc()
    ).all()

    subjects = Subject.query.order_by(
        Subject.name.asc()
    ).all()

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
        selected_subject_id=selected_subject_id
    )


# -------------------------------
# ADD SUBJECT
# -------------------------------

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


# -------------------------------
# SUBJECT DETAILS
# -------------------------------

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


# -------------------------------
# ADD ASSIGNMENT
# -------------------------------

@app.route("/add", methods=["POST"])
def add_assignment():

    title = request.form.get("title", "").strip()
    subject_name = request.form.get("subject", "").strip()
    description = request.form.get("description", "").strip()
    due_date_text = request.form.get("due_date", "").strip()
    priority = request.form.get("priority", "Medium")

    # Validate required fields
    if not title or not subject_name or not due_date_text:
        flash("Please fill in all required fields.")
        return redirect(url_for("home"))

    # Validate priority
    if priority not in ["High", "Medium", "Low"]:
        flash("Invalid priority selected.")
        return redirect(url_for("home"))

    # Validate date: British format DD/MM/YYYY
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

    return_to_subject = request.form.get("return_to_subject")

    if return_to_subject == "yes":
        return redirect(
            url_for("subject_detail", id=subject.id)
        )

    return redirect(url_for("home"))


    # Validate required fields
    if not title or not subject_name or not due_date_text:

        flash("Please fill in all required fields.")

        return redirect(url_for("home"))

    # Validate priority
    if priority not in ["High", "Medium", "Low"]:

        flash("Invalid priority selected.")

        return redirect(url_for("home"))

        # Validate deadline
    try:
        due_date = datetime.strptime(
            due_date_text.strip(),
            "%d/%m/%Y"
        )

    except ValueError:
        flash("Invalid date! Use DD/MM/YYYY.")
        return redirect(url_for("home"))

    if due_date.date() < datetime.now().date():
        flash("Please select today or a future deadline.")
        return redirect(url_for("home"))

    # Find selected subject
    subject = Subject.query.filter_by(
        name=subject_name
    ).first()
    # Create assignment
    assignment = Assignment(
        title=title,
        subject_id=subject.id,
        description=description,
        due_date=due_date,
        priority=priority,
        status="Pending"
    )

    db.session.add(assignment)
    db.session.commit()

    flash("Assignment added successfully!")

    # Return to subject page if submitted from there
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


# -------------------------------
# MARK ASSIGNMENT AS SUBMITTED
# -------------------------------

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


# -------------------------------
# DELETE ASSIGNMENT
# -------------------------------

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


# -------------------------------
# RUN APPLICATION
# -------------------------------

if __name__ == "__main__":

    initialize_database()

    app.run(
        debug=True
    )
