import uuid
from . import db
from datetime import datetime


class Districts(db.Model):
    """
    Every district of India, hung off a state. The student's District dropdown
    reads this; their city is typed. Seeded and kept current by
    database/migrations/migrate_districts.py from database/seeds/india_districts.py.
    """
    __tablename__ = "districts"

    id       = db.Column(db.CHAR(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    state_id = db.Column(db.CHAR(36), nullable=False, index=True)
    name     = db.Column(db.String(120), nullable=False)

    sort_order = db.Column(db.Integer, default=0)
    is_active  = db.Column(db.Boolean, default=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('state_id', 'name', name='uq_districts_state_name'),
    )
