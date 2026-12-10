# -*- coding: utf-8 -*-
"""Собирает .doc (RTF) новой редакции резюме из файла - руководитель разработки(1).md.

Каркас, стили и вёрстка берутся из hh-экспорта
"Пименов Алексей Геннадьевич - руководитель разработки(1).doc":
шрифт Arial, таблицы, серые даты, теги с подсветкой, шапка с логотипом.
Исходный .doc не изменяется.
"""

import re
import sys
from datetime import datetime
from pathlib import Path

SRC_DOC = "Пименов Алексей Геннадьевич - руководитель разработки(1).doc"
DST_DOC = "Пименов Алексей Геннадьевич - руководитель разработки(2).doc"


# --------------------------------------------------------------------------
# Кодирование текста в RTF (как в hh-экспорте: \uc0\uNNNN для не-ASCII)
# --------------------------------------------------------------------------
def esc(text):
    out = []
    for ch in text:
        code = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == "{":
            out.append("\\{")
        elif ch == "}":
            out.append("\\}")
        elif ch == "\u00a0":
            out.append("\\~")
        elif code < 128:
            out.append(ch)
        else:
            if code > 32767:
                code -= 65536
            out.append("\\uc0\\u%d " % code)
    return "".join(out)


class Raw(str):
    """Кусок RTF, который вставляется как есть (уже с разметкой)."""


def lines_block(lines):
    r"""Склеивает абзацы через {\line} так же, как в описаниях hh-экспорта."""
    return "{\\line}".join(
        line if isinstance(line, Raw) else esc(line) for line in lines
    )


def section_header(title):
    return (
        "\\trowd\\cellx9638\n"
        "\\pard\\intbl\\itap1\\sa150\\sb500\\brdrb\\brdrs\\brdrcf2{\\fs22\\cf1 "
        + esc(title)
        + "}\\cell\n\\row\n\n"
    )


def desired_position_row(title, specialties, employment, work_format, travel):
    parts = [
        "\\trowd\\cellx9638\n",
        "\\pard\\intbl\\itap1\\sa100\\sl280{\\fs24\\b %s}\n" % esc(title),
        "\\pard\\intbl\\itap1\\sl260{\\fs18\n",
        "\\par{%s  }\n" % esc("Специализации:"),
    ]
    for item in specialties:
        parts.append("\\par\\li300{\\uc0\\u8212   %s}\n" % esc(item))
    parts.append("\\par\\par\n")
    parts.append("\\pard\\intbl\\itap1\\sl260{\\fs18\n")
    parts.append("%s\\par\n" % esc(employment))
    parts.append("%s\\par\n" % esc(work_format))
    parts.append("%s\n" % esc(travel))
    parts.append("}}\n\\cell\n\\row\n\n")
    return "".join(parts)


def about_row(lines):
    return (
        "\\trowd\\cellx9638\n"
        "\\pard\\intbl\\itap1\\sl260{\\fs18 " + lines_block(lines) + "}\n"
        "\\cell\n\\row\n\n"
    )


def job_row(date, duration, company, city, industries, industry_bullets,
            position, description, first=False):
    sb = "" if first else "\\sb250"
    parts = ["\\trowd\\cellx1400\\cellx1800\\cellx9638\n"]
    parts.append("\\pard\\intbl\\itap1%s\\sl220{\\fs16\\cf3 %s\\line %s}\\cell\n"
                 % (sb, esc(date), esc(duration)))
    parts.append("\\pard\\intbl\\itap1%s\\par\\cell\n" % sb)
    parts.append("\\pard\\intbl\\itap1%s\\sl280{\\fs24\\b %s }\\par\n" % (sb, esc(company)))
    parts.append("\\pard\\intbl\\itap1\\sl260{\\fs18\\cf1 %s}\\par\n" % esc(city))
    if industries:
        parts.append("{\\fs18 %s}" % esc(industries))
        for bullet in industry_bullets:
            parts.append("\\par\\li300{\n{\\fs18 \\uc0\\u8226  %s}\n}" % esc(bullet))
        parts.append("\\par\n")
    if position:
        parts.append("\\pard\\intbl\\itap1\\sl280\\sb60\\sa60{\\fs24 %s \\par}\n" % esc(position))
    if description:
        parts.append("\\pard\\intbl\\itap1\\sl260\\sa60{\\fs18 %s}\n" % lines_block(description))
    parts.append("\\cell\n\\row\n\n")
    return "".join(parts)


