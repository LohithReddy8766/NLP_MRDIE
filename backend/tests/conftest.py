import os
import sys
from pathlib import Path

# Set offline flags for testing so cached models are used without network delays
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

# Fix for Windows asyncio loop in sandboxed environments where loopback socketpair is blocked
if sys.platform == "win32":
    try:
        from asyncio import proactor_events, windows_events

        class _PipeSock:
            def __init__(self, fd):
                self._fd = fd

            def fileno(self):
                return self._fd

            def setblocking(self, b):
                pass

            def send(self, data):
                pass

            def close(self):
                try:
                    os.close(self._fd)
                except Exception:
                    pass

        def _patched_make_self_pipe(self):
            r, w = os.pipe()
            self._ssock = _PipeSock(r)
            self._csock = _PipeSock(w)
            self._internal_fds += 1

        _orig_poll = windows_events.IocpProactor._poll

        def _patched_poll(self, timeout=0.0):
            if timeout is None or timeout > 0.05:
                timeout = 0.05
            return _orig_poll(self, timeout)

        proactor_events.BaseProactorEventLoop._make_self_pipe = _patched_make_self_pipe
        proactor_events.BaseProactorEventLoop._loop_self_reading = lambda self, f=None: None
        windows_events.IocpProactor._poll = _patched_poll
    except Exception:
        pass

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.session import Base
from app.models import db_models  # noqa: F401


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()
