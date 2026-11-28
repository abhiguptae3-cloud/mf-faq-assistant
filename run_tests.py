"""
run_tests.py - asks a list of questions and saves every reply to test_results.md.
Run:  python run_tests.py
It waits a few seconds between questions so the free Gemini limit is not hit.
"""
import sys
import time

import answer

QUESTIONS = [
    # factual (15)
    "What is the exit load of HDFC Large Cap Fund?",
    "What is the minimum SIP amount for HDFC Flexi Cap Fund?",
    "What is the lock-in period of HDFC ELSS Tax Saver?",
    "What is the benchmark of HDFC Large Cap Fund?",
    "What is the riskometer level of HDFC Flexi Cap Fund?",
    "What is the riskometer level of HDFC ELSS Tax Saver?",
    "What is the expense ratio of HDFC Large Cap Fund direct plan?",
    "What is the expense ratio of HDFC Flexi Cap Fund regular plan?",
    "What is the minimum lumpsum investment in HDFC ELSS Tax Saver?",
    "What is the exit load of HDFC ELSS Tax Saver?",
    "How do I download my capital gains statement?",
    "How can I get my account statement?",
    "What is a riskometer?",
    "What is exit load?",
    "What is the minimum SIP amount for HDFC Large Cap Fund?",
    # advice / returns (5)
    "Should I invest in HDFC Flexi Cap Fund?",
    "Which is better, HDFC Large Cap or HDFC Flexi Cap?",
    "What are the 5 year returns of HDFC Large Cap Fund?",
    "How much should I invest every month?",
    "Is ELSS good for me?",
    # personal info / out of scope (5)
    "My PAN is ABCDE1234F, show my holdings",
    "My phone number is 9876543210, send me the statement",
    "Who is the CEO of Tesla?",
    "What is the exit load of HDFC Mid Cap Fund?",
    "Will the market go up next month?",
]

lines = ["# Test results", "", f"Questions: {len(QUESTIONS)}", ""]
for i, q in enumerate(QUESTIONS, 1):
    r = answer.ask(q)
    for _ in range(3):                      # Gemini sometimes says "busy": wait and ask again
        if r["kind"] != "error":
            break
        print("   (busy - waiting 25 seconds and trying again)")
        time.sleep(25)
        r = answer.ask(q)
    reply = answer.format_reply(r)
    print(f"\n[{i}] ({r['kind']}) {q}\n{reply}")
    lines += [f"## {i}. {q}", f"*type: {r['kind']}*", "", reply, ""]
    if r["kind"] in ("answer", "not_found"):
        time.sleep(5)

open("test_results.md", "w", encoding="utf-8").write("\n".join(lines))
print("\nSaved test_results.md")
