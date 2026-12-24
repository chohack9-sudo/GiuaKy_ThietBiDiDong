"""Build the tagged exam and the editable report as Word documents."""

import argparse
import json
from pathlib import Path
from re import fullmatch
from urllib.parse import urlsplit
from xml.sax.saxutils import escape, quoteattr
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "submission"
WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
PACKAGE_NS = "http://schemas.openxmlformats.org/package/2006"
OFFICE_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
FIGMA_SHARED_URL = "https://www.figma.com/design/AKtOUx5ulmpwbpWbhyt8hC/GiuaKi_HoangDiep?node-id=0-1&p=f&t=trYoHvff52gvqVg5-0"


def word_file(path, paragraphs, *, report=False):
    links = []

    def paragraph(text):
        if report and (link := fullmatch(r"\[([^\]]+)\]\((https://[^\s]+)\)", text)):
            label, url = link.groups()
            links.append(url)
            return (
                f'<w:p><w:hyperlink r:id="rId{len(links)}"><w:r>'
                '<w:rPr><w:color w:val="185748"/><w:u w:val="single"/></w:rPr>'
                f"<w:t>{escape(label)}</w:t></w:r></w:hyperlink></w:p>"
            )

        heading = text.startswith(("# ", "## ", "### "))
        if report:
            text = text.lstrip("# ").replace("**", "").replace("`", "")
        properties = ""
        if report and heading:
            size = "32" if text.startswith("BÁO CÁO") else "26"
            properties = (
                f'<w:rPr><w:b/><w:color w:val="185748"/><w:sz w:val="{size}"/></w:rPr>'
            )

        lines = '</w:t></w:r><w:r><w:br/><w:t xml:space="preserve">'.join(
            escape(line) for line in text.split("\n")
        )
        return (
            f'<w:p><w:r>{properties}<w:t xml:space="preserve">{lines}</w:t></w:r></w:p>'
        )

    body = "".join(paragraph(text) for text in paragraphs)
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as word:
        word.writestr(
            "[Content_Types].xml",
            f'<Types xmlns="{PACKAGE_NS}/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>",
        )
        word.writestr(
            "_rels/.rels",
            f'<Relationships xmlns="{PACKAGE_NS}/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/></Relationships>',
        )
        word.writestr(
            "word/document.xml",
            f'<w:document xmlns:w="{WORD_NS}" xmlns:r="{OFFICE_REL_NS}"><w:body>'
            + body
            + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1000" w:right="1000" w:bottom="1000" w:left="1000"/>'
            "</w:sectPr></w:body></w:document>",
        )
        if links:
            relationships = "".join(
                f'<Relationship Id="rId{index}" Type="{OFFICE_REL_NS}/hyperlink" '
                f'Target={quoteattr(url)} TargetMode="External"/>'
                for index, url in enumerate(links, start=1)
            )
            word.writestr(
                "word/_rels/document.xml.rels",
                f'<Relationships xmlns="{PACKAGE_NS}/relationships">'
                f"{relationships}</Relationships>",
            )


def exam_paragraphs(exam, student_id):
    def tag(name, value):
        return f"[{student_id}_{name}] {value}"

    yield tag("TITLE", exam["title"])
    for section in exam["sections"]:
        yield tag("PART", section["part"])
        if section["passage"]:
            yield tag("PASSAGE", section["passage"])
        for q in section["questions"]:
            label = str(q["number"])
            if section["part"] != 6:
                label += " " + q["prompt"]
            yield tag("QUESTION", label)
            for key in "ABCD":
                yield tag(key, q["options"][key])
            yield tag("ANSWER", q["correct"])
            yield tag("HINT", q["hint"])
            yield tag("SHUFFLE_QUESTIONS", "YES" if q["shuffle_questions"] else "NO")
            yield tag("SHUFFLE_OPTIONS", "YES" if q["shuffle_options"] else "NO")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--student-id", required=True)
    parser.add_argument("--name", default="[Họ và tên]")
    parser.add_argument("--class-name", default="[Lớp]")
    parser.add_argument("--figma-student", default="")
    parser.add_argument("--figma-teacher", default="")
    args = parser.parse_args()
    if not args.student_id.isascii() or not args.student_id.isdecimal():
        parser.error("Mã số sinh viên phải gồm chữ số.")
    exam = json.loads((OUT / "reading-v02.json").read_text(encoding="utf-8"))
    report = (OUT / "bao-cao.md").read_text(encoding="utf-8")
    report = (
        report.replace("[MSSV]", args.student_id)
        .replace("[Họ và tên]", args.name)
        .replace("[Lớp]", args.class_name)
    )
    for placeholder, label, url in (
        (
            "[FIGMA_GIANG_VIEN]",
            "Thiết kế Figma dành cho giảng viên",
            args.figma_teacher,
        ),
        ("[FIGMA_HOC_VIEN]", "Thiết kế Figma dành cho học viên", args.figma_student),
    ):
        if url:
            parsed = urlsplit(url)
            if (
                parsed.scheme != "https"
                or parsed.netloc not in {"figma.com", "www.figma.com"}
                or not parsed.path.strip("/")
                or any(char.isspace() for char in url)
            ):
                parser.error(f"{label} cần một liên kết tệp HTTPS trên figma.com.")
        report = report.replace(
            placeholder,
            f"[{label}]({url})"
            if url
            else f"[{label} · mở tệp chung]({FIGMA_SHARED_URL})",
        )
    word_file(
        OUT / f"TOEIC_Reading_{args.student_id}.docx",
        exam_paragraphs(exam, args.student_id),
    )
    word_file(
        OUT / f"Bao_cao_TOEIC_{args.student_id}.docx", report.splitlines(), report=True
    )


if __name__ == "__main__":
    main()
