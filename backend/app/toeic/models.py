import uuid
from typing import TypedDict

from sqlalchemy import JSON, BigInteger, Column, Unicode, UnicodeText, UniqueConstraint
from sqlmodel import Field, SQLModel


class ReadingExam(SQLModel, table=True):
    __tablename__ = "reading_exam"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    title: str = Field(sa_type=Unicode(200))
    published: bool = False
    revision: int = 0


class ReadingSection(SQLModel, table=True):
    __tablename__ = "reading_section"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    exam_id: uuid.UUID = Field(
        foreign_key="reading_exam.id", index=True, ondelete="CASCADE"
    )
    position: int
    part: int
    passage: str | None = Field(default=None, sa_type=UnicodeText)


class ReadingQuestion(SQLModel, table=True):
    __tablename__ = "reading_question"
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    section_id: uuid.UUID = Field(
        foreign_key="reading_section.id", index=True, ondelete="CASCADE"
    )
    number: int
    prompt: str = Field(sa_type=UnicodeText)
    options: dict[str, str] = Field(sa_column=Column(JSON, nullable=False))
    correct: str = Field(max_length=1)
    hint: str = Field(sa_type=UnicodeText)
    shuffle_questions: bool
    shuffle_options: bool


class OrderedQuestion(TypedDict):
    number: int
    options: list[str]


class OrderGroup(TypedDict):
    position: int
    questions: list[OrderedQuestion]


class ReadingAttempt(SQLModel, table=True):
    __tablename__ = "reading_attempt"
    __table_args__ = (UniqueConstraint("exam_id", "user_id"),)
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    exam_id: uuid.UUID = Field(foreign_key="reading_exam.id", index=True)
    user_id: uuid.UUID = Field(foreign_key="user.id", index=True, ondelete="CASCADE")
    deadline: int = Field(sa_type=BigInteger)
    submitted_at: int | None = Field(default=None, sa_type=BigInteger)
    revision: int = 0
    order_data: list[OrderGroup] = Field(sa_column=Column(JSON, nullable=False))
    answers: dict[str, str] = Field(sa_column=Column(JSON, nullable=False))
