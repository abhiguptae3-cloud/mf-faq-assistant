**Live app:** https://abhiguptae3-cloud-mf-faq-assistant-app-jdx4la.streamlit.app

**Source code:** https://github.com/abhiguptae3-cloud/mf-faq-assistant

# Mutual Fund FAQ Assistant (facts-only)

A small RAG chatbot that answers factual questions about three HDFC Mutual Fund schemes using only official public sources. It gives one source link per answer and refuses investment advice.

**Facts-only. No investment advice.**

## Scope
- AMC: HDFC Mutual Fund
- Schemes: HDFC Large Cap Fund, HDFC Flexi Cap Fund, HDFC ELSS Tax Saver
- Topics: expense ratio, exit load, minimum SIP/lumpsum, ELSS lock-in, riskometer, benchmark, how to download statements
- 18 official sources (HDFC MF, SEBI, AMFI) listed in `data/sources.csv`

## How it works
1. `guardrails.py` blocks personal details (PAN, Aadhaar, phone, email, OTP), advice/comparison questions and returns questions before anything else runs.
2. `retrieve.py` searches the stored text chunks (ChromaDB, local embeddings).
3. If nothing close is found, the app says it couldn't find the answer.
4. `answer.py` asks an LLM (Groq, with Gemini as backup) to answer in at most 3 sentences from the retrieved text only.
5. The code, not the LLM, adds the single source link and "Last updated from sources: <date>".

## Setup
```
py -3.13 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
Create a `.env` file (never commit it):
```
GROQ_API_KEY=your_key
GROQ_MODEL=openai/gpt-oss-20b,openai/gpt-oss-120b
```
Build the index, then run the app:
```
python ingest.py
streamlit run app.py
```
Pages that block scripts (HDFC returns 403) were saved from the browser into `data/manual/<id>.txt`.

## Sample Q&A
See `sample_qa.md`.

## Known limits
- Snapshot of sources taken on 2026-11-27; facts may change.
- Only 3 schemes; other schemes get "couldn't find this".
- Flexi Cap regular-plan expense ratio, ELSS lumpsum and the capital-gains statement guide are not reliably covered.
- Web-page text was copied by hand, so layout noise can appear in retrieval.
- Free-tier API limits may slow answers; repeated questions are cached.

## Disclaimer
Facts-only. No investment advice. This tool shares information from official public sources and does not recommend, compare or rate funds, or state returns. Mutual fund investments are subject to market risks; read all scheme-related documents carefully.

## Sources
See `data/sources.csv`.
