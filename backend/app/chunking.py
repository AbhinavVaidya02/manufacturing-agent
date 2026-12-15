"""Read the PDF and Word documents and cut them into chunks.

The strategy follows how these documents are written:
  * Manuals and setup guides: one chunk per section (one topic each, for example
    "Troubleshooting E102"). A long section is split with some overlap.
  * RCA reports and SOPs: kept whole, because the cause, the fix and the
    history only make sense together.
  * Every chunk starts with the document title and section name, so a chunk
    still says which machine it is about when read on its own.
"""
import csv
import re
from pathlib import Path

import pdfplumber
from docx import Document
from docx.table import Table

from app import config

CHUNK_SIZE = 1200        # characters, roughly 300 tokens
OVERLAP = 200            # characters repeated between two pieces of a long section
WHOLE_DOC_LIMIT = 3000   # RCA reports and SOPs are shorter than this
CODE_PATTERN = re.compile(r"\b[EAHPC]\d{3}\b")


def table_lines(rows: list[list]) -> list[str]:
    """Write a table as one readable line per row: 'Code: E101; Severity: critical'."""
    clean = [[" ".join(str(cell or "").split()) for cell in row] for row in rows]
    header, body = clean[0], clean[1:]
    return ["; ".join(f"{h}: {v}" for h, v in zip(header, row)) for row in body]


def read_pdf(path: Path) -> list[tuple[str, str]]:
    """Return [(section heading, section text)]. Headings are the larger-font lines."""
    sections = [["Document details", []]]
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            tables = page.find_tables()
            boxes = [t.bbox for t in tables]
            items = [(t.bbox[1], False, table_lines(t.extract())) for t in tables]
            for line in page.extract_text_lines():
                inside_table = any(top - 1 <= line["top"] <= bottom for _, top, _, bottom in boxes)
                is_footer = line["top"] > page.height - 45
                if not inside_table and not is_footer:
                    size = line["chars"][0]["size"]
                    heading = bool(12 <= size < 16 and re.match(r"\d+\. ", line["text"]))
                    items.append((line["top"], heading, [line["text"]]))
            for _, heading, lines in sorted(items, key=lambda item: item[0]):
                if heading:
                    sections.append([lines[0].split(". ", 1)[1], []])
                else:
                    sections[-1][1].extend(lines)
    return [(name, "\n".join(lines)) for name, lines in sections if lines]


def read_docx(path: Path) -> list[tuple[str, str]]:
    sections = [["Document details", []]]
    for block in Document(path).iter_inner_content():
        if isinstance(block, Table):
            sections[-1][1].extend(table_lines([[c.text for c in row.cells] for row in block.rows]))
        elif block.style.name == "Heading 1":
            sections.append([re.sub(r"^\d+\. ", "", block.text), []])
        elif block.text.strip() and block.style.name != "Title":
            sections[-1][1].append(block.text)
    return [(name, "\n".join(lines)) for name, lines in sections if lines]


def split_long(text: str) -> list[str]:
    """Split on line breaks, repeating the last lines of each piece in the next."""
    if len(text) <= CHUNK_SIZE:
        return [text]
    pieces, current = [], []
    for line in text.split("\n"):
        if current and len("\n".join(current + [line])) > CHUNK_SIZE:
            pieces.append("\n".join(current))
            kept = []
            for old in reversed(current):
                if len("\n".join([old] + kept)) > OVERLAP:
                    break
                kept.insert(0, old)
            current = kept
        current.append(line)
    pieces.append("\n".join(current))
    return pieces


def chunk_document(info: dict) -> list[dict]:
    path = config.DATA_DIR / info["file_path"]
    sections = read_pdf(path) if path.suffix == ".pdf" else read_docx(path)
    # Employee names are private: remove them before anything leaves this computer.
    sections = [(name, re.sub(r"(Value: )?(?<=Field: Investigator; )Value: .*", "Value: [name removed]", text))
                for name, text in sections]

    keep_whole = False
    if info["document_type"] in ("rca_report", "sop"):
        whole = "\n\n".join(f"{name}\n{text}" for name, text in sections)
        if len(whole) <= WHOLE_DOC_LIMIT:
            sections = [("Full report", whole)]
            keep_whole = True

    chunks = []
    for name, text in sections:
        for piece in [text] if keep_whole else split_long(text):
            full_text = f"{info['title']} | {name}\n{piece}"
            chunks.append({
                "id": f"{info['document_id']}#{len(chunks) + 1}",
                "text": full_text,
                "document_id": info["document_id"],
                "document_type": info["document_type"],
                "title": info["title"],
                "section": name,
                "model": info["model"],
                "machine_id": info["machine_id"],
                "error_codes": sorted(set(CODE_PATTERN.findall(full_text))),
            })
    return chunks


def all_chunks() -> list[dict]:
    with open(config.DATA_DIR / "documents.csv", encoding="utf-8") as file:
        return [chunk for info in csv.DictReader(file) for chunk in chunk_document(info)]