def tags_row(tags):
    parts = ["\\trowd\\cellx1800\\cellx9638\n",
             "\\pard\\intbl\\itap1\\sl220{\\fs16\\cf3 %s}\\cell\n" % esc("Навыки"),
             "\\pard\\intbl\\itap1\\sl260{\\fs18\n"]
    for tag in tags:
        # пробелы внутри тега — неразрывные (как в hh: \~), до экранирования в \uNNNN
        tag_rtf = esc(tag.replace(" ", "\u00a0"))
        parts.append("{\\cb5\\chcfpat5\\chcbpat5 %s}  " % tag_rtf)
    parts.append("}\n\\cell\n\\row\n\n")
    return "".join(parts)


def split_rows(raw):
    """Возвращает префикс и список строк таблицы исходного RTF."""
    start = raw.index("\\trowd\\trpaddft3")
    prefix = raw[:start]
    rows = re.findall(r"\\trowd.*?\\row", raw[start:], re.S)
    tail = raw[raw.rindex("\\pard}") :]
    return prefix, rows, tail


def rebuild_footer(prefix, stamp):
    cut = prefix.index("}{\\footerf{")
    head = prefix[: cut + 1]
    rtlch = "{\\rtlch\\fcs1 \\af0\\afs20 \\ltrch\\fcs0 \\f0\\fs16\\cf4 %s}"
    first = "{\\footerf{\\footery320 " + rtlch % esc("Резюме обновлено " + stamp) + "}}"
    second_text = "Пименов Алексей  \\uc0\\u8226   " + esc("Резюме обновлено " + stamp)
    second = "{\\footer{\\footery320 " + (rtlch % second_text) + "}}"
    return head + first + second + "\n\n"


# --------------------------------------------------------------------------
# Содержание резюме — по файлу .md
# --------------------------------------------------------------------------
ABOUT = [
    "Руководитель отдела разработки. 12 лет руковожу командами разработки: "
    "10 лет — руководитель группы frontend (UI), последние 2 года — руководитель "
    "отдела разработки из трёх команд (frontend, backend, математические "
    "исследования) до 19 человек, включая руководителей групп.",
    "Отвечаю за полный цикл поставки: планирование и выпуск версий, постановка "
    "задач, качество реализации, документация, сопровождение. Дополнительно "
    "выполняю часть задач руководителя проектов — координация отделов и команд, "
    "обеспечение сроков реализации функционала по проектам.",
    "Принимаю участие в обсуждении архитектуры приложений, проектировании "
    "клиент-серверного обмена по REST API и WebSocket, проектировании реляционных "
    "баз данных для систем документооборота и BPM. По ряду решений в предыдущих "
    "проектах выбор был за мной: BPM-движок, обзор и сравнение шин данных, "
    "структуры данных.",
    "Последние 15 лет — корпоративная веб-разработка: системы мониторинга "
    "производственных процессов, ЭДО и управление бизнес-процессами на Camunda "
    "BPM, отчётность и BI-виджеты с редактором, GIS на OpenLayers + PostGIS. "
    "Поддерживаю и развиваю legacy-приложения, перевожу интерфейсы на React, "
    "отвечал за архитектуру SPA и клиент-серверного взаимодействия.",
    Raw(
        "{\\b "
        + esc("Ранний опыт: C++ и системная разработка (2003–2010).")
        + "} "
        + esc(
            "Desktop- и системные приложения на C++ (Visual C++, MFC, wxWidgets, "
            "WinAPI) под Windows и Linux: видеозахват с камер и обработка "
            "видеопотока для построения 3D-моделей лица и распознавания по 3D- и "
            "2D-изображениям, приложения СКУД, работа с кардридерами, сборка "
            "проектов под Windows и установщиков."
        )
    ),
    "Управление и процессы: управление командами и руководителями групп, "
    "планирование и релизы (диаграммы Ганта в Jira и MS Project), Scrum/Agile, "
    "Kanban, найм и адаптация, наставничество, постановка задач, code review, "
    "работа с внутренними заказчиками, управление техническим долгом.",
    "Стек: JavaScript, ExtJS, React, Redux/MobX, HTML5, CSS, SVG, d3.js, "
    "OpenLayers, REST API, WebSocket, Node.js (mock-сервер для автотестов), "
    "Python 3.12 (Flask/FastAPI + PostgreSQL, Jinja, pet-проекты), Camunda BPM, "
    "ZeroMQ, PostgreSQL, PostGIS, MySQL, MongoDB, Docker, Jenkins, GitLab CI, "
    "Git, Jira.",
    "AI в разработке: Codex, DeepSeek, Ollama — генерация кода, код-ревью, "
    "прототипирование.",
    "Английский B1 — читаю техническую документацию.",
]

