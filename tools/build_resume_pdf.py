from __future__ import annotations

import html
import re
from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Flowable,
    Frame,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Пименов_Алексей_Геннадьевич.md"
OUTPUT = ROOT / "output" / "pdf" / "Пименов_Алексей_Геннадьевич.pdf"

PAGE_W, PAGE_H = A4
LEFT = 42.5
RIGHT = 42.5
TOP = 47.0
BOTTOM = 44.0
CONTENT_W = PAGE_W - LEFT - RIGHT
DATE_W = 85.1
MAIN_W = CONTENT_W - DATE_W

INK = colors.HexColor("#1A1A1A")
BLACK = colors.HexColor("#000000")
MUTED = colors.HexColor("#707070")
SOFT = colors.HexColor("#BDBDBD")
RULE = colors.HexColor("#E2E2E2")
TAG_BG = colors.HexColor("#EEEEEE")
HH_RED = colors.HexColor("#D6001C")

FONT_REGULAR = "ResumeRegular"
FONT_BOLD = "ResumeBold"


def register_fonts() -> None:
    regular = Path(r"C:\Windows\Fonts\arial.ttf")
    bold = Path(r"C:\Windows\Fonts\arialbd.ttf")
    if not regular.exists() or not bold.exists():
        raise FileNotFoundError("Не найдены системные шрифты Arial.")
    pdfmetrics.registerFont(TTFont(FONT_REGULAR, str(regular)))
    pdfmetrics.registerFont(TTFont(FONT_BOLD, str(bold)))
    pdfmetrics.registerFontFamily(
        FONT_REGULAR,
        normal=FONT_REGULAR,
        bold=FONT_BOLD,
    )


def inline_markup(text: str) -> str:
    escaped = html.escape(text.strip(), quote=False)
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)


register_fonts()

NAME = ParagraphStyle(
    "Name",
    fontName=FONT_BOLD,
    fontSize=25,
    leading=29,
    textColor=INK,
)
PERSONAL = ParagraphStyle(
    "Personal",
    fontName=FONT_REGULAR,
    fontSize=9,
    leading=13,
    textColor=INK,
)
CONTACT = ParagraphStyle(
    "Contact",
    fontName=FONT_REGULAR,
    fontSize=9,
    leading=13,
    textColor=MUTED,
)
JOB = ParagraphStyle(
    "Job",
    fontName=FONT_BOLD,
    fontSize=12,
    leading=16,
    textColor=INK,
)
BODY = ParagraphStyle(
    "Body",
    fontName=FONT_REGULAR,
    fontSize=9,
    leading=13,
    textColor=INK,
)
BODY_LISTS = ParagraphStyle(
    "BodyLists",
    fontName=FONT_REGULAR,
    fontSize=9,
    leading=13,
    textColor=BLACK,
)
BULLET_STYLE = ParagraphStyle(
    "Bullet",
    parent=BODY_LISTS,
    leftIndent=10,
    bulletIndent=0,
    bulletFontName=FONT_REGULAR,
    bulletFontSize=9,
)
CATEGORY_STYLE = ParagraphStyle(
    "Category",
    parent=BODY_LISTS,
    leftIndent=15,
    bulletIndent=5,
    bulletFontName=FONT_REGULAR,
    bulletFontSize=9,
)
SPECIALIZATION_STYLE = ParagraphStyle(
    "Specialization",
    parent=BODY_LISTS,
    leftIndent=14,
    bulletIndent=7,
    bulletFontName=FONT_REGULAR,
    bulletFontSize=9,
)
SMALL = ParagraphStyle(
    "Small",
    fontName=FONT_REGULAR,
    fontSize=8,
    leading=10,
    textColor=MUTED,
)
COMPANY = ParagraphStyle(
    "Company",
    fontName=FONT_BOLD,
    fontSize=12,
    leading=15,
    textColor=INK,
)
ROLE = ParagraphStyle(
    "Role",
    fontName=FONT_REGULAR,
    fontSize=12,
    leading=15,
    textColor=INK,
)
LABEL = ParagraphStyle(
    "Label",
    fontName=FONT_REGULAR,
    fontSize=8,
    leading=10,
    textColor=MUTED,
)
REC_COMPANY = ParagraphStyle(
    "RecCompany",
    fontName=FONT_BOLD,
    fontSize=9,
    leading=13,
    textColor=INK,
)


class SectionHeader(Flowable):
    def __init__(self, title: str):
        super().__init__()
        self.title = title
        self.height = 19

    def wrap(self, available_width: float, available_height: float):
        self.width = available_width
        return available_width, self.height

    def draw(self):
        c = self.canv
        c.setStrokeColor(RULE)
        c.setLineWidth(0.5)
        c.line(0, self.height - 0.5, self.width, self.height - 0.5)
        c.setFillColor(SOFT)
        c.setFont(FONT_REGULAR, 11)
        c.drawString(0, 2.2, self.title)


