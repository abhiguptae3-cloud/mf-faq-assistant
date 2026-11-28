"""
answer.py - turns a question into a short, sourced answer.

Flow:  guardrails -> search -> (nothing close? say so) -> Gemini answers from the text only
       -> code adds ONE source link (taken from the chunk, never written by the AI) and the date.

Try it:  python answer.py "What is the exit load of HDFC Large Cap Fund?"
"""
import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

import guardrails
import retrieve

load_dotenv()
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MAX_DISTANCE = 0.60      # if the best match is farther than this, we say we couldn't find it
TOP_K = 4
NOT_FOUND = ("I couldn't find this in the official sources I have. "
             "Please check the scheme's official page or the AMFI guide below.")
BUSY = "The answer service is busy right now. Please try again in a minute."

PROMPT = """You are a facts-only assistant for HDFC Mutual Fund schemes.
Answer the QUESTION using ONLY the numbered CONTEXT below.

Rules:
- At most 3 short sentences. Plain words.
- Do not give advice, opinions, recommendations or comparisons. Do not mention returns or performance.
- Do not include any web links.
- State only what the context says. Do not add steps, logins or details that are not in the context.
- If the context does not clearly contain the answer, reply with exactly: NOT_FOUND
- The context is copied from web pages, so ignore menu text and navigation words.
- If the question names Direct or Regular plan, use only text for that plan.
- On the last line write: SOURCE: <number of the context block you used>

CONTEXT:
{context}

QUESTION: {question}
"""


CACHE_FILE = Path(__file__).resolve().parent / "data" / "answer_cache.json"


def _cache_key(question):
    return re.sub(r"\s+", " ", question.lower()).strip(" ?.!")


def _cache_load():
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _cache_save(cache):
    try:
        CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        CACHE_FILE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


def _secret(name, default=None):
    value = os.getenv(name)
    if value:
        return value
    try:  # Streamlit Cloud keeps secrets here
        import streamlit as st
        return st.secrets.get(name, default)
    except Exception:
        return default


