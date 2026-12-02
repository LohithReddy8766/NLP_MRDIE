from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.db_models import UserSession

settings = get_settings()


def ensure_session(db: Session, session_id: str | None) -> str:
    sid = session_id or settings.default_session_id
    existing = db.query(UserSession).filter(UserSession.id == sid).first()
    if not existing:
        db.add(UserSession(id=sid))
        db.commit()
    return sid