INDUSTRY_DYNASYS = "Информационные технологии, системная интеграция, интернет"
INDUSTRY_BULLETS_DYNASYS = [
    "Разработка программного обеспечения",
    "Системная интеграция, автоматизация технологических и бизнес-процессов предприятия, ИТ-консалтинг",
]
INDUSTRY_RKSS = "Информационные технологии, системная интеграция, интернет"
INDUSTRY_BULLETS_RKSS = ["Разработка программного обеспечения"]

JOB_CURRENT_DESCRIPTION = [
    "Принял подразделение из трёх команд (frontend, backend, математические "
    "исследования), около 15 человек, в период смены технического руководства. "
    "Цель — сохранить работоспособность подразделения, темп выпуска релизов и "
    "качество продуктов.",
    "Управление:",
    "- расширил зону ответственности: помимо frontend отвечал за реализацию "
    "продуктов со стороны backend и команды математических исследований;",
    "- формализовывал входящие требования от внутренних заказчиков, отдела продаж "
    "и топ-менеджмента: распределение задач по командам и разработчикам, "
    "приоритизация, контроль исполнения;",
    "- планировал работы по проектам диаграммами Ганта в Jira и MS Project;",
    "- ставил задачи группе QA и отделу производства (тестирование было их зоной "
    "ответственности), взаимодействовал с отделами интеграций и продаж, "
    "техническими писателями;",
    "- провёл около 50 собеседований за карьеру, нанял около 15 специалистов;",
    "- обучал группу frontend (до 5 человек), менторил руководителей групп и "
    "старших разработчиков.",
    "Процессы, внедрённые по моей инициативе:",
    "- обязательное code review на frontend и обязательное документирование нового "
    "функционала задачами в Jira;",
    "- формальная процедура оформления требований и задач во взаимодействии с "
    "отделами интеграций и продаж вместо устной постановки, которая приводила к "
    "конфликтам;",
    "- личная ответственность product owner’а за требования и его обязательное "
    "присутствие на Scrum-митингах.",
    "Результаты подразделения за период руководства:",
    "- главная цель выполнена: подразделение сохранило работоспособность и темп "
    "работы в период смены технического руководства;",
    "- сохранены сроки выпуска релизов: версии продуктов раз в 6 месяцев, новый "
    "функционал для действующих продуктов — за 1–3 месяца;",
    "- соблюдение SLA 24/7: сбои устранялись в течение суток, доработки и баги от "
    "заказчиков — в течение 10 рабочих дней;",
    "- система мониторинга масштабирована: объединена конфигурация трёх "
    "предприятий, объём данных вырос в 3–4 раза, число контролируемых объектов — "
    "с 50–100 тысяч до 500 тысяч;",
    "- повышена производительность и стабильность backend-сервисов информационных "
    "панелей: время инициализации сокращено с 20 минут до 2–3 минут, получение "
    "реальных данных — до 2 минут вместо сбоев и задержек до 5–10 минут;",
    "- модуль оповещений о состоянии оборудования: после рефакторинга таблиц "
    "ClickHouse и кода выдача до 2 млн записей ускорена с 30–60 секунд примерно "
    "до 5 секунд;",
    "- завершён переход на Python 3.12;",
    "- завершена сборка Docker-пакетов приложений BPM и ЭДО;",
    "- все приложения компании запущены в Kubernetes на production-стендах "
    "заказчиков;",
    "- выпущено приложение имитационного моделирования работы горнорудного "
    "карьера: годовой прогноз и оптимизация работы парка экскаваторов и "
    "автосамосвалов;",
    "- продукты внедрены на крупных предприятиях горнодобывающей и химической "
    "промышленности.",
    "Продукты подразделения: мониторинг производственных процессов, ЭДО и "
    "управление бизнес-процессами на Camunda BPM, информационные панели и редактор "
    "панелей, BI-виджеты и редактор виджетов, редакторы схем и конфигураций, "
    "инвентаризация оборудования, GIS на OpenLayers + PostGIS, имитационное "
    "моделирование производственных процессов.",
]