class TagCloud(Flowable):
    def __init__(self, tags: list[str]):
        super().__init__()
        self.tags = tags
        self.font_size = 9.5
        self.h_pad = 4.2
        self.gap = 6.0
        self.row_h = 18.0
        self.boxes: list[tuple[float, float, float, str]] = []

    def wrap(self, available_width: float, available_height: float):
        self.max_width = available_width
        positions = []
        row = 0
        x = 0.0
        for tag in self.tags:
            box_w = (
                pdfmetrics.stringWidth(tag, FONT_REGULAR, self.font_size)
                + self.h_pad * 2
            )
            if x > 0 and x + box_w > self.max_width:
                row += 1
                x = 0.0
            positions.append((row, x, box_w, tag))
            x += box_w + self.gap
        self.height = (row + 1) * self.row_h if positions else 0
        for row_index, x_pos, box_w, tag in positions:
            y = self.height - (row_index + 1) * self.row_h + 1
            self.boxes.append((x_pos, y, box_w, tag))
        return self.max_width, self.height

    def draw(self):
        c = self.canv
        c.setFillColor(TAG_BG)
        for x, y, width, _ in self.boxes:
            c.roundRect(x, y, width, 16, 1.2, fill=1, stroke=0)
        c.setFillColor(INK)
        c.setFont(FONT_REGULAR, self.font_size)
        for x, y, _, tag in self.boxes:
            c.drawString(x + self.h_pad, y + 4.2, tag)


def section(title: str) -> SectionHeader:
    return SectionHeader(title)


def bullet(text: str) -> Paragraph:
    return Paragraph(inline_markup(text), BULLET_STYLE, bulletText="-")


def category_bullet(text: str) -> Paragraph:
    return Paragraph(inline_markup(text), CATEGORY_STYLE, bulletText="•")


def split_sections(source: str) -> dict[str, str]:
    pattern = re.compile(r"^## (.+)$", re.MULTILINE)
    matches = list(pattern.finditer(source))
    sections: dict[str, str] = {}
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(source)
        body = re.sub(r"(?m)^\s*---\s*$\n?", "", source[start:end]).strip()
        sections[match.group(1).strip()] = body
    return sections


def parse_fields(block: str) -> dict[str, str]:
    fields = {}
    for line in block.splitlines():
        match = re.match(r"^- \*\*(.+?):\*\*\s*(.*)$", line.strip())
        if match:
            fields[match.group(1)] = match.group(2).strip()
    return fields


def parse_experience(block: str):
    chunks = re.split(r"^### (.+)$", block, flags=re.MULTILINE)
    entries = []
    for index in range(1, len(chunks), 2):
        date_line = chunks[index].strip()
        body_lines = chunks[index + 1].strip().splitlines()
        nonempty = [
            line_index
            for line_index, line in enumerate(body_lines)
            if line.strip()
        ]
        company_index = nonempty[0]
        company_line = body_lines[company_index].strip()
        match = re.match(r"^\*\*(.+?)\*\*\s*(?:\((.*)\))?$", company_line)
        company = match.group(1).strip() if match else company_line.strip("*")
        location = match.group(2).strip() if match and match.group(2) else ""

        industry = ""
        role = ""
        role_index = None
        for line_index in nonempty:
            if line_index <= company_index:
                continue
            candidate = body_lines[line_index].strip()
            if candidate.startswith("**") and candidate.endswith("**"):
                role = candidate.strip("*").strip()
                role_index = line_index
                break
            if not industry:
                industry = candidate
        if role_index is None:
            raise ValueError(f"Не найдена должность: {date_line}")

        blocks = []
        paragraph_parts = []

        def flush():
            if paragraph_parts:
                blocks.append(("paragraph", " ".join(paragraph_parts)))
                paragraph_parts.clear()

        for raw in body_lines[role_index + 1 :]:
            line = raw.strip()
            if not line:
                flush()
            elif line.startswith("- "):
                flush()
                blocks.append(("bullet", line[2:].strip()))
            elif line.startswith("**") and line.endswith("**"):
                flush()
                blocks.append(("paragraph", line.strip("*").strip()))
            else:
                paragraph_parts.append(line)
        flush()

        entries.append(
            {
                "date": date_line,
                "company": company,
                "location": location,
                "industry": industry,
                "role": role,
                "blocks": blocks,
            }
        )
    return entries


