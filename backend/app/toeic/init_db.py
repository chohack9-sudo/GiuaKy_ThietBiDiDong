"""Create the application schema in a new SQL Server database."""

from sqlmodel import Session

from app.core.db import engine, init_db
from app.toeic.models import ReadingAttempt


def main() -> None:
    ReadingAttempt.metadata.create_all(engine)
    with Session(engine) as session:
        init_db(session)


if __name__ == "__main__":
    main()
