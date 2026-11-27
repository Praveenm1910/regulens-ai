from __future__ import annotations

import re
from dataclasses import dataclass

PATTERNS = [
    re.compile(r"^\s*(\d+(?:\.\d+)*)[.)]?\s+(.*)$"),
    re.compile(r"^\s*([A-Z])\.\s+(.*)$"),
    re.compile(r"^\s*Clause\s+(\d+(?:\.\d+)*)\s*[:\-]?\s*(.*)$", re.I),
    re.compile(r"^\s*(Section\s+\d+(?:\.\d+)*)\s*[:\-]?\s*(.*)$", re.I),
]


@dataclass
class ClauseSpan:
    clause_number: str
    clause_text: str
    start_offset: int
    end_offset: int
    page_number: int | None = None


def _page_for_offset(offset: int, page_starts: list[tuple[int, int]]) -> int | None:
    page = None
    for start, number in page_starts:
        if start <= offset:
            page = number
        else:
            break
    return page


def split_clauses(
    text: str, page_starts: list[tuple[int, int]] | None = None, fallback_chunk_size: int = 1200
) -> list[ClauseSpan]:
    """Split text on explicit numbering, falling back to paragraph groups.

    Offsets refer to the exact source string so citations can be verified.
    """
    page_starts = page_starts or []
    lines = text.splitlines(keepends=True)
    raw: list[tuple[str, str, int, int]] = []  # number, body, start, end
    cursor = 0
    current_number = "PREAMBLE"
    current_start = 0
    current_body = ""

    for line in lines:
        stripped = line.strip()
        matched = None
        if stripped:
            for pattern in PATTERNS:
                match = pattern.match(stripped)
                if match:
                    matched = (match.group(1), match.group(2), cursor)
                    break
        if matched:
            if current_body.strip():
                raw.append((current_number, current_body, current_start, cursor))
            current_number, current_body, current_start = matched[0], matched[1], matched[2]
        else:
            current_body += line
        cursor += len(line)
    if current_body.strip():
        raw.append((current_number, current_body, current_start, cursor))

    # Paragraph fallback when no numbering was detected.
    if len(raw) == 1 and len(raw[0][1]) > fallback_chunk_size:
        paragraphs = re.split(r"\n\s*\n", raw[0][1])
        start = raw[0][2]
        raw = []
        for index, paragraph in enumerate(paragraphs, start=1):
            if not paragraph.strip():
                start += len(paragraph) + 2
                continue
            raw.append((f"P{index}", paragraph.strip(), start, start + len(paragraph)))
            start += len(paragraph) + 2

    return [
        ClauseSpan(
            clause_number=number,
            clause_text=body.strip(),
            start_offset=start,
            end_offset=end,
            page_number=_page_for_offset(start, page_starts),
        )
        for number, body, start, end in raw
        if body.strip()
    ]
