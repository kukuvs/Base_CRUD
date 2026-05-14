import time

from sqlalchemy import text
from sqlalchemy import create_engine

from app.db.config import get_database_settings


def main() -> None:
    settings = get_database_settings()
    engine = create_engine(settings.sqlalchemy_url)

    for _ in range(30):
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            engine.dispose()
            return
        except Exception:
            time.sleep(1)

    engine.dispose()
    raise RuntimeError("Database is not available.")


if __name__ == "__main__":
    main()
