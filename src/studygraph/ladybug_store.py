import glob
import os
from contextlib import contextmanager
from functools import lru_cache

from studygraph.config import settings


def _add_windows_dll_dir():
    """Windows: LadybugDB needs the PostgreSQL DLLs on the search path.
    Set PG_BIN to override; otherwise the newest installed PostgreSQL is used."""
    if os.name != "nt":
        return None
    candidates = ([os.environ["PG_BIN"]] if os.getenv("PG_BIN") else
                  sorted(glob.glob(r"C:\Program Files\PostgreSQL\*\bin"), reverse=True))
    for path in candidates:
        if os.path.isdir(path):
            return os.add_dll_directory(path)
    return None


_dll_handle = _add_windows_dll_dir()
import ladybug as lb  # noqa: E402  (must come after the DLL path is set)


@lru_cache(maxsize=1)
def _database():
    """One shared read-only database, opened on first use (not at import)."""
    path = settings.ladybug_db_path
    if not path.exists():
        raise RuntimeError(f"LadybugDB file not found: {path} (set LADYBUG_DB_PATH)")
    return lb.Database(str(path), read_only=True)


@contextmanager
def get_connection():
    """Create and close a connection for each API operation."""
    conn = lb.Connection(_database())
    try:
        yield conn
    finally:
        conn.close()
