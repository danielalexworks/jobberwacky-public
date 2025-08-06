from . import db
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy



class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.String(128), unique=True, nullable=True)
    job_title = db.Column(db.String(256))
    company = db.Column(db.String(256))
    job_link = db.Column(db.String(512))
    date_applied = db.Column(db.DateTime, default=datetime.utcnow)
    cv_path = db.Column(db.String(512))
    cover_letter_path = db.Column(db.String(512))
    status = db.Column(db.String(64), default="applied")  # e.g., applied, denied, round1, round2, hired
    notes = db.Column(db.Text)
    autoform = db.Column(db.Integer)
    followedup = db.Column(db.Integer, default=0)
    letter = db.Column(db.Text)



class JobListing(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.String(128), unique=True, nullable=False)
    job_title = db.Column(db.String(256))
    responsibilities = db.Column(db.Text)  # JSON string
    required_skills = db.Column(db.Text)
    qualifications = db.Column(db.Text)
    company_name = db.Column(db.String(256))
    company_website = db.Column(db.String(256))
    emails = db.Column(db.String(256))
    people = db.Column(db.String(256))
    links = db.Column(db.String(256))
    roles = db.Column(db.String(256))