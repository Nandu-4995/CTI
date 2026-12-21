"""Wait until the configured database accepts connections.

Retries for up to ~60 seconds, then exits non-zero. Used by the container
entrypoint so `docker compose up` is robust to Postgres startup ordering.
"""

from __future__ import annotations

import sys
import time

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError, SQLAlchemyError

from app.core.config import get_settings
from app.db.session import get_engine


def main() -> int:
    settings = get_settings()
    # Hide any credentials embedded in the URL.
    safe_url = make_url(settings.database_url)._replace(password="***").render_as_string(
        hide_password=True
    )
    print(f"[wait_for_db] target: {safe_url}")

    last_error: Exception | None = None
    for attempt in range(1, 31):
        try:
            with get_engine().connect() as conn:
                conn.execute(text("SELECT 1"))
            print(f"[wait_for_db] database ready (attempt {attempt})")
            return 0
        except (SQLAlchemyError, DBAPIError, OSError) as exc:
            last_error = exc
            time.sleep(2)

    print(f"[wait_for_db] database not reachable after 60s: {last_error}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
