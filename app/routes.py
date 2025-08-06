from flask import Blueprint, render_template, request, jsonify, redirect, url_for, session
from selenium_utils import get_direct_apply_jobs, getScriptJobs
from job_listing_analyzer import JobListingAnalyzerAgent
from company_profiler import CompanyProfilerAgent
from cv_generator import CVGeneratorAgent
from cover_letter_generator import CoverLetterGeneratorAgent
from follow_up_generator import FollowUpGeneratorAgent

from cv_ingestion.load_profile import load_default_profile, load_user_profile  # assumes you have one
from pdf_export import export_cv_json_to_pdf, export_cover_letter_html_to_pdf,sanitize_filepath

from cv_ingestion.digest_writing_samples import digest_new_samples
from cv_ingestion.digest_cvs import digest_new_cvs

from form_filler import fillOutForm

import os
import json

from agent_core import AgentCore
from form_answer_generator import FormAnswerGeneratorAgent


from . import db
from .models import Application, JobListing
from datetime import datetime
from dashboard import get_applications

from flask_sqlalchemy import SQLAlchemy

from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
import base64
from email.mime.text import MIMEText
from google.oauth2.credentials import Credentials

from config import CLIENT_SECRETS_FILE, SCOPES, NAME


myusername = NAME

main = Blueprint("main", __name__)

@main.route("/", methods=["GET", "POST"])
def index():
    jobs = []
    if request.method == "POST":
        keyword = request.form.get("keyword", "")
        search_url = (
            "https://www.jobsfromspace.com/search"
            f"?query={keyword.replace(' ', '%20')}"
            "&negativeKeywords=&location=United%20States&postedAge=1DAY&workTypes=remote"
        )
        #jobs = get_direct_apply_jobs(search_url)
        jobs = getScriptJobs(search_url)

    '''
    job = JobListing.query.all()
    for j in job:
        print(j.job_id)
        print(j.job_title)
        print(json.loads(j.responsibilities))
    '''

    return render_template("index.html", jobs=jobs)


@main.route("/digest_samples", methods=["POST"])
def digest_samples():
    username = myusername  # optionally get from session/user input
    agent = AgentCore("You are a professional assistant...")
    digest_new_samples(username, agent.chat)
    return "SUCCESS" #redirect(url_for("main.index"))

@main.route("/digest_cvs", methods=["POST"])
def digest_cvs():
    username = myusername  # optionally get from session/user input
    agent = AgentCore("You are a professional assistant...")
    digest_new_cvs(username, agent.chat)
    return "SUCCESS" #redirect(url_for("main.index"))


