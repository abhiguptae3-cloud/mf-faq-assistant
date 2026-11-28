import os
from dotenv import load_dotenv
from google import genai
import chromadb

load_dotenv()

# Test 1: does Gemini answer?
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
resp = client.models.generate_content(
    model=os.getenv("GEMINI_MODEL"),
    contents="Reply with the single word: OK",
)
print("Gemini says:", resp.text)

# Test 2: search by meaning (this is the "R" in RAG)
db = chromadb.Client()
col = db.create_collection("demo")
col.add(
    ids=["1", "2", "3"],
    documents=[
        "Exit load is 1% if units are redeemed within 1 year.",
        "The minimum SIP amount is Rs 100.",
        "ELSS funds have a statutory lock-in of 3 years.",
    ],
)
result = col.query(query_texts=["What is the least I can invest monthly?"], n_results=1)
print("Best match:", result["documents"][0][0])