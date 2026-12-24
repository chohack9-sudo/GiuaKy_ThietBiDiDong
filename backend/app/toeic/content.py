from io import BytesIO
from re import DOTALL, fullmatch, match
from typing import Literal, Self
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from pydantic import BaseModel, Field, model_validator

Choice = Literal["A", "B", "C", "D"]
Part = Literal[5, 6, 7]
LETTERS = ("A", "B", "C", "D")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class Question(BaseModel):
    number: int
    prompt: str = Field(min_length=1)
    options: dict[Choice, str]
    correct: Choice
    hint: str = Field(min_length=1)
    shuffle_questions: bool
    shuffle_options: bool

    @model_validator(mode="after")
    def validate_options(self) -> Self:
        if set(self.options) != set(LETTERS) or not all(
            value.strip() for value in self.options.values()
        ):
            raise ValueError("Cần đủ bốn lựa chọn A, B, C, D có nội dung.")
        return self


class Section(BaseModel):
    part: Part
    passage: str | None = None
    questions: list[Question] = Field(min_length=1)


class ExamContent(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    sections: list[Section] = Field(min_length=3)

    @model_validator(mode="after")
    def validate_structure(self) -> Self:
        expected = 101
        for section in self.sections:
            if (section.part != 5) != bool(section.passage and section.passage.strip()):
                raise ValueError(f"Kiểm tra bài đọc trước câu {expected}.")
            for question in section.questions:
                part = 5 if expected <= 130 else 6 if expected <= 146 else 7
                if question.number != expected or section.part != part:
                    raise ValueError(f"Cần câu {expected} ở Part {part}.")
                if part == 6:
                    if question.prompt != str(expected):
                        raise ValueError(
                            f"Thẻ QUESTION của Part 6 chỉ chứa số {expected}."
                        )
                    if (section.passage or "").count(f"[{expected}]") != 1:
                        raise ValueError(
                            f"Bài đọc Part 6 cần đúng một chỗ trống [{expected}]."
                        )
                expected += 1
        if expected != 201:
            raise ValueError("Đề cần đủ câu 101–200.")
        return self


def read_docx(data: bytes, student_id: str | None) -> ExamContent:
    try:
        with ZipFile(BytesIO(data)) as document:
            member = document.getinfo("word/document.xml")
            if member.file_size > 4_000_000:
                raise ValueError("Nội dung Word quá lớn.")
            root = ElementTree.fromstring(document.read(member))
    except (BadZipFile, KeyError, ElementTree.ParseError) as error:
        raise ValueError("Không đọc được tệp Word .docx.") from error

    blocks: list[tuple[str, str]] = []
    prefix = student_id
    for paragraph in root.findall(f"{W}body/{W}p"):
        contents = []
        for node in paragraph.iter():
            if node.tag == W + "t":
                contents.append(node.text or "")
            elif node.tag in (W + "br", W + "cr"):
                contents.append("\n")
            elif node.tag == W + "tab":
                contents.append(" ")
        line = "".join(contents).strip()
        if not line:
            continue
        tag = match(r"^\[(\d+)_(\w+)\]\s*(.*)$", line, flags=DOTALL)
        if tag:
            code, name, value = tag.groups()
            prefix = prefix or code
            if code != prefix:
                raise ValueError(f"Mã sinh viên ở thẻ {name} phải là {prefix}.")
            blocks.append((name, value))
        elif blocks and (
            not line.startswith("[")
            or (blocks[-1][0] == "PASSAGE" and not match(r"^\[\d+_", line))
        ):
            name, value = blocks[-1]
            blocks[-1] = (name, f"{value}\n{line}".strip())
        else:
            raise ValueError(f"Thẻ không hợp lệ gần: {line[:80]}.")

    index = 0

    def take(tag: str) -> str:
        nonlocal index
        found = blocks[index][0] if index < len(blocks) else "cuối tệp"
        if found != tag:
            raise ValueError(f"Vị trí {index + 1}: cần thẻ {tag}, gặp {found}.")
        value = blocks[index][1].strip()
        index += 1
        if not value:
            raise ValueError(f"Thẻ {tag} cần có nội dung.")
        return value

    def flag(tag: str) -> bool:
        value = take(tag)
        if value not in {"YES", "NO"}:
            raise ValueError(f"Thẻ {tag} chỉ nhận YES hoặc NO.")
        return value == "YES"

    title = take("TITLE")
    sections = []
    while index < len(blocks):
        part = take("PART")
        if part not in {"5", "6", "7"}:
            raise ValueError("Thẻ PART chỉ nhận 5, 6 hoặc 7.")
        passage = take("PASSAGE") if part != "5" else None
        questions = []
        while index < len(blocks) and blocks[index][0] != "PART":
            number_line = take("QUESTION").split(maxsplit=1)
            if not fullmatch(r"[0-9]{3}", number_line[0]):
                raise ValueError("Thẻ QUESTION phải bắt đầu bằng số câu.")
            number = int(number_line[0])
            if len(number_line) == 1 and part != "6":
                raise ValueError(f"Câu {number} thiếu nội dung.")
            questions.append(
                {
                    "number": number,
                    "prompt": number_line[-1],
                    "options": {letter: take(letter) for letter in LETTERS},
                    "correct": take("ANSWER"),
                    "hint": take("HINT"),
                    "shuffle_questions": flag("SHUFFLE_QUESTIONS"),
                    "shuffle_options": flag("SHUFFLE_OPTIONS"),
                }
            )
        sections.append({"part": int(part), "passage": passage, "questions": questions})
    return ExamContent.model_validate({"title": title, "sections": sections})
