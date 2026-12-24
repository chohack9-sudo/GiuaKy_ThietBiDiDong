import time
import uuid
from collections import Counter
from random import shuffle
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import delete, false, true, update
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, col, select

from app.api.deps import CurrentUser, SessionDep, get_current_active_superuser
from app.core.config import settings
from app.models import User
from app.toeic.content import LETTERS, Choice, ExamContent, read_docx
from app.toeic.models import (
    OrderedQuestion,
    OrderGroup,
    ReadingAttempt,
    ReadingExam,
    ReadingQuestion,
    ReadingSection,
)

router = APIRouter(prefix="/reading", tags=["reading"])

TEACHER_ONLY = [Depends(get_current_active_superuser)]
DURATION = 75 * 60


class DraftUpdate(ExamContent):
    revision: int


class AnswerUpdate(BaseModel):
    number: int
    choice: Choice | None
    revision: int


def find_exam(session: Session, exam_id: uuid.UUID) -> ReadingExam:
    exam = session.get(ReadingExam, exam_id)
    if exam is None:
        raise HTTPException(404, "Không tìm thấy đề thi.")
    return exam


def sections_for(
    session: Session, exam_id: uuid.UUID
) -> list[tuple[ReadingSection, list[ReadingQuestion]]]:
    sections = session.exec(
        select(ReadingSection)
        .where(col(ReadingSection.exam_id) == exam_id)
        .order_by(col(ReadingSection.position))
    ).all()
    grouped: dict[uuid.UUID, list[ReadingQuestion]] = {
        section.id: [] for section in sections
    }
    for question in session.exec(
        select(ReadingQuestion)
        .join(ReadingSection)
        .where(col(ReadingSection.exam_id) == exam_id)
        .order_by(col(ReadingQuestion.number))
    ):
        grouped[question.section_id].append(question)
    return [(section, grouped[section.id]) for section in sections]


def save_sections(session: Session, exam: ReadingExam, content: ExamContent) -> None:
    for position, section in enumerate(content.sections):
        row = ReadingSection(
            exam_id=exam.id,
            position=position,
            part=section.part,
            passage=section.passage,
        )
        session.add(row)
        session.flush()
        session.add_all(
            ReadingQuestion(section_id=row.id, **question.model_dump())
            for question in section.questions
        )


def exam_summary(exam: ReadingExam) -> dict[str, Any]:
    return {
        "id": exam.id,
        "title": exam.title,
        "published": exam.published,
        "duration": DURATION // 60,
        "question_count": 100,
        "revision": exam.revision,
    }


@router.get("/exams")
def list_exams(session: SessionDep, user: CurrentUser) -> list[dict[str, Any]]:
    query = select(ReadingExam).order_by(col(ReadingExam.title), col(ReadingExam.id))
    if not user.is_superuser:
        query = query.where(col(ReadingExam.published) == true())
    exams = session.exec(query).all()
    attempts = {}
    if not user.is_superuser:
        attempts = {
            attempt.exam_id: attempt
            for attempt in session.exec(
                select(ReadingAttempt).where(col(ReadingAttempt.user_id) == user.id)
            )
        }
    now = int(time.time())
    return [
        {
            **exam_summary(exam),
            "status": (
                "completed"
                if attempt.submitted_at is not None or attempt.deadline <= now
                else "in_progress"
            )
            if (attempt := attempts.get(exam.id))
            else "new",
        }
        for exam in exams
    ]


@router.post("/exams/import", status_code=201, dependencies=TEACHER_ONLY)
def import_exam(file: UploadFile, session: SessionDep) -> dict[str, Any]:
    if not (file.filename or "").lower().endswith(".docx"):
        raise HTTPException(422, "Chọn tệp Word .docx.")
    data = file.file.read(5_000_001)
    if len(data) > 5_000_000:
        raise HTTPException(413, "Tệp Word vượt quá 5 MB.")
    try:
        content = read_docx(data, settings.TOEIC_STUDENT_ID)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    exam = ReadingExam(title=content.title)
    session.add(exam)
    session.flush()
    save_sections(session, exam, content)
    session.commit()
    return exam_summary(exam)


