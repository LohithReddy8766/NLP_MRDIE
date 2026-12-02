from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.library.session import ensure_session

DbDep = Annotated[Session, Depends(get_db)]


def get_session_id(
    db: DbDep,
    x_session_id: Annotated[str | None, Header()] = None,
) -> str:
    return ensure_session(db, x_session_id)


SessionDep = Annotated[str, Depends(get_session_id)]
