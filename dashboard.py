from app.models import Application, JobListing
from app import db

def get_applications():
    status_order = ["na", "applied", "round1", "round2", "hired", "denied"]
    applications_by_status = {}

    for status in status_order:
        results = (
            db.session.query(Application, JobListing)
            .outerjoin(JobListing, Application.job_id == JobListing.job_id)
            .filter(Application.status == status)
            .order_by(Application.date_applied.desc())
            .all()
        )
        applications_by_status[status] = results

    '''
    for s in applications_by_status:
        for a, j  in applications_by_status[s]:
            print(a.job_id)
    '''

    return applications_by_status
