#!/usr/bin/env python3
"""Build chapter JSON from the official UGV Humwatan USFM.

Scripture words and punctuation are preserved. Markup is removed, footnote
text is stored beside the verse, and line breaks collapse to spaces.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
USFM_DIR = ROOT / "source" / "usfm"
CHAPTERS_DIR = ROOT / "chapters"

BOOK_ORDER = [
    "GEN", "EXO", "LEV", "NUM", "DEU", "JOS", "JDG", "RUT",
    "1SA", "2SA", "1KI", "2KI", "1CH", "2CH", "EZR", "NEH",
    "EST", "JOB", "PSA", "PRO", "ECC", "SNG", "ISA", "JER",
    "LAM", "EZK", "DAN", "HOS", "JOL", "AMO", "OBA", "JON",
    "MIC", "NAM", "HAB", "ZEP", "HAG", "ZEC", "MAL", "MAT",
    "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL",
    "EPH", "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT",
    "PHM", "HEB", "JAS", "1PE", "2PE", "1JN", "2JN", "3JN",
    "JUD", "REV",
]

MARKER = re.compile(r"\\([A-Za-z0-9]+)(\*)?")
VERSE_LABEL = re.compile(
    r"^[\s\u200e\u200f]*(\d+)(?:[\u200e\u200f]*-[\u200e\u200f]*(\d+))?(.*)$",
    re.S,
)
CHAPTER_LABEL = re.compile(r"^[\s\u200e\u200f]*(\d+)")
BOOK_LABEL = re.compile(r"^[\s\u200e\u200f]*([0-9A-Z]{3})")

IGNORED = {
    "id", "ide", "h", "toc2", "toc3", "mt1", "b", "nb",
}
FOOTNOTE_TEXT = {"fk", "fq", "ft", "fqa", "xt"}
TEXT_MARKERS = {"p", "q1", "m"}

DESCRIPTION = (
    "<h2>کتابِ مقدّس</h2>"
    "<h2>UGV Humwatan Edition</h2>"
    "<h2>The Holy Bible in Urdu, Urdu Geo Version, Humwatan Edition, Urdu Script</h2>"
    "<p>Copyright © 2026 Urdu Geo Version<br>"
    'Language: <a href="http://www.ethnologue.org/language/urd">اردو (Urdu)</a></p>'
    "<p>This translation is made available to you under the terms of the "
    '<a href="https://creativecommons.org/licenses/by-nc-nd/4.0/">'
    "Creative Commons Attribution-Noncommercial-No Derivatives license 4.0.</a></p>"
    "<p>You may share and redistribute this Bible translation or extracts from it "
    "in any format, provided that:</p><ul>"
    "<li>You include the above copyright and source information.</li>"
    "<li>You do not sell this work for a profit.</li>"
    "<li>You do not change any of the words or punctuation of the Scriptures.</li>"
    "</ul>"
    "<p>Official USFM, last updated 3 December 2026: "
    '<a href="https://ugvhumwatan.org/static/Urdu_USFM.zip">ugvhumwatan.org</a>. '
    "The chapter JSON is a mechanical conversion of that USFM. "
    "Scripture words and punctuation are unchanged.</p>"
)

COPYRIGHT = """Copyright © 2026 Urdu Geo Version

UGV Humwatan Edition. The Holy Bible in Urdu.

This Bible is made available under the terms of the Creative Commons Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0) license.

You may share and redistribute this Bible translation or extracts from it in any format, provided that:

- You include the above copyright and source information.
- You do not sell this work for a profit.
- You do not change any of the words or punctuation of the Scriptures.

