"""Экспорт читаемого архива диалогов Codex для текущего проекта.

Скрипт читает журналы из ``~/.codex/sessions``, выбирает сессии, созданные
для текущего каталога, и сохраняет пользовательские сообщения и ответы
ассистента в ``dialogues/``. Системные инструкции, reasoning и технические
выводы инструментов в архив не включаются.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "dialogues"
SESSIONS_ROOT = Path.home() / ".codex" / "sessions"

MANUAL_TITLES = {
    "01a20844": "Отклики на вакансии",
    "01a0f2e0": "Отклики на C++ вакансии",
    "01a115bc": "Руководящие вакансии и TechLead",
    "01a12f41": "Ответы на вопросы чат-бота hh.ru",
    "01a25eed": "Release Notes 8.1, ATS и резюме",
    "01a0d43c": "Работа с резюме и инструкциями",
    "01a0d2d8": "Работа с резюме, ранняя сессия",
    "01a25480": "Служебная сессия проекта hh",
}

SYSTEM_PREFIXES = (
    "# AGENTS.md instructions",
    "AGENTS.md instructions",
    "The following is the Codex agent history",
    "<app-context>",
    "<environment_context>",
    "<permissions instructions>",
    "<collaboration_mode>",
    "# Глобальные инструкции Codex",
    "These AGENTS.md instructions replace",
)


def message_text(payload: dict, role: str) -> str | None:
    candidates = []
    for item in payload.get("content", []) or []:
        if not isinstance(item, dict) or not isinstance(item.get("text"), str):
            continue
        text = item["text"].strip()
        if not text:
            continue
        if role == "user" and text.startswith(SYSTEM_PREFIXES):
            continue
        if role == "user" and (
            "AGENTS.md instructions" in text[:250]
            or "The following is the Codex agent history" in text[:250]
        ):
            continue
        candidates.append(text)

    if not candidates:
        return None
    return candidates[-1] if role == "user" else "\n".join(candidates)


def safe_filename(title: str) -> str:
    cleaned = re.sub(r"[^A-Za-zА-Яа-яЁё0-9 _-]+", "", title).strip()
    return cleaned.replace(" ", "-")[:60] or "dialog"


def export() -> list[tuple[str, str, str, str, int]]:
    threads: dict[str, dict] = {}

    for path in SESSIONS_ROOT.rglob("*.jsonl"):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
            first = json.loads(lines[0])
        except (OSError, IndexError, json.JSONDecodeError):
            continue

        if first.get("type") != "session_meta":
            continue
        meta = first.get("payload", {})
        session_cwd = Path(meta.get("cwd", ""))
        if session_cwd.resolve(strict=False) != PROJECT_ROOT:
            continue

        session_id = meta.get("session_id") or meta.get("id") or path.stem
        thread = threads.setdefault(
            session_id,
            {"messages": {}, "source_files": []},
        )
        thread["source_files"].append(path.name)

        for line in lines[1:]:
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("type") != "response_item":
                continue

            payload = event.get("payload", {})
            role = payload.get("role")
            if payload.get("type") != "message" or role not in {"user", "assistant"}:
                continue

            text = message_text(payload, role)
            if not text:
                continue

            message_id = payload.get("id") or (
                f"{event.get('timestamp', '')}|{role}|{text[:100]}"
            )
            thread["messages"][message_id] = (
                event.get("timestamp", ""),
                role,
                text,
            )

    OUTPUT_DIR.mkdir(exist_ok=True)
    rows = []
    for session_id, thread in threads.items():
        messages = sorted(thread["messages"].values(), key=lambda item: item[0])
        if not messages:
            continue

        title = MANUAL_TITLES.get(session_id[:8], "Диалог проекта hh")
        date = (messages[0][0] or "")[:10] or "unknown-date"
        filename = f"{date}-{session_id[:8]}-{safe_filename(title)}.md"

        body = [
            f"# {title}",
            "",
            f"- Session ID: `{session_id}`",
            f"- Сообщений в архиве: {len(messages)}",
            "- Исходные части журнала: "
            + ", ".join(f"`{name}`" for name in thread["source_files"]),
            "",
            "> Читаемый архив сообщений пользователя и ответов ассистента "
            "без системных инструкций, reasoning и технических выводов инструментов.",
            "",
        ]
        for timestamp, role, text in messages:
            label = "Пользователь" if role == "user" else "Ассистент"
            body.extend([f"## {label} — {timestamp}", "", text, ""])

        (OUTPUT_DIR / filename).write_text(
            "\n".join(body).rstrip() + "\n",
            encoding="utf-8",
        )
        rows.append((date, session_id, title, filename, len(messages)))

    rows.sort(reverse=True)
    index = [
        "# Архив диалогов проекта hh",
        "",
        f"Экспортировано: {datetime.now().strftime('%d.%m.%Y %H:%M')}.",
        "",
        "Архив содержит пользовательские сообщения и ответы ассистента. "
        "Служебные инструкции, reasoning и технические выводы инструментов исключены.",
        "",
    ]
    for date, session_id, title, filename, count in rows:
        index.append(
            f"- [{title}]({filename}) — {date}, `{session_id[:8]}`, "
            f"сообщений: {count}"
        )

    (OUTPUT_DIR / "README.md").write_text(
        "\n".join(index).rstrip() + "\n",
        encoding="utf-8",
    )
    return rows


if __name__ == "__main__":
    exported = export()
    print(f"Экспортировано сессий: {len(exported)}")
    for date, session_id, title, filename, count in exported:
        print(f"{date} | {title} | {count} | {filename}")
