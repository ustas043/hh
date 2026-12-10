# -*- coding: utf-8 -*-
"""Конвертация hh-экспорта (.doc/RTF) в markdown-резюме.

Использование: python tools/doc_to_md.py "<файл.doc>" ["<файл.md>"]

Структура распознаётся по стилям hh-экспорта: fs50 (имя), fs22+cf1 (заголовок
раздела), fs16+cf3 (даты и подписи в левой колонке), fs24+b (компания, вуз),
cb5 (теги навыков).
"""

import re
import sys
from pathlib import Path


def load(path):
    return Path(path).read_bytes().decode("cp1251")


def to_text(rtf):
    out = []
    i = 0
    while i < len(rtf):
        ch = rtf[i]
        if ch == "\\":
            if rtf.startswith("\\~", i):
                out.append(" ")
                i += 2
                continue
            m = re.match(r"\\u(-?\d+) ?", rtf[i:])
            if m:
                code = int(m.group(1))
                out.append(chr(code + 65536 if code < 0 else code))
                i += m.end()
                continue
            m = re.match(r"\\'([0-9a-fA-F]{2})", rtf[i:])
            if m:
                out.append(bytes([int(m.group(1), 16)]).decode("cp1251"))
                i += m.end()
                continue
            m = re.match(r"\\([a-zA-Z]+)(-?\d+)? ?", rtf[i:])
            if m:
                out.append({
                    "par": "\n", "line": "\n", "cell": "\x1f", "row": "\x1e",
                    "emdash": "—", "endash": "–", "bullet": "•", "tab": " ",
                    "lquote": "«", "rquote": "»", "~": " ",
                }.get(m.group(1), ""))
                i += m.end()
                continue
            if i + 1 < len(rtf) and rtf[i + 1] in "\\{}":
                out.append(rtf[i + 1])
                i += 2
                continue
            i += 2
            continue
        if ch in "{}":
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def clean(line):
    line = line.replace("\u00a0", " ").replace("\t", " ")
    line = re.sub(r"[ ]{2,}", " ", line)
    return line.strip()


def lines(fragment):
    return [x for x in (clean(part) for part in to_text(fragment).split("\n")) if x]


def rows_of(path):
    raw = load(path)
    return re.findall(r"\\trowd.*?\\row", raw[raw.index("\\trowd\\trpaddft3"):], re.S)


def segments(row):
    return ["\\pard" + part for part in row.split("\\pard")[1:]]


def header_row(row):
    return "\\fs22\\cf1" in row and "\\cellx1800" not in row


def job_row(row):
    return "\\cellx1400" in row


def education_row(row):
    return "\\cellx1800" in row and "\\cellx1400" not in row and "\\fs24\\b" in row


def labels_row(row):
    return "\\cellx1800" in row and "\\cellx1400" not in row and "\\fs16\\cf3" in row \
        and "\\cb5" not in row and "\\fs24\\b" not in row


def tags_row(row):
    return "\\cb5" in row


def field(text, key):
    for line in text:
        if line.startswith(key + ":"):
            return line.split(":", 1)[1].strip()
    return ""


def split_cells(row):
    """Делит строку таблицы на ячейки (\\cell, но не \\cellx)."""
    return re.split(r"\\cell(?![a-z])", row)


def parse_job(row):
    segs = segments(row)
    dates = lines(split_cells(segs[0])[0])
    company = lines(segs[2])[0]
    rest = lines(segs[3])
    city = rest[0] if rest and re.match(r"^(Москва|Рязань)", rest[0]) else ""
    industries = " • ".join(x.lstrip("• ").strip() for x in (rest[1:] if city else rest))
    position = lines(segs[4])[0] if len(segs) > 4 and lines(segs[4]) else ""
    description = lines(segs[5]) if len(segs) > 5 else []
    return dates, company, city, industries, position, description


def render_description(description):
    out = []
    previous_was_bullet = False
    for line in description:
        if line.startswith("- "):
            out.append("- " + line[2:].strip())
            previous_was_bullet = True
        elif line.endswith(":") and len(line) < 70:
            out += ["", "**%s**" % line, ""]
            previous_was_bullet = False
        else:
            out += ["", line, ""] if previous_was_bullet else [line, ""]
            previous_was_bullet = False
    return out


