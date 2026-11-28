"""
debug_ask.py - shows what the search found and the raw reply from the AI model.
Run:  python debug_ask.py "What is the minimum SIP for HDFC Large Cap Fund?"
"""
import sys

import answer
import guardrails
import retrieve

q = " ".join(sys.argv[1:]) or "What is the minimum SIP for HDFC Large Cap Fund?"
scheme = guardrails.detect_scheme(q)
plan = guardrails.detect_plan(q)
query = q + (f" Plan: {plan}." if plan else "")
print("scheme filter:", scheme, "| plan:", plan)

hits = retrieve.retrieve(query, k=answer.TOP_K, scheme=scheme)
for i, h in enumerate(hits, 1):
    m = h["meta"]
    body = h["text"].split("\n", 1)[-1].replace("\n", " | ")
    print(f"\n[{i}] dist {h['distance']:.2f} | {m['scheme']} | {m['doc_type']} | {m['title'][:40]}")
    print("    ", body[:260])

prompt = answer.PROMPT.format(context=answer.build_context(hits), question=q)
print("\n--- asking the AI model ---")
try:
    raw = answer.generate(prompt)
    print("RAW REPLY:", repr(raw))
except Exception as e:
    print("ERROR:", str(e)[:400])