def parse_education(block: str):
    lines = [line.strip() for line in block.splitlines() if line.strip()]
    entries = []
    index = 0
    while index < len(lines):
        line = lines[index]
        if (
            line.startswith("**")
            and line.endswith("**")
            and index + 1 < len(lines)
            and re.match(r"^\d{4} — .+", lines[index + 1])
        ):
            index += 1
            continue
        match = re.match(r"^(\d{4}) — (.+)$", line)
        if match:
            description = lines[index + 1] if index + 1 < len(lines) else ""
            entries.append((match.group(1), match.group(2), description))
            index += 1
        index += 1
    return entries


def list_items(block: str) -> list[str]:
    return [
        match.group(1).strip()
        for line in block.splitlines()
        if (match := re.match(r"^- (.+)$", line.strip()))
    ]


def date_column(date_line: str):
    duration_match = re.search(r"\((.+?)\)$", date_line)
    duration = duration_match.group(1) if duration_match else ""
    clean = re.sub(r"\s*\(.+?\)$", "", date_line).strip()
    split = re.split(r"\s+—\s+", clean, maxsplit=1)
    lines = [split[0] + " —", split[1]] if len(split) == 2 else [clean]
    if duration:
        lines.append(duration)
    return [Paragraph(html.escape(line), SMALL) for line in lines]


def two_col_table(rows) -> Table:
    table = Table(rows, colWidths=[DATE_W, MAIN_W], hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 1.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ]
        )
    )
    return table


def experience_table(entry) -> Table:
    header = [Paragraph(inline_markup(entry["company"]), COMPANY)]
    if entry["location"]:
        header.append(Paragraph(html.escape(entry["location"]), CONTACT))
    if entry["industry"]:
        parts = [part.strip() for part in entry["industry"].split("•")]
        header.append(Paragraph(html.escape(parts[0]), BODY))
        for part in parts[1:]:
            if part:
                header.append(category_bullet(part))
    header.extend([Spacer(1, 6), Paragraph(inline_markup(entry["role"]), ROLE)])

    rows = [[date_column(entry["date"]), header]]
    for block_type, text in entry["blocks"]:
        content = (
            bullet(text)
            if block_type == "bullet"
            else Paragraph(inline_markup(text), BODY)
        )
        rows.append(["", [Spacer(1, 4), content]])
    return two_col_table(rows)


def recommendation_content(items: list[str]):
    result = []
    for index, item in enumerate(items):
        text = item.replace("**", "")
        person, remainder = re.split(r"\s+—\s+", text, maxsplit=1)
        role, company = re.split(r",\s+", remainder, maxsplit=1)
        if company.startswith("ООО "):
            company = company[4:]
        if company.endswith(", ООО"):
            company = company[:-5]
        if index:
            result.append(Spacer(1, 7))
        result.append(Paragraph(html.escape(company.strip()), REC_COMPANY))
        result.append(
            Paragraph(html.escape(f"{person.strip()} ({role.strip()})"), CONTACT)
        )
    return result


MONTHS = {
    1: "января",
    2: "февраля",
    3: "марта",
    4: "апреля",
    5: "мая",
    6: "июня",
    7: "июля",
    8: "августа",
    9: "сентября",
    10: "октября",
    11: "ноября",
    12: "декабря",
}


