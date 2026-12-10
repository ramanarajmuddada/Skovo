import uuid
from datetime import datetime

from . import db


class CollegeRequests(db.Model):
    """A student asking for a college that is not listed yet."""
    __tablename__ = "college_requests"

    id        = db.Column(db.CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id   = db.Column(db.CHAR(36), nullable=False, index=True)

    name      = db.Column(db.String(200), nullable=False)
    # Normalised name (helpers/college_data.name_key): requests for one college
    # from several students are decided together.
    name_key  = db.Column(db.String(200), nullable=False, index=True)
    ownership = db.Column(db.String(20), nullable=False)
    city      = db.Column(db.String(100))
    district  = db.Column(db.String(120))
    state     = db.Column(db.String(100), nullable=False)
    website_url = db.Column(db.String(300))
    notes     = db.Column(db.String(500))

    status     = db.Column(db.String(20), nullable=False, default='pending', index=True)
    admin_note = db.Column(db.String(500))
    college_id = db.Column(db.CHAR(36))      # set on approval
    reviewed_by = db.Column(db.CHAR(36))
    reviewed_at = db.Column(db.DateTime)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