@router.get("/exams/{exam_id}", dependencies=TEACHER_ONLY)
def preview(exam_id: uuid.UUID, session: SessionDep) -> dict[str, Any]:
    exam = find_exam(session, exam_id)
    return {
        **exam_summary(exam),
        "sections": [
            {
                "part": section.part,
                "passage": section.passage,
                "questions": [
                    question.model_dump(exclude={"id", "section_id"})
                    for question in questions
                ],
            }
            for section, questions in sections_for(session, exam.id)
        ],
    }


@router.put("/exams/{exam_id}", dependencies=TEACHER_ONLY)
def edit_exam(
    exam_id: uuid.UUID, content: DraftUpdate, session: SessionDep
) -> dict[str, Any]:
    result = session.connection().execute(
        update(ReadingExam)
        .where(
            col(ReadingExam.id) == exam_id,
            col(ReadingExam.published) == false(),
            col(ReadingExam.revision) == content.revision,
        )
        .values(title=content.title, revision=content.revision + 1)
    )
    if result.rowcount != 1:
        raise HTTPException(409, "Đề đã xuất bản hoặc đã thay đổi. Hãy tải lại.")
    old_sections = select(ReadingSection.id).where(
        col(ReadingSection.exam_id) == exam_id
    )
    session.execute(
        delete(ReadingQuestion).where(col(ReadingQuestion.section_id).in_(old_sections))
    )
    session.execute(
        delete(ReadingSection).where(col(ReadingSection.exam_id) == exam_id)
    )
    exam = find_exam(session, exam_id)
    save_sections(session, exam, content)
    session.commit()
    return exam_summary(exam)


@router.post("/exams/{exam_id}/publish", dependencies=TEACHER_ONLY)
def publish(exam_id: uuid.UUID, revision: int, session: SessionDep) -> dict[str, Any]:
    result = session.connection().execute(
        update(ReadingExam)
        .where(col(ReadingExam.id) == exam_id, col(ReadingExam.revision) == revision)
        .values(published=True)
    )
    if result.rowcount != 1:
        raise HTTPException(409, "Đề đã thay đổi. Hãy tải lại trước khi xuất bản.")
    session.commit()
    return exam_summary(find_exam(session, exam_id))


def score(questions: list[ReadingQuestion], answers: dict[str, str]) -> dict[str, int]:
    correct = sum(
        answers.get(str(question.number)) == question.correct for question in questions
    )
    return {
        "correct": correct,
        "wrong": len(answers) - correct,
        "skipped": len(questions) - len(answers),
    }


@router.get("/exams/{exam_id}/statistics", dependencies=TEACHER_ONLY)
def statistics(exam_id: uuid.UUID, session: SessionDep) -> dict[str, Any]:
    exam = find_exam(session, exam_id)
    questions = [q for _, group in sections_for(session, exam.id) for q in group]
    attempts = session.exec(
        select(ReadingAttempt)
        .where(col(ReadingAttempt.exam_id) == exam_id)
        .where(
            col(ReadingAttempt.submitted_at).is_not(None)
            | (col(ReadingAttempt.deadline) <= int(time.time()))
        )
    ).all()
    wrong: Counter[int] = Counter()
    total_correct = 0
    for attempt in attempts:
        for question in questions:
            answer = attempt.answers.get(str(question.number))
            if answer == question.correct:
                total_correct += 1
            elif answer is not None:
                wrong[question.number] += 1
    return {
        "attempts": len(attempts),
        "average": round(total_correct / len(attempts), 2) if attempts else None,
        "top_wrong": [
            {"number": number, "wrong": count}
            for number, count in sorted(
                wrong.items(), key=lambda item: (-item[1], item[0])
            )[:10]
        ],
    }


def signed_attempt(
    session: Session, user: User, attempt_id: uuid.UUID
) -> ReadingAttempt:
    attempt = session.get(ReadingAttempt, attempt_id)
    if attempt is None or attempt.user_id != user.id:
        raise HTTPException(404, "Không tìm thấy bài làm.")
    return attempt