def page_decoration(c: canvas.Canvas, doc) -> None:
    if doc.page == 1:
        c.setFillColor(HH_RED)
        c.circle(538, 806, 18, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont(FONT_BOLD, 16)
        c.drawCentredString(538, 800.5, "hh")
    now = datetime.now()
    stamp = f"{now.day} {MONTHS[now.month]} {now.year} в {now:%H:%M}"
    c.setFont(FONT_REGULAR, 8)
    c.setFillColor(SOFT)
    if doc.page == 1:
        c.drawString(LEFT, 18, f"Резюме обновлено {stamp}")
    else:
        c.drawString(LEFT, 18, f"Пименов Алексей • Резюме обновлено {stamp}")


def build() -> None:
    source = SOURCE.read_text(encoding="utf-8")
    name = re.search(r"^# (.+)$", source, re.MULTILINE).group(1).strip()
    sections = split_sections(source)
    desired = parse_fields(sections["Желаемая должность"])
    desired_title = next(
        line.strip()
        for line in sections["Желаемая должность"].splitlines()
        if line.strip() and not line.startswith("- ")
    )

    age_match = re.search(r"^- \*\*Возраст:\*\*\s*(.+)$", source, re.MULTILINE)
    age_text = age_match.group(1).strip() if age_match else "43 года"
    age_parts = re.match(r"(\d+)\s+года?\s+\(родился (.+)\)", age_text)
    age_line = (
        f"Мужчина, {age_parts.group(1)} года, родился {age_parts.group(2)}"
        if age_parts
        else age_text
    )

    experience = parse_experience(sections["Опыт работы — 23 года"])
    education = parse_education(sections["Образование"])
    skills = [
        item.strip()
        for item in " ".join(sections["Навыки"].splitlines()).split(",")
        if item.strip()
    ]
    languages = list_items(sections["Знание языков"])
    recommendations = list_items(sections["Рекомендации"])
    about = [
        item.strip()
        for item in re.split(r"\n\s*\n", sections["Обо мне"])
        if item.strip()
    ]

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc = BaseDocTemplate(
        str(OUTPUT),
        pagesize=A4,
        leftMargin=LEFT,
        rightMargin=RIGHT,
        topMargin=TOP,
        bottomMargin=BOTTOM,
        title=f"{name} — резюме",
        author=name,
    )
    frame = Frame(
        LEFT,
        BOTTOM,
        CONTENT_W,
        PAGE_H - TOP - BOTTOM,
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )
    doc.addPageTemplates(
        [PageTemplate(id="resume", frames=[frame], onPage=page_decoration)]
    )

    story = [
        Paragraph(html.escape(name), NAME),
        Spacer(1, 2),
        Paragraph(html.escape(age_line), PERSONAL),
        Spacer(1, 14),
        Paragraph("+7 (916) 3681660 — прошу писать на e-mail", CONTACT),
        Paragraph(
            "pimenov043@gmail.com — предпочитаемый способ связи",
            CONTACT,
        ),
        Spacer(1, 14),
        Paragraph("Проживает: Реутов (Московская область)", PERSONAL),
        Paragraph(
            "Гражданство: Россия, есть разрешение на работу: Россия",
            PERSONAL,
        ),
        Paragraph(
            "Готов к переезду: Москва, готов к редким командировкам",
            PERSONAL,
        ),
        Spacer(1, 18),
        section("Желаемая должность"),
        Spacer(1, 6),
        Paragraph(html.escape(desired_title), JOB),
        Spacer(1, 2),
        Paragraph(
            html.escape(f"Целевые роли: {desired.get('Целевые роли', '')}"),
            BODY,
        ),
        Spacer(1, 3),
        Paragraph("Специализации:", BODY),
    ]
    for item in desired.get("Специализации", "").split(";"):
        if item.strip():
            story.append(
                Paragraph(
                    html.escape(item.strip()),
                    SPECIALIZATION_STYLE,
                    bulletText="—",
                )
            )
    for label, key in [
        ("Тип занятости", "Тип занятости"),
        ("Формат работы", "Формат работы"),
        (
            "Желательное время в пути до работы",
            "Желательное время в пути до работы",
        ),
    ]:
        if desired.get(key):
            story.append(
                Paragraph(f"{label}: {html.escape(desired[key])}", BODY)
            )

    story.extend(
        [
            Spacer(1, 18),
            CondPageBreak(70),
            section("Опыт работы — 23 года"),
            Spacer(1, 4),
        ]
    )
    for index, entry in enumerate(experience):
        if index:
            story.append(Spacer(1, 16))
        story.append(experience_table(entry))

    story.extend(
        [
            Spacer(1, 18),
            CondPageBreak(90),
            section("Образование"),
            Spacer(1, 4),
        ]
    )
    education_rows = []
    for year, institution, description in education:
        education_rows.append(
            [
                [
                    Paragraph(year, SMALL),
                    Paragraph("Высшее", SMALL),
                ],
                [
                    Paragraph(html.escape(institution), COMPANY),
                    Paragraph(html.escape(description), BODY),
                ],
            ]
        )
    story.append(two_col_table(education_rows))

    story.extend(
        [
            Spacer(1, 18),
            CondPageBreak(120),
            section("Навыки"),
            Spacer(1, 4),
        ]
    )
    story.append(
        two_col_table(
            [
                [
                    Paragraph("Знание языков", LABEL),
                    [Paragraph(inline_markup(item), BODY) for item in languages],
                ],
                [Paragraph("Навыки", LABEL), TagCloud(skills)],
            ]
        )
    )

    story.extend(
        [
            Spacer(1, 18),
            CondPageBreak(250),
            section("Дополнительная информация"),
            Spacer(1, 4),
            two_col_table(
                [
                    [
                        Paragraph("Рекомендации", LABEL),
                        recommendation_content(recommendations),
                    ]
                ]
            ),
            Spacer(1, 18),
        ]
    )

    about_rows = []
    for index, paragraph in enumerate(about):
        about_rows.append(
            [
                Paragraph("Обо мне", LABEL) if index == 0 else "",
                Paragraph(inline_markup(paragraph), BODY),
            ]
        )
    story.append(two_col_table(about_rows))
    doc.build(story)


if __name__ == "__main__":
    build()