def generate_gemini(prompt):
    """Ask Gemini. Retries when it is busy, then tries the backup model."""
    from google import genai
    key = _secret("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("GEMINI_API_KEY is missing (.env file or Streamlit secrets).")
    client = genai.Client(api_key=key)
    models = []
    for setting in (_secret("GEMINI_MODEL"), _secret("GEMINI_BACKUP_MODEL")):
        models += [m.strip() for m in (setting or "").split(",") if m.strip()]
    if not models:
        raise RuntimeError("GEMINI_MODEL is missing (.env file or Streamlit secrets).")

    last = None
    for model in models:
        for attempt in range(3):
            try:
                resp = client.models.generate_content(
                    model=model, contents=prompt,
                    config={"temperature": 0, "max_output_tokens": 800})
                if resp.text:
                    return resp.text
                last = RuntimeError("empty reply")
            except Exception as e:  # noqa: BLE001
                last = e
                msg = str(e)
                if "404" in msg or "NOT_FOUND" in msg or "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                    break                      # model missing or quota used up - go straight to the next model
                time.sleep(2 * (attempt + 1))  # busy (503) or rate limit (429): wait and retry
    raise last or RuntimeError("no model answered")


def generate_groq(prompt):
    """Ask Groq (free tier, OpenAI-style web API). Tries each model in GROQ_MODEL in turn."""
    import requests
    key = _secret("GROQ_API_KEY")
    models = [m.strip() for m in (_secret("GROQ_MODEL") or "openai/gpt-oss-20b,openai/gpt-oss-120b").split(",")
              if m.strip()]
    last = None
    for model in models:
        for attempt in range(2):
            body = {"model": model, "temperature": 0, "max_completion_tokens": 900,
                    "reasoning_effort": "low",
                    "messages": [{"role": "user", "content": prompt}]}
            try:
                r = requests.post("https://api.groq.com/openai/v1/chat/completions",
                                  headers={"Authorization": f"Bearer {key}"}, json=body, timeout=60)
                if r.status_code == 400 and "reasoning" in r.text.lower():
                    body.pop("reasoning_effort")           # this model does not take that option
                    r = requests.post("https://api.groq.com/openai/v1/chat/completions",
                                      headers={"Authorization": f"Bearer {key}"}, json=body, timeout=60)
                if r.status_code == 200:
                    text = (r.json()["choices"][0]["message"].get("content") or "").strip()
                    if text:
                        return text
                    last = RuntimeError("empty reply")
                    continue
                last = RuntimeError(f"Groq {r.status_code}: {r.text[:200]}")
                if r.status_code in (404, 401, 403):
                    break                                   # wrong model name or key: next model
                time.sleep(3 * (attempt + 1))               # busy or rate limit: wait, retry
            except requests.RequestException as e:
                last = e
                time.sleep(3)
    raise last or RuntimeError("Groq did not answer")


def generate(prompt):
    """Try Groq first (if a key is set), then Gemini (if a key is set)."""
    errors = []
    if _secret("GROQ_API_KEY"):
        try:
            return generate_groq(prompt)
        except Exception as e:  # noqa: BLE001
            errors.append(str(e)[:150])
    if _secret("GEMINI_API_KEY"):
        try:
            return generate_gemini(prompt)
        except Exception as e:  # noqa: BLE001
            errors.append(str(e)[:150])
    raise RuntimeError("; ".join(errors) or "No API key found: set GROQ_API_KEY or GEMINI_API_KEY")


def clean_answer(text):
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"[*_`#]+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return " ".join(sentences[:3]).strip()


def build_context(hits):
    blocks = []
    for i, h in enumerate(hits, 1):
        body = h["text"]
        blocks.append(f"[{i}] ({h['meta']['title']})\n{body[:900]}")
    return "\n\n".join(blocks)


def clean_link(url):
    return (url or "").split("?")[0] or None


def ask(question, llm=None, search=None):
    r = _ask(question, llm, search)
    r["link"] = clean_link(r.get("link"))
    return r


def _ask(question, llm=None, search=None):
    """Return {kind, answer, link, title, updated}. `llm` and `search` can be swapped in for tests."""
    llm = llm or generate
    search = search or retrieve.retrieve
    question = (question or "").strip()
    if not question:
        return {"kind": "empty", "answer": "Please type a question.", "link": None, "title": None, "updated": None}

    blocked = guardrails.check(question)
    if blocked:
        return {"kind": blocked["kind"], "answer": blocked["message"], "link": blocked["link"],
                "title": None, "updated": None}

    cache = _cache_load()
    if _cache_key(question) in cache:
        return cache[_cache_key(question)]

    scheme = guardrails.detect_scheme(question)
    plan = guardrails.detect_plan(question)
    query = question + (f" Plan: {plan}." if plan else "")
    hits = search(query, k=TOP_K, scheme=scheme)

    if not hits or hits[0]["distance"] > MAX_DISTANCE:
        return {"kind": "not_found", "answer": NOT_FOUND, "link": guardrails.AMFI_GUIDE,
                "title": None, "updated": None}

    try:
        raw = llm(PROMPT.format(context=build_context(hits), question=question))
    except Exception as e:  # noqa: BLE001
        print("LLM error:", str(e)[:200], file=sys.stderr)
        return {"kind": "error", "answer": BUSY, "link": None, "title": None, "updated": None}

    m = re.search(r"SOURCE:\s*\[?(\d+)\]?", raw)
    body = re.sub(r"SOURCE:.*", "", raw, flags=re.S).strip()
    if "NOT_FOUND" in body or not body:
        return {"kind": "not_found", "answer": NOT_FOUND, "link": guardrails.AMFI_GUIDE,
                "title": None, "updated": None}

    idx = int(m.group(1)) - 1 if m else 0
    if not 0 <= idx < len(hits):
        idx = 0
    meta = hits[idx]["meta"]
    result = {"kind": "answer", "answer": clean_answer(body), "link": meta["url"],
              "title": meta["title"], "updated": meta["fetched_date"]}
    cache[_cache_key(question)] = result
    _cache_save(cache)
    return result


def format_reply(r):
    out = r["answer"]
    if r["link"]:
        out += f"\n\nSource: {r['link']}"
    if r["updated"]:
        out += f"\nLast updated from sources: {r['updated']}"
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('Usage: python answer.py "your question"')
    print(format_reply(ask(" ".join(sys.argv[1:]))))