def build(path):
    rows = rows_of(path)
    name_row = rows[0]
    personal = lines(name_row)
    name = personal[0]
    age = next(x for x in personal if x.startswith("Мужчина"))
    phone = next(x for x in personal if x.startswith("+7"))
    mail = re.findall(r"[\w.+-]+@[\w.-]+", " ".join(personal))
    email = mail[-1] if mail else ""
    address = [x for x in personal if ":" in x and not x.startswith("Мужчина")
               and not x.startswith("+7") and "@" not in x]

    desired_row = next(r for r in rows if header_row(r) is False
                       and "\\fs24\\b" in r and "\\cellx1400" not in r
                       and "\\cellx1800" not in r and r is not name_row)
    desired_title = lines(segments(desired_row)[0])[0]
    desired_lines = lines(desired_row)
    specialties = [x.lstrip("— ").strip() for x in desired_lines if x.startswith("—")]
    employment = [x for x in desired_lines if ":" in x and not x.startswith("—")
                  and not x.startswith(desired_title) and not x.startswith("Специализации")]

    about_index = [i for i, r in enumerate(rows) if header_row(r)][1]
    about = lines(segments(rows[about_index + 1])[0])

    education = []
    for row in rows:
        if education_row(row):
            year = lines(split_cells(row)[0])[0]
            segs = segments(row)
            education.append((year, lines(segs[1])[0], " ".join(lines(segs[2]))))
    edu_header = next(i for i, r in enumerate(rows) if header_row(r) and "\\fs24" not in r
                      and lines(r) and lines(r)[0].startswith("Образование"))
    education_level = " ".join(lines(rows[edu_header + 1]))

    labelled = [(row, lines(row)) for row in rows if labels_row(row)]
    languages = [x for x in next(text for _, text in labelled
                                 if text[0].startswith("Знание языков")) if "—" in x]
    rec_lines = next(text for _, text in labelled if text[0].startswith("Рекомендации"))[1:]
    recommendations, pending = [], None
    for item in rec_lines:
        if item.endswith(")"):
            m = re.match(r"^(.*?) \((.*)\)$", item)
            if m and pending:
                recommendations.append((m.group(1).strip(), m.group(2).strip(), pending))
                pending = None
        elif pending is None:
            pending = item

    tags = [clean(to_text(x)) for x in
            re.findall(r"\{\\cb5\\chcfpat5\\chcbpat5 ([^{}]*)\}", next(r for r in rows if tags_row(r)))]

    out = [
        "# " + name, "",
        "**%s**" % desired_title, "",
        "- **Возраст:** %s (родился%s)" % (age.split(",")[1].strip(), age.split("родился")[1]),
        "- **Телефон:** %s" % phone,
        "- **Email:** %s (предпочитаемый способ связи)" % email,
    ]
    for line in address:
        key, value = line.split(":", 1)
        out.append("- **%s:**%s" % (key, value))
    out += ["", "---", "", "## Желаемая должность", "", desired_title, "",
            "- **Специализации:** %s" % "; ".join(specialties)]
    for line in employment:
        key, value = line.split(":", 1)
        out.append("- **%s:**%s" % (key, value))
    about_block = []
    for paragraph in about:
        about_block += [paragraph, ""]
    out += ["", "---", "", "## Обо мне", ""] + about_block + ["---", "",
            "## Опыт работы — 23 года", ""]

    jobs = [r for r in rows if job_row(r)]
    for index, row in enumerate(jobs):
        dates, company, city, industries, position, description = parse_job(row)
        out.append("### %s%s" % (dates[0], " (%s)" % dates[1] if len(dates) > 1 else ""))
        out.append("")
        out.append("**%s**%s" % (company, " (%s)" % city if city else ""))
        out.append("")
        if industries:
            out += [industries, ""]
        if position:
            out += ["**%s**" % position, ""]
        out += render_description(description)
        out += ["", "---", ""] if index == len(jobs) - 1 else [""]

    out += ["## Образование", "", "**%s**" % education_level, ""]
    for year, place, detail in education:
        out += ["%s — %s" % (year, place), "", detail, ""]
    out += ["---", "", "## Навыки", "", ", ".join(tags), "", "---", "",
            "## Знание языков", ""]
    out += ["- Русский — родной" if "Русский" in x else "- " + x for x in languages]
    out += ["", "---", "", "## Рекомендации", ""]
    for person, position, company in recommendations:
        out.append("- **%s** — %s, %s" % (person, position, company))
    text = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def main():
    text = build(sys.argv[1])
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(text, encoding="utf-8")
        print("записано:", sys.argv[2])
    else:
        print(text)


if __name__ == "__main__":
    main()
