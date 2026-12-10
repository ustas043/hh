"""Проверка целостности RTF: скобки, таблицы (строки/ячейки), картинка, текст.

Использование: python tools/check_rtf.py <файл.doc> [дамп текста.txt]
"""

import re
import sys


def visible_text(row):
    out = []
    i = 0
    while i < len(row):
        if row[i] == "\\":
            m = re.match(r"\\u(-?\d+) ?", row[i:])
            if m:
                code = int(m.group(1))
                out.append(chr(code + 65536 if code < 0 else code))
                i += m.end()
                continue
            m = re.match(r"\\'([0-9a-fA-F]{2})", row[i:])
            if m:
                out.append(bytes([int(m.group(1), 16)]).decode("cp1251"))
                i += m.end()
                continue
            m = re.match(r"\\([a-zA-Z]+)(-?\d+)? ?", row[i:])
            if m:
                word = m.group(1)
                out.append({"par": "\n", "line": "\n", "cell": " | ", "row": "\n",
                            "emdash": "—", "~": " "}.get(word, ""))
                i += m.end()
                continue
            i += 2
            continue
        out.append(row[i])
        i += 1
    return re.sub(r"[ \t]{2,}", " ", "".join(out))


def main():
    path = sys.argv[1]
    raw = open(path, "rb").read().decode("cp1251")

    opened = raw.count("{") - len(re.findall(r"\\[{}]", raw))
    closed = raw.count("}") - len(re.findall(r"\\[{}]", raw))
    print("группы: {=%d }=%d -> %s" % (opened, closed, "ок" if opened == closed else "ОШИБКА"))

    rows = re.findall(r"\\trowd.*?\\row", raw, re.S)
    print("строк таблицы: %d (\\trowd=%d, \\row=%d)"
          % (len(rows), len(re.findall(r"\\trowd", raw)), len(re.findall(r"\\row\b", raw))))
    problems = 0
    for number, row in enumerate(rows, 1):
        columns = len(re.findall(r"\\cellx", row))
        cells = len(re.findall(r"\\cell\b", row))
        if columns != cells:
            problems += 1
            print("  строка %d: колонок %d, ячеек %d — не совпадает" % (number, columns, cells))
    print("таблицы: %s" % ("ок" if problems == 0 else "ОШИБКА (%d строк)" % problems))

    pictures = re.findall(r"\\pict", raw)
    hexes = re.findall(r"\\pichgoal\d+\s*\n?\s*([0-9a-f]{100,})", raw)
    print("картинок: %d, hex-данных: %d (%s)"
          % (len(pictures), len(hexes), "ок" if len(pictures) == len(hexes) else "ОШИБКА"))

    if len(sys.argv) > 2:
        text = "\n".join(visible_text(row) for row in rows)
        open(sys.argv[2], "w", encoding="utf-8").write(text)
        print("текст выгружен:", sys.argv[2])


if __name__ == "__main__":
    main()