JOBS = [
    dict(
        date="Май 2024 — настоящее время",
        duration="2 года 5 месяцев",
        company="«Динамические Системы», ООО",
        city="Москва, dynasystems.ru",
        industries=INDUSTRY_DYNASYS,
        industry_bullets=INDUSTRY_BULLETS_DYNASYS,
        position="Руководитель отдела разработки (переведён с должности руководителя группы UI)",
        description=JOB_CURRENT_DESCRIPTION,
    ),
    dict(
        date="Декабрь 2020 — настоящее время",
        duration="5 лет 10 месяцев",
        company="«Динамические Системы», ООО",
        city="Москва",
        industries=INDUSTRY_DYNASYS,
        industry_bullets=INDUSTRY_BULLETS_DYNASYS,
        position="Руководитель группы UI (до перехода на должность руководителя отдела разработки)",
        description=[
            "- Руководил смешанной командой frontend, backend и QA, был Scrum "
            "Master: планирование, контроль сроков, уточнение требований с "
            "внутренними заказчиками.",
            "- Поддержка и развитие ранее созданных приложений, перевод "
            "legacy-интерфейсов на React, разработка новых приложений на React.",
            "- Новые продукты: автоматически генерируемые HTML-дашборды (native JS, "
            "backend Python + Jinja), BI-виджеты и редактор BI-виджетов, редакторы "
            "схем на draw2d.",
            "- Руководил созданием мобильных версий приложений на JavaScript и "
            "Flutter.",
        ],
    ),
    dict(
        date="Декабрь 2010 — Декабрь 2020",
        duration="10 лет 1 месяц",
        company="РКСС — Программные системы, ООО",
        city="Москва",
        industries=INDUSTRY_RKSS,
        industry_bullets=INDUSTRY_BULLETS_RKSS,
        position="Руководитель группы UI",
        description=[
            "- Руководил смешанными командами frontend, backend и QA, был Scrum "
            "Master: планирование и сроки по проекту, контроль процесса разработки, "
            "работа с внутренними заказчиками, взаимодействие с QA, техническими "
            "писателями и техподдержкой.",
            "- Продукты: корпоративный портал веб-приложений (ExtJS, SVG, W2UI, "
            "jQuery, d3.js), редактор информационных панелей, ЭДО и управление "
            "бизнес-процессами на Camunda BPM.",
            "- Приложения конфигурирования серверных приложений сбора и анализа "
            "данных об оборудовании (Visual C++, wxWidgets, CEF).",
        ],
    ),
    dict(
        date="Декабрь 2010 — Август 2012",
        duration="1 год 9 месяцев",
        company="РКСС — Программные системы, ООО",
        city="Москва",
        industries="",
        industry_bullets=[],
        position="Программист",
        description=[
            "Разработка приложений на Visual C++/wxWidgets для конфигурирования "
            "серверных приложений сбора и анализа данных об оборудовании и ПО.",
        ],
    ),
    dict(
        date="Сентябрь 2005 — Декабрь 2010",
        duration="5 лет 4 месяца",
        company="Artec Group, НПО «Информация»",
        city="Москва, www.artec-group.com",
        industries="",
        industry_bullets=[],
        position="Программист",
        description=[
            "Разработка desktop- и системных приложений на C++ (Visual Studio, "
            "wxWidgets, MFC, WinAPI) под Windows и Linux:",
            "- видеозахват с камер и обработка видеопотока для построения "
            "3D-моделей лица и распознавания по 3D- и 2D-изображениям;",
            "- приложения СКУД, работа с кардридерами;",
            "- отвечал за сборку проектов под Windows и сборку установщиков "
            "приложений;",
            "- продукты внедрены в промышленную эксплуатацию, в том числе в "
            "Государственном Эрмитаже.",
        ],
    ),
    dict(
        date="Октябрь 2004 — Август 2005",
        duration="11 месяцев",
        company="ООО Центр Мед. Профилактики «Истоки здоровья»",
        city="Рязань",
        industries="",
        industry_bullets=[],
        position="Программист",
        description=[
            "Разработка ПО для медицинской диагностики на C++ (Visual C++ 6): "
            "алгоритмизация, работа с устройством измерения пульса, автоматизация "
            "MS Word.",
        ],
    ),
    dict(
        date="Октябрь 2003 — Декабрь 2004",
        duration="1 год 3 месяца",
        company="ГНУ ВНИИМС",
        city="Рязань",
        industries="",
        industry_bullets=[],
        position="Программист",
        description=[
            "Приложения баз данных на Delphi: проектирование БД, визуальный "
            "интерфейс, SQL-запросы (Paradox 7, BDE).",
        ],
    ),
]