def attempt_view(session: Session, attempt: ReadingAttempt) -> dict[str, Any]:
    exam = find_exam(session, attempt.exam_id)
    rows = sections_for(session, exam.id)
    positions = {section.position: section for section, _ in rows}
    questions = {q.number: q for _, group in rows for q in group}
    now = int(time.time())
    finished = attempt.submitted_at is not None or attempt.deadline <= now
    result: dict[str, Any] = {
        "id": attempt.id,
        "title": exam.title,
        "revision": attempt.revision,
        "remaining": max(0, attempt.deadline - now),
        "answers": attempt.answers,
        "result": score(list(questions.values()), attempt.answers)
        if finished
        else None,
        "sections": [],
    }
    for group in attempt.order_data:
        section = positions[group["position"]]
        displayed_questions = []
        for entry in group["questions"]:
            q = questions[entry["number"]]
            displayed = {
                "number": q.number,
                "prompt": q.prompt,
                "options": [
                    {"id": key, "text": q.options[key]} for key in entry["options"]
                ],
            }
            if finished:
                displayed.update(correct=q.correct, hint=q.hint)
            displayed_questions.append(displayed)
        result["sections"].append(
            {
                "part": section.part,
                "passage": section.passage,
                "questions": displayed_questions,
            }
        )
    return result


@router.post("/exams/{exam_id}/attempt")
def start_exam(
    exam_id: uuid.UUID, session: SessionDep, user: CurrentUser
) -> dict[str, Any]:
    exam = find_exam(session, exam_id)
    if not exam.published or user.is_superuser:
        raise HTTPException(403, "Đề chưa mở hoặc tài khoản không phải sinh viên.")
    query = select(ReadingAttempt).where(
        col(ReadingAttempt.exam_id) == exam_id, col(ReadingAttempt.user_id) == user.id
    )
    attempt = session.exec(query).first()
    if attempt is None:
        order_data: list[OrderGroup] = []
        for section, questions in sections_for(session, exam_id):
            movable = [q for q in questions if q.shuffle_questions]
            shuffle(movable)
            ordered = (movable.pop() if q.shuffle_questions else q for q in questions)
            entries: list[OrderedQuestion] = []
            for question in ordered:
                options = list(LETTERS)
                if question.shuffle_options:
                    shuffle(options)
                entries.append({"number": question.number, "options": options})
            order_data.append({"position": section.position, "questions": entries})
        attempt = ReadingAttempt(
            exam_id=exam_id,
            user_id=user.id,
            deadline=int(time.time()) + DURATION,
            order_data=order_data,
            answers={},
        )
        session.add(attempt)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            attempt = session.exec(query).one()
    return attempt_view(session, attempt)


@router.get("/attempts/{attempt_id}")
def get_attempt(
    attempt_id: uuid.UUID, session: SessionDep, user: CurrentUser
) -> dict[str, Any]:
    return attempt_view(session, signed_attempt(session, user, attempt_id))


@router.put("/attempts/{attempt_id}/answer")
def save_answer(
    attempt_id: uuid.UUID, change: AnswerUpdate, session: SessionDep, user: CurrentUser
) -> dict[str, Any]:
    attempt = signed_attempt(session, user, attempt_id)
    if not 101 <= change.number <= 200:
        raise HTTPException(422, "Số câu không hợp lệ.")
    answers = {**attempt.answers}
    number = str(change.number)
    if change.choice is None:
        answers.pop(number, None)
    else:
        answers[number] = change.choice
    result = session.connection().execute(
        update(ReadingAttempt)
        .where(
            col(ReadingAttempt.id) == attempt.id,
            col(ReadingAttempt.revision) == change.revision,
            col(ReadingAttempt.submitted_at).is_(None),
            col(ReadingAttempt.deadline) > int(time.time()),
        )
        .values(answers=answers, revision=change.revision + 1)
    )
    if result.rowcount != 1:
        raise HTTPException(409, "Bài đã hết giờ, đã nộp hoặc thay đổi ở cửa sổ khác.")
    session.commit()
    return {"answers": answers, "revision": change.revision + 1}


@router.post("/attempts/{attempt_id}/submit")
def submit(
    attempt_id: uuid.UUID, session: SessionDep, user: CurrentUser
) -> dict[str, Any]:
    attempt = signed_attempt(session, user, attempt_id)
    session.execute(
        update(ReadingAttempt)
        .where(
            col(ReadingAttempt.id) == attempt.id,
            col(ReadingAttempt.submitted_at).is_(None),
        )
        .values(submitted_at=min(int(time.time()), attempt.deadline))
    )
    session.commit()
    return attempt_view(session, attempt)