@main.route("/generate_docs", methods=["POST"])
def generate_docs():
    title = request.form["title"]
    company = request.form["company"]
    url = request.form["url"]
    try:
        autoform = request.form["autoform"]
    except:
        autoform = False
    extracv = request.form["extracv"]
    extracl = request.form["extracl"]

    try:
        totallymanualjoblisting = request.form["joblisting"]
    except:
        totallymanualjoblisting = False


    print(f"EXTRA {extracl} {extracv}")
    print(f"URL : {url}")
    

    agent = AgentCore("You are a professional assistant helping a job seeker...")
    job_agent = JobListingAnalyzerAgent()
    company_agent = CompanyProfilerAgent()
    cv_agent = CVGeneratorAgent()
    cl_agent = CoverLetterGeneratorAgent()

    print(f"COMPANY::: {company}")
    if not totallymanualjoblisting:
        listing_data, form_fields = job_agent.analyze_listing(url, agent.chat, autoform)
    else:
        listing_data, form_fields = job_agent.analyze_totally_manual_listing(totallymanualjoblisting, agent.chat, autoform)


    if job_agent.store_job(listing_data):
        print("JOB STORED")
    else:
        print("job storage fail")

    
    if company == "":
        company = listing_data['company_name']
    if title == "":
        title = listing_data['job_title']


    #return False
    print("getting website")
    if not listing_data.get("company_website", False):
        company_url = company_agent.getCompanyURL(company, listing_data, agent.chat)
    else:
        company_url = listing_data.get("company_website")

    print("profiling company")
    company_profile = ""
    #company_profile = company_agent.profile_company(company, company_url, agent.chat)
    #user_profile = load_default_profile()  # loads a default .json parsed profile
    user_profile = load_user_profile(myusername) 
    print("user profile loaded")

    output_base = f"{title.replace(' ', '_')}_{company}"
    os.makedirs("app/static/generated", exist_ok=True)
    cv_path = f"generated/{output_base}_cv.pdf"
    cl_path = f"generated/{output_base}_cover_letter.pdf"

    cv_full = os.path.join("app", "static", cv_path)
    cl_full = os.path.join("app", "static", cl_path)

    print("generating cv")
    cv = cv_agent.generate_cv(user_profile, listing_data, company_profile, agent.chat, extracv)
    print("OUTPUTTING CV")
    export_cv_json_to_pdf(cv, cv_full)

    print("generating cover letter")
    cover = cl_agent.generate_cover_letter(user_profile, listing_data, company_profile, agent.chat, extracl)
    print("OUTPUTTING Cover Letter") 
    export_cover_letter_html_to_pdf(cover, cl_full)
    job_id = listing_data.get("job_id")

    if autoform:
        form_agent = FormAnswerGeneratorAgent(agent.chat)

        # Assuming `listing_data` and `company_profile` already exist
        #form_fields = listing_data.get("form_metadata", [])
        form_answers = form_agent.generate_answers(form_fields, user_profile, listing_data, company_profile, cv_full, cl_full)

        print("\n📝 Generated Form Answers:\n", form_answers)
        with open(f"app/static/generated/{output_base}_form_answers.json", "w", encoding="utf-8") as f:
            json.dump(form_answers, f, indent=2)

        fillOutForm(url, form_answers, waitForEnter=True)

        # Optional: save for later use
        if job_id:
            with open(f"form_answers/{job_id}.json", "w", encoding="utf-8") as f:
                json.dump(form_answers, f, indent=2)

    new_application = Application(
        job_title=title,
        company=company,
        job_link=url,
        cv_path='static/' + cv_path,
        cover_letter_path='static/' + cl_path,
        job_id=job_id,
        autoform=autoform
    )
    db.session.add(new_application)
    db.session.commit()

    #return render_template("generated.html", cv_path=cv_path, cl_path=cl_path)
    applications_by_status = get_applications()
    return render_template("dashboard.html", applications_by_status=applications_by_status)


@main.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if request.method == "POST":
        app_id = request.form.get("app_id")
        application = Application.query.get(app_id)
        if application:
            application.status = request.form.get("status")
            application.notes = request.form.get("notes")
            db.session.commit()
        return redirect(url_for('main.dashboard'))

    applications_by_status = get_applications()

    return render_template("dashboard.html", applications_by_status=applications_by_status)


@main.route("/update_application", methods=["POST"])
def update_application():
    data = request.get_json()
    app_id = data.get("id")
    status = data.get("status")
    notes = data.get("notes")

    app_record = Application.query.get(app_id)
    if app_record:
        app_record.status = status
        app_record.notes = notes
        db.session.commit()
        return jsonify({"success": True})
    return jsonify({"success": False}), 404


