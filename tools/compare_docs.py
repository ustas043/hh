"""Построчное сравнение двух hh-экспортов (.doc/RTF) по содержимому.

Использование: python tools/compare_docs.py <файл1.doc> <файл2.doc> [дамп.txt]
"""

import difflib
import re
import sys


def load(path):
    return open(path, "rb").read().decode("cp1251")


def unescape(fragment):
    """RTF -> обычный текст (без разметки)."""
    out = []
    i = 0
    while i < len(fragment):
        ch = fragment[i]
        if ch == "\\":
            m = re.match(r"\\u(-?\d+) ?", fragment[i:])
            if m:
                code = int(m.group(1))
                out.append(chr(code + 65536 if code < 0 else code))
                i += m.end()
                continue
            m = re.match(r"\\'([0-9a-fA-F]{2})", fragment[i:])
            if m:
                out.append(bytes([int(m.group(1), 16)]).decode("cp1251"))
                i += m.end()
                continue
            m = re.match(r"\\([a-zA-Z]+)(-?\d+)? ?", fragment[i:])
            if m:
                out.append({
                    "par": "\n", "line": "\n", "cell": "\t", "row": "\n",
                    "emdash": "—", "endash": "–", "lquote": "«", "rquote": "»",
                    "ldblquote": "“", "rdblquote": "”", "bullet": "•",
                    "tab": "\t", "~": " ",
                }.get(m.group(1), ""))
                i += m.end()
                continue
            if i + 1 < len(fragment) and fragment[i + 1] in "\\{}":
                out.append(fragment[i + 1])
                i += 2
                continue
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def paragraphs(path):
    raw = load(path)
    body = raw[raw.index("\\trowd\\trpaddft3"):]
    lines = []
    for row in re.findall(r"\\trowd.*?\\row", body, re.S):
        text = unescape(row)
        for line in re.split(r"[\n\r]+", text):
            clean = re.sub(r"[ \t\u00a0]+", " ", line.replace("\t", " ")).strip(" |")
            clean = clean.strip()
            if clean:
                lines.append(clean)
    return lines


def main():
    left, right = paragraphs(sys.argv[1]), paragraphs(sys.argv[2])
    print("абзацев: %s — %d, %s — %d" % (sys.argv[1], len(left), sys.argv[2], len(right)))
    diff = list(difflib.unified_diff(left, right, fromfile=sys.argv[1], tofile=sys.argv[2], lineterm="", n=1))
    text = "\n".join(diff)
    print(text)
    if len(sys.argv) > 3:
        open(sys.argv[3], "w", encoding="utf-8").write(text)


if __name__ == "__main__":
    main()
