"""Find matching phrases in this game's vocabulary without sending or saving the request."""
import re
import sys
from pathlib import Path


def normalize(text):
    return " ".join(re.findall(r"\w+", text.casefold().replace("’", "").replace("'", "")))


def lookup(root, request):
    text = " " + normalize(request) + " "
    for book in ("my-words.md", "word-book.md"):
        rows = []
        table = False
        for line in (root / book).read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line.startswith("|"):
                table = False
            elif re.fullmatch(r"[| :\-]+", line) and "---" in line:
                table = True
            elif table:
                fields = line.strip("| ").split("|")
                if len(fields) >= 2:
                    for phrase in re.split(r",|\s+/\s+", fields[0]) if book == "word-book.md" else fields[:1]:
                        key = normalize(phrase)
                        if key and f" {key} " in text:
                            rows.append((key, line))
        # A specific expression wins over a shorter one inside it.
        seen = set()
        for key, line in sorted(rows, key=lambda row: -len(row[0])):
            if f" {key} " in text:
                text = text.replace(f" {key} ", " / ")
                if line not in seen:
                    seen.add(line)
                    yield f"{book} {line}"


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent
    matches = lookup(folder if folder.name == ".team" else folder / "shared", " ".join(sys.argv[1:]))
    print("\n".join(matches) or "No exact phrase. Search by meaning and keep the owner's wording.")