@main.route("/follow-up", methods=["POST"])
def follow_up():

    print("GENERATING FOLLOW UP")
    data = request.get_json()
    app_id = data.get("app_id")
    find_email = data.get("find_email")
    user_notes = data.get("user_notes", "")
    website = data.get("website", "")

    if not app_id:
        return jsonify({"error": "Missing app_id"}), 400

    # Fetch Application joined with JobListing on job_id
    result = (
        db.session.query(Application, JobListing)
        .outerjoin(JobListing, Application.job_id == JobListing.job_id)
        .filter(Application.id == app_id)
        .first()
    )

    if not result:
        return jsonify({"error": "No application found"}), 404

    app, job = result


    agent = AgentCore("You are a professional assistant helping a job seeker...")
    followup_agent = FollowUpGeneratorAgent()
    company_agent = CompanyProfilerAgent()

    if website != "":
        job.company_website = website
    elif not job.company_website:
        job.company_website = company_agent.getCompanyURL(job.company_name, job.responsibilities, agent.chat)

    
    #return False


    # Example payload for LLM
    llm_payload = {
        "application": {
            "id": app.id,
            "job_title": app.job_title,
            "company": app.company,
            "job_link": app.job_link,
            "date_applied": app.date_applied.strftime("%Y-%m-%d"),
            "cv_path": app.cv_path,
            "cover_letter_path": app.cover_letter_path,
            "status": app.status,
            "notes": app.notes,
            "followedup": app.followedup,
        },
        "job_listing": {
            "job_id": job.job_id if job else None,
            "job_title": job.job_title if job else None,
            "responsibilities": job.responsibilities if job else None,
            "required_skills": job.required_skills if job else None,
            "qualifications": job.qualifications if job else None,
            "company_name": job.company_name if job else None,
            "company_website": job.company_website if job else None,
        },
    }

    letter = followup_agent.generate_follow_up(myusername, llm_payload, agent.chat, user_notes)

    # Now call your LLM with this info

    
    if find_email:
        people, emails = followup_agent.FindEmailTarget(agent, company_agent, job.company_name, job.company_website, job.responsibilities, agent.chat)
        ps = ""
        ts = ""
        for p in people:
            ps += p['name'] + ','
            ts += p['title'] + ','
        job.emails = ','.join(emails)
        job.people = ps.strip(',')
        job.roles = ts.strip(',')
    else:
        people = 'None'
        emails = 'None'
        job.emails = 'None'
        job.people = 'None'
        job.roles = 'None'


    # Mark as followed up
    app.letter = letter
    app.followedup = 1
    db.session.commit()

    try:
        compose(letter, people, emails)
        print("EMAIL DRAFT CREATED")
    except:
        print("ERROR: COULD NOT COMPOSE DRAFT, might not be logged into google")
    

    return jsonify({
        "status": "success",
        "app_id": app_id,
        "letter": letter,
        "people": people,
        "emails":emails
    })



@main.route("/authorize")
def authorize():
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        redirect_uri=url_for('main.oauth2callback', _external=True))
    auth_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true')
    session['state'] = state
    return redirect(auth_url)

@main.route("/oauth2callback")
def oauth2callback():
    state = session['state']
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        state=state,
        redirect_uri=url_for('main.oauth2callback', _external=True))
    flow.fetch_token(authorization_response=request.url)
    credentials = flow.credentials
    session['credentials'] = {
        'token': credentials.token,
        'refresh_token': credentials.refresh_token,
        'token_uri': credentials.token_uri,
        'client_id': credentials.client_id,
        'client_secret': credentials.client_secret,
        'scopes': credentials.scopes
    }
    session.modified = True
    return redirect(url_for('main.index'))

@main.route("/compose")
def compose(letter, people, emails):
    creds_data = session.get('credentials')
    creds = Credentials(**creds_data)
    service = build('gmail', 'v1', credentials=creds)

    message = MIMEText(letter)
    message['to'] = ','.join(emails)
    message['subject'] = "Recent Application Follow Up"

    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()

    draft = service.users().drafts().create(
        userId='me',
        body={'message': {'raw': raw_message}}
    ).execute()

    return f"Draft created with ID: {draft['id']}"

@main.route("/session_state")
def session_state():
    if session.get('credentials'):
        return "true"
    else:
        return "false"

@main.route("/make_draft", methods=["POST"])
def make_draft():
    data = request.get_json()
    app_id = data.get("app_id")
    if not app_id:
        return jsonify({"error": "Missing app_id"}), 400

    # Fetch Application joined with JobListing on job_id
    result = (
        db.session.query(Application, JobListing)
        .outerjoin(JobListing, Application.job_id == JobListing.job_id)
        .filter(Application.id == app_id)
        .first()
    )

    if not result:
        return jsonify({"error": "No application found"}), 404

    app, job = result


    creds_data = session.get('credentials')
    creds = Credentials(**creds_data)
    service = build('gmail', 'v1', credentials=creds)

    message = MIMEText(app.letter)
    message['to'] = job.emails
    message['subject'] = "Recent Application Follow Up"

    raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()

    draft = service.users().drafts().create(
        userId='me',
        body={'message': {'raw': raw_message}}
    ).execute()

    return f"Draft created with ID: {draft['id']}"