Source: https://ugvhumwatan.org/en/
USFM: https://ugvhumwatan.org/static/Urdu_USFM.zip (last updated 3 December 2026)
"""


def normalize(text: str) -> str:
    text = text.replace("\u200e", "").replace("\u200f", "")
    text = text.replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def tokenize(text: str) -> list[tuple[str, str]]:
    marks = list(MARKER.finditer(text))
    tokens: list[tuple[str, str]] = []
    for index, mark in enumerate(marks):
        start = mark.end()
        end = marks[index + 1].start() if index + 1 < len(marks) else len(text)
        tag = mark.group(1) + ("*" if mark.group(2) else "")
        tokens.append((tag, text[start:end]))
    return tokens


def is_span_lead(tokens: list[tuple[str, str]], index: int) -> bool:
    """Paragraph text placed before \\c and continued with \\nb belongs to the next verse."""
    saw_chapter = False
    for tag, content in tokens[index + 1 :]:
        if tag == "v":
            return False
        if tag in {"f", "f*", "fr", "fk", "ft", "fq", "fqa", "xt", "b", "nb"}:
            if tag == "nb" and saw_chapter:
                return True
            continue
        if tag in TEXT_MARKERS and not content.strip():
            continue
        if tag == "c" and not saw_chapter:
            saw_chapter = True
            continue
        return False
    return False


def parse_book(path: Path) -> dict:
    tokens = tokenize(path.read_text(encoding="utf-8"))
    book_code = ""
    book_name = ""
    unknown: set[str] = set()

    chapters: list[dict] = []
    chapter_number = 0
    verses: list[dict] = []
    sections: list[dict] = []
    current: dict | None = None
    pending_parts: list[str] = []
    pending_notes: list[dict] = []
    pending_sections: list[dict] = []

    def finish_verse() -> None:
        nonlocal current
        if current is None:
            return
        verses.append(current)
        current = None

    def finish_chapter() -> None:
        nonlocal chapter_number, verses, sections
        if chapter_number == 0:
            return
        finish_verse()
        chapters.append(
            {
                "chapter": chapter_number,
                "sections": sections,
                "verses": verses,
            }
        )
        chapter_number = 0
        verses = []
        sections = []

    def attach_sections(verse_number: int) -> None:
        nonlocal pending_sections
        for section in pending_sections:
            sections.append(
                {
                    "verse": verse_number,
                    "level": section["level"],
                    "text": section["text"],
                }
            )
        pending_sections = []

    def append_parts(parts: list[str]) -> None:
        assert current is not None
        cleaned = [normalize(part) for part in parts]
        cleaned = [part for part in cleaned if part]
        if not cleaned:
            return
        if current["parts"]:
            current["parts"].extend(cleaned)
        else:
            current["parts"] = cleaned

    index = 0
    while index < len(tokens):
        tag, content = tokens[index]

        if tag == "id" and not book_code:
            matched = BOOK_LABEL.match(content)
            if not matched:
                raise SystemExit(f"{path.name}: missing book id")
            book_code = matched.group(1)
        elif tag == "toc1" and not book_name:
            book_name = normalize(content)
        elif tag == "c":
            matched = CHAPTER_LABEL.match(content)
            if not matched:
                raise SystemExit(f"{path.name}: bad chapter marker {content!r}")
            finish_chapter()
            chapter_number = int(matched.group(1))
        elif tag in {"s1", "ms1"}:
            pending_sections.append({"level": tag, "text": normalize(content)})
        elif tag in TEXT_MARKERS:
            if content.strip() and is_span_lead(tokens, index):
                pending_parts.append(content)
            elif current is not None and content.strip():
                attach_sections(current["verse"])
                append_parts([content])
            elif content.strip():
                pending_parts.append(content)
        elif tag == "v":
            matched = VERSE_LABEL.match(content)
            if not matched:
                raise SystemExit(f"{path.name}: bad verse marker {content!r}")
            if chapter_number == 0:
                raise SystemExit(f"{path.name}: verse before chapter")
            finish_verse()
            start = int(matched.group(1))
            end = int(matched.group(2)) if matched.group(2) else None
            attach_sections(start)
            current = {
                "verse": start,
                "verse_end": end,
                "parts": [],
                "notes": pending_notes,
            }
            pending_notes = []
            opening = pending_parts + [matched.group(3)]
            pending_parts = []
            append_parts(opening)
        elif tag == "f":
            # A footnote inside a paragraph that crosses \\c with \\nb belongs to the next verse.
            note, index = parse_footnote(tokens, index)
            if current is None or is_span_lead(tokens, index):
                pending_notes.append(note)
            else:
                current["notes"].append(note)
        elif tag == "f*":
            # Text after the closing marker is the rest of the verse, not part of the note.
            if content.strip() and (current is None or is_span_lead(tokens, index)):
                pending_parts.append(content)
            elif content.strip():
                append_parts([content])
        elif tag in IGNORED:
            pass
        elif tag in FOOTNOTE_TEXT or tag == "fr":
            unknown.add(tag)
        else:
            unknown.add(tag)
            if content.strip() and current is not None:
                append_parts([content])
            elif content.strip():
                pending_parts.append(content)

        index += 1

    finish_chapter()
    if pending_parts or pending_sections or pending_notes:
        raise SystemExit(f"{path.name}: unattached text at end of book")
    if unknown:
        raise SystemExit(f"{path.name}: unhandled markers {sorted(unknown)}")
    if not book_code or not book_name:
        raise SystemExit(f"{path.name}: missing id or title")
    return {"code": book_code, "name": book_name, "chapters": chapters}


def parse_footnote(tokens: list[tuple[str, str]], index: int) -> tuple[dict, int]:
    caller = normalize(tokens[index][1])
    reference = ""
    raw_parts: list[str] = []
    index += 1
    while index < len(tokens) and tokens[index][0] != "f*":
        tag, content = tokens[index]
        if tag == "fr":
            reference = normalize(content)
        elif tag in FOOTNOTE_TEXT:
            raw_parts.append(content)
        elif tag == "f":
            raise SystemExit("nested footnote")
        else:
            raise SystemExit(f"unexpected marker inside footnote: {tag}")
        index += 1
    if index >= len(tokens) or tokens[index][0] != "f*":
        raise SystemExit("footnote was not closed")
    note = {"caller": caller}
    if reference:
        note["reference"] = reference
    note["text"] = normalize("".join(raw_parts))
    # Leave the closing marker for the main loop so text after it stays in the verse.
    return note, index - 1


def verse_object(book_id: int, book_name: str, chapter: int, verse: dict) -> dict:
    text = normalize(" ".join(verse["parts"]))
    obj = {
        "book_name": book_name,
        "book": book_id,
        "chapter": chapter,
        "verse": verse["verse"],
    }
    if verse["verse_end"] is not None:
        obj["verse_end"] = verse["verse_end"]
    obj["text"] = text
    if verse["notes"]:
        obj["notes"] = verse["notes"]
    return obj


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def metadata() -> dict:
    return {
        "name": "کتابِ مقدّس",
        "shortname": "کتابِ مقدّس",
        "module": "urdgvu",
        "year": "2026",
        "publisher": "Urdu Geo Version",
        "owner": "Urdu Geo Version",
        "description": DESCRIPTION,
        "lang": None,
        "lang_short": "ur",
        "copyright": 0,
        "copyright_statement": COPYRIGHT.strip() + "\n",
        "url": "https://ugvhumwatan.org/en/",
        "citation_limit": 0,
        "restrict": 0,
        "italics": 0,
        "strongs": 0,
        "red_letter": 0,
        "paragraph": 0,
        "official": 1,
        "research": 1,
        "module_version": "2026-12-03",
        "audio_structure": None,
    }


def build() -> None:
    files = sorted(USFM_DIR.glob("*.usfm"))
    if len(files) != 66:
        raise SystemExit(f"expected 66 USFM files, found {len(files)}")

    parsed = [parse_book(path) for path in files]
    by_code = {book["code"]: book for book in parsed}
    missing = [code for code in BOOK_ORDER if code not in by_code]
    extra = sorted(set(by_code) - set(BOOK_ORDER))
    if missing or extra or len(by_code) != 66:
        raise SystemExit(f"book id mismatch missing={missing} extra={extra}")

    if CHAPTERS_DIR.exists():
        shutil.rmtree(CHAPTERS_DIR)

    books = []
    verse_total = 0
    chapter_total = 0
    note_total = 0
    range_total = 0
    for book_id, code in enumerate(BOOK_ORDER, start=1):
        book = by_code[code]
        books.append(
            {
                "id": book_id,
                "name": book["name"],
                "chapter_count": len(book["chapters"]),
            }
        )
        for chapter in book["chapters"]:
            chapter_total += 1
            verses = [
                verse_object(book_id, book["name"], chapter["chapter"], verse)
                for verse in chapter["verses"]
            ]
            verse_total += len(verses)
            note_total += sum(len(verse.get("notes", [])) for verse in verses)
            range_total += sum(1 for verse in verses if "verse_end" in verse)
            payload = {
                "book": book_id,
                "book_name": book["name"],
                "chapter": chapter["chapter"],
                "verse_count": len(verses),
                "verses": verses,
            }
            if chapter["sections"]:
                payload = {
                    "book": book_id,
                    "book_name": book["name"],
                    "chapter": chapter["chapter"],
                    "verse_count": len(verses),
                    "sections": chapter["sections"],
                    "verses": verses,
                }
            write_json(
                CHAPTERS_DIR / str(book_id) / f"{chapter['chapter']}.json",
                payload,
            )

    write_json(ROOT / "books.json", books)
    write_json(ROOT / "metadata.json", metadata())
    print(
        f"books={len(books)} chapters={chapter_total} "
        f"verses={verse_total} notes={note_total} ranges={range_total}"
    )


if __name__ == "__main__":
    build()
