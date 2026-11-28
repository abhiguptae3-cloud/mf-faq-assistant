"""
ingest.py  -  Block 3 of the MF FAQ assistant.

What it does:
  1. Reads data/sources.csv (the list of official URLs).
  2. Downloads each page or PDF and pulls out the plain text (page by page).
  3. Splits the text into small overlapping chunks.
  4. Stores the chunks, with their source details, in a local ChromaDB database.

Run it from the project folder (with the virtual environment active):
    python ingest.py             # downloads anything not already saved
    python ingest.py --refresh   # downloads everything again
"""
import csv
import io
import json
import re
import sys
import time
from datetime import date
from pathlib import Path

import chromadb
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

# Keep Windows consoles from crashing on unusual characters.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
RAW = DATA / "raw"
CHROMA_DIR = DATA / "chroma"
SOURCES_CSV = DATA / "sources.csv"
MANUAL = DATA / "manual"   # pages/PDFs you saved yourself from the browser (named <id>.txt or <id>.pdf)
COLLECTION = "mf_faq"

CHUNK_SIZE = 500       # characters per chunk
CHUNK_OVERLAP = 100    # characters shared by neighbouring chunks
MIN_TEXT_CHARS = 500   # a source with less text than this is flagged
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/pdf,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9",
    "Referer": "https://www.google.com/",
}


# ---------------------------------------------------------------- reading the list
def load_sources(path=SOURCES_CSV):
    if not Path(path).exists():
        sys.exit(f"Cannot find {path}\nPut sources.csv inside the 'data' folder and try again.")
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("url") or "").strip()]
    needed = {"id", "url", "title", "doc_type", "scheme"}
    if rows and not needed.issubset(rows[0].keys()):
        sys.exit(f"sources.csv must have these columns: {sorted(needed)}")
    return rows


# ---------------------------------------------------------------- downloading
def download(url, retries=3):
    last_error = None
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=60)
            r.raise_for_status()
            return r.content, r.headers.get("Content-Type", "")
        except requests.RequestException as e:
            last_error = e
            time.sleep(2 * (attempt + 1))
    raise last_error


def is_pdf(content, content_type):
    return content[:5] == b"%PDF-" or "pdf" in content_type.lower()


# ---------------------------------------------------------------- extracting text
def clean(text):
    text = text.replace("\x00", " ")
    text = text.replace("\u00e2,\u00b9", "Rs ").replace("\u20b9", "Rs ")   # rupee sign (also its garbled form)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def pdf_pages(content):
    reader = PdfReader(io.BytesIO(content))
    if reader.is_encrypted:
        reader.decrypt("")
    pages = []
    for page in reader.pages:
        try:
            pages.append(clean(page.extract_text() or ""))
        except Exception:
            pages.append("")
    return pages


def html_pages(content):
    soup = BeautifulSoup(content, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "nav", "header", "footer", "form", "iframe"]):
        tag.decompose()
    lines = [ln.strip() for ln in soup.get_text("\n").splitlines()]
    lines = [ln for ln in lines if len(ln) > 2]
    return [clean("\n".join(lines))]


def manual_source(sid):
    """If you saved this source yourself into data/manual (<id>.pdf or <id>.txt), use it."""
    for ext in ("pdf", "txt", "html"):
        f = MANUAL / f"{sid}.{ext}"
        if f.exists():
            when = date.fromtimestamp(f.stat().st_mtime).isoformat()
            if ext == "pdf":
                pages = pdf_pages(f.read_bytes())
            elif ext == "html":
                pages = html_pages(f.read_bytes())
            else:
                pages = [clean(f.read_text(encoding="utf-8", errors="replace"))]
            return {"fetched_date": when, "pages": pages}
    return None


def get_source(row, refresh=False):
    """Return {'fetched_date': ..., 'pages': [...]} for one source, using the saved copy if present."""
    RAW.mkdir(parents=True, exist_ok=True)
    sid = row["id"].strip()
    manual = manual_source(sid)
    if manual:
        return manual
    cache = RAW / f"{sid}.json"
    if cache.exists() and not refresh:
        return json.loads(cache.read_text(encoding="utf-8"))

    content, content_type = download(row["url"].strip())
    pages = pdf_pages(content) if is_pdf(content, content_type) else html_pages(content)
    record = {"fetched_date": date.today().isoformat(), "pages": pages}
    cache.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")

    # A plain-text copy you can open in Notepad to check what was extracted.
    readable = "\n\n".join(f"--- page {i} ---\n{p}" for i, p in enumerate(pages, 1))
    (RAW / f"{sid}.txt").write_text(readable, encoding="utf-8")
    return record


