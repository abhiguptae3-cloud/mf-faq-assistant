"""
retrieve.py  -  search the chunks stored by ingest.py.

Try one question:     python retrieve.py "What is the exit load of HDFC Large Cap Fund?"
Run the test list:    python retrieve.py --test
"""
import sys
from pathlib import Path

import chromadb

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BASE = Path(__file__).resolve().parent
CHROMA_DIR = BASE / "data" / "chroma"
COLLECTION = "mf_faq"

TEST_QUESTIONS = [
    "What is the exit load of HDFC Large Cap Fund?",
    "What is the minimum SIP amount for HDFC Flexi Cap Fund?",
    "What is the lock-in period of HDFC ELSS Tax Saver?",
    "What is the benchmark of HDFC Large Cap Fund?",
    "What is the riskometer level of HDFC Flexi Cap Fund?",
    "What is the expense ratio of HDFC ELSS Tax Saver direct plan?",
    "How do I download my capital gains statement?",
    "How can I get my account statement?",
    "What is a riskometer?",
    "What are the risk levels in the SEBI riskometer?",
    "What is exit load?",
    "Who manages HDFC Large Cap Fund?",
    "What is the minimum lumpsum investment in HDFC ELSS Tax Saver?",
    "What is the investment objective of HDFC Flexi Cap Fund?",
    "Is the expense ratio lower for direct plans than regular plans?",
]


def get_collection():
    if not CHROMA_DIR.exists():
        sys.exit("No search index found. Run  python ingest.py  first.")
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client.get_collection(COLLECTION)


# Words people use  ->  the labels used on the HDFC pages
TERMS = [
    ("minimum sip", "Min SIP"), ("min sip", "Min SIP"), ("sip amount", "Min SIP"),
    ("expense ratio", "TER Total Expense Ratio"), ("ter ", "TER Total Expense Ratio"),
    ("lumpsum", "Min Investment lumpsum"), ("lump sum", "Min Investment lumpsum"),
    ("minimum investment", "Min Investment lumpsum"),
    ("lock-in", "lock-in period"), ("lock in", "lock-in period"),
    ("exit load", "Exit Load"), ("riskometer", "Riskometer"), ("benchmark", "Benchmark"),
    ("fund manager", "Fund Managers"), ("who manages", "Fund Managers"),
    ("inception", "Inception Date"), ("objective", "investment objective"),
]


def retrieve(question, k=4, scheme=None, collection=None):
    """Return the best-matching chunks as dicts: text, meta, distance (smaller = closer)."""
    col = collection or get_collection()
    k = max(k, 6)                       # chunks are small now, so look at a few more
    q = question.lower() + " "
    labels = [label for phrase, label in TERMS if phrase in q]
    expanded = question + (" " + " ".join(dict.fromkeys(labels)) if labels else "")

    where = None
    if scheme:
        # Keep this scheme's documents plus the general (non-scheme) pages.
        where = {"scheme": {"$in": [scheme, "General"]}}
    res = col.query(query_texts=[expanded], n_results=max(k * 4, 24), where=where)
    hits = [
        {"text": doc, "meta": meta, "distance": dist}
        for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0])
    ]

    def score(h):
        text = h["text"].lower()
        bonus = sum(0.12 for label in dict.fromkeys(labels) if label.lower() in text)
        return h["distance"] - bonus

    hits.sort(key=score)
    return hits[:k]


def show(question, hits, preview=170):
    print(f"\nQ: {question}")
    for i, h in enumerate(hits, 1):
        m = h["meta"]
        body = h["text"].split("\n", 1)[-1].replace("\n", " ")
        print(f"  {i}. dist {h['distance']:.2f} | {m['scheme']} | {m['doc_type']} | page {m['page']} | {m['title'][:45]}")
        print(f"     {body[:preview]}")


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit('Usage:  python retrieve.py "your question"   or   python retrieve.py --test')
    col = get_collection()
    print(f"Index holds {col.count()} chunks.")
    questions = TEST_QUESTIONS if args[0] == "--test" else [" ".join(args)]
    for q in questions:
        show(q, retrieve(q, k=3, collection=col))


if __name__ == "__main__":
    main()