TAGS = [
    "Управление командой", "Управление разработкой", "Scrum", "Agile", "Kanban",
    "Планирование", "Постановка задач", "Code Review", "Наставничество",
    "Управление проектами", "Архитектура ПО", "JavaScript", "TypeScript", "React",
    "Redux", "MobX", "ExtJS", "HTML5", "CSS", "SVG", "d3.js", "OpenLayers",
    "REST API", "WebSocket", "Node.js", "Python", "FastAPI", "Flask", "PostgreSQL",
    "PostGIS", "MySQL", "MongoDB", "Camunda BPM", "Docker", "Jenkins", "Git",
    "Jira", "C++", "wxWidgets",
]


def build(stamp):
    raw = Path(SRC_DOC).read_bytes().decode("cp1251")
    prefix, rows, tail = split_rows(raw)

    def row(index):
        return rows[index].rstrip() + "\n\n"

    body = [rebuild_footer(prefix, stamp)]
    body.append(row(0))                                   # имя и личные данные
    body.append(row(1))                                   # раздел «Желаемая должность и зарплата»
    body.append(desired_position_row(
        "Руководитель отдела разработки",
        ["Руководитель отдела разработки", "Программист, разработчик"],
        "Тип занятости: полная занятость",
        "Формат работы: на месте работодателя, гибрид",
        "Желательное время в пути до работы: не более часа",
    ))
    body.append(section_header("Обо мне"))
    body.append(about_row(ABOUT))
    body.append(row(3))                                   # раздел «Опыт работы — 23 года»
    for index, job in enumerate(JOBS):
        body.append(job_row(first=index == 0, **job))
    body.append(row(11))                                  # раздел «Образование»
    body.append(row(12))                                  # «Высшее»
    body.append(row(13))                                  # 2005, РГРТА
    body.append(row(14))                                  # 2004, военная кафедра
    body.append(row(15))                                  # раздел «Навыки»
    body.append(row(16))                                  # знание языков
    body.append(tags_row(TAGS))
    body.append(row(18))                                  # раздел «Дополнительная информация»
    body.append(row(19))                                  # рекомендации
    body.append(tail)
    return "".join(body)


def main():
    stamp = datetime.now().strftime("%d %B %Y в %H:%M")
    months = {
        "January": "января", "February": "февраля", "March": "марта",
        "April": "апреля", "May": "мая", "June": "июня", "July": "июля",
        "August": "августа", "September": "сентября", "October": "октября",
        "November": "ноября", "December": "декабря",
    }
    for english, russian in months.items():
        stamp = stamp.replace(english, russian)
    stamp = stamp.lstrip("0")

    rtf = build(stamp)
    opening = rtf.count("{") - rtf.count("\\{")
    closing = rtf.count("}") - rtf.count("\\}")
    if opening != closing:
        raise SystemExit("несбалансированные скобки: {=%d }=%d" % (opening, closing))
    Path(DST_DOC).write_bytes(rtf.encode("cp1251"))
    print("записано:", DST_DOC, "-", len(rtf), "символов,", opening, "групп")


if __name__ == "__main__":
    sys.exit(main())