# ---------------------------------------------------------------- chunking
def chunk_text(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Cut text into pieces of about `size` characters; neighbours share `overlap` characters."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            # Pull the cut back to a space or line break so words are not split in half.
            cut = max(text.rfind(" ", start + size // 2, end), text.rfind("\n", start + size // 2, end))
            if cut > start:
                end = cut
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def make_header(row):
    """A short label added to every chunk so the search knows which scheme and plan it belongs to."""
    parts = [f"Source: {row['title'].strip()}", f"Scheme: {row['scheme'].strip()}"]
    plan = (row.get("plan") or "").strip()
    if plan and plan.lower() not in ("n/a", "all"):
        parts.append(f"Plan: {plan}")
    return ". ".join(parts) + "."


def build_chunks(rows, refresh=False):
    chunks, report = [], []
    for row in rows:
        sid = row["id"].strip()
        try:
            record = get_source(row, refresh)
        except Exception as e:
            report.append({"id": sid, "scheme": row["scheme"], "type": row["doc_type"],
                           "pages": 0, "chars": 0, "chunks": 0, "status": f"FAILED: {str(e)[:70]}"})
            continue

        header = make_header(row)
        n_chunks, total_chars = 0, 0
        for page_no, page_text in enumerate(record["pages"], 1):
            total_chars += len(page_text)
            for j, piece in enumerate(chunk_text(page_text)):
                chunks.append({
                    "id": f"{sid}-p{page_no}-c{j}",
                    "text": f"{header}\n{piece}",
                    "meta": {
                        "source_id": sid,
                        "url": row["url"].strip(),
                        "title": row["title"].strip(),
                        "doc_type": row["doc_type"].strip(),
                        "scheme": row["scheme"].strip(),
                        "plan": (row.get("plan") or "").strip(),
                        "publisher": (row.get("publisher") or "").strip(),
                        "fetched_date": record["fetched_date"],
                        "page": page_no,
                    },
                })
                n_chunks += 1
        status = "OK" if total_chars >= MIN_TEXT_CHARS else "WARN: very little text"
        report.append({"id": sid, "scheme": row["scheme"], "type": row["doc_type"],
                       "pages": len(record["pages"]), "chars": total_chars,
                       "chunks": n_chunks, "status": status})
    return chunks, report


# ---------------------------------------------------------------- storing
def build_index(chunks, embedding_function=None):
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass

    extra = {"embedding_function": embedding_function} if embedding_function is not None else {}
    try:
        col = client.create_collection(COLLECTION, configuration={"hnsw": {"space": "cosine"}}, **extra)
    except Exception:
        col = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"}, **extra)

    batch_size = 200
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        col.add(
            ids=[c["id"] for c in batch],
            documents=[c["text"] for c in batch],
            metadatas=[c["meta"] for c in batch],
        )
        print(f"  stored {min(i + batch_size, len(chunks))} of {len(chunks)} chunks")
    return col


def print_report(report):
    print(f"\n{'id':>3}  {'scheme':<15} {'type':<12} {'pages':>5} {'chars':>8} {'chunks':>6}  status")
    print("-" * 78)
    for r in report:
        print(f"{r['id']:>3}  {r['scheme'][:15]:<15} {r['type'][:12]:<12} "
              f"{r['pages']:>5} {r['chars']:>8} {r['chunks']:>6}  {r['status']}")


def main():
    refresh = "--refresh" in sys.argv
    rows = load_sources()
    print(f"Found {len(rows)} sources in {SOURCES_CSV.name}. Downloading (this takes a few minutes)...")
    chunks, report = build_chunks(rows, refresh)
    print_report(report)

    problems = [r for r in report if r["status"] != "OK"]
    if problems:
        print("\nCHECK THESE SOURCES (open data/raw/<id>.txt to see what was extracted):")
        for r in problems:
            print(f"  id {r['id']}: {r['status']}")

    if not chunks:
        sys.exit("\nNo text was extracted, so nothing was stored.")

    print(f"\nBuilding the search index from {len(chunks)} chunks "
          "(the first time, a small search model may download)...")
    build_index(chunks)
    print(f"\nDone. {len(chunks)} chunks are searchable. Next: python retrieve.py --test")


if __name__ == "__main__":
    main()
