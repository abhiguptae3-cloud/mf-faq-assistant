"""
guardrails.py - checks a question BEFORE any search or AI call.

check(question) returns None if the question is fine, or a dict:
    {"kind": "pii" | "advice" | "performance", "message": "...", "link": "..." or None}
"""
import re

AMFI_GUIDE = ("https://www.amfiindia.com/uploads/"
              "AMFI_Understanding_Mutual_Funds_IAP_Booklet_Final_Website_version_860a5b77aa.pdf")

SCHEME_PAGES = {
    "Large Cap": "https://www.hdfcfund.com/explore/mutual-funds/hdfc-large-cap-fund/direct",
    "Flexi Cap": "https://www.hdfcfund.com/explore/mutual-funds/hdfc-flexi-cap-fund/direct",
    "ELSS Tax Saver": "https://hdfcfund.com/explore/mutual-funds/hdfc-elss-tax-saver/direct",
}

# ---- personal information (PII) -------------------------------------------
PII_PATTERNS = [
    re.compile(r"\b[A-Za-z]{5}[0-9]{4}[A-Za-z]\b"),             # PAN
    re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b"),             # Aadhaar (12 digits)
    re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)"),     # Indian mobile number
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),                    # email address
    re.compile(r"\b(?:otp|one[\s-]?time password)\b[^0-9]{0,15}\d{4,8}", re.I),
    re.compile(r"\b(?:account|a/c|acct|folio)\b[^0-9]{0,20}\d{6,18}", re.I),
]

# ---- advice / opinion ------------------------------------------------------
ADVICE_PATTERNS = [
    r"\bshould i\b", r"\bshall i\b", r"\bcan i (?:invest|buy|sell|switch|stop)\b",
    r"\b(?:buy|sell|hold|redeem|switch|exit|stop)\b.{0,25}\b(?:or|now|today)\b",
    r"\bwhich (?:one )?(?:fund|scheme|plan)?\s*(?:is|are|to)?\s*(?:the )?(?:best|better|good|safer|top)\b",
    r"\b(?:best|top|safest|worst|better|good)\s+(?:fund|scheme|mutual fund)s?\b",
    r"\brecommend", r"\bsuggest\b", r"\badvice\b", r"\badvise\b",
    r"\bis (?:it|this|that|[\w\s]{0,30}fund) (?:a )?(?:good|bad|safe|worth)\b",
    r"\bworth (?:investing|buying|it)\b", r"\b(?:good|bad|safe|suitable|right) for me\b", r"\bgood (?:time|investment|option)\b",
    r"\b(?:vs|versus|compare|comparison)\b",
    r"\bmy (?:portfolio|holdings|investments?|money|savings)\b",
    r"\bhow much (?:should|to) i (?:invest|put)\b", r"\bwhere (?:should|to) i invest\b",
    r"\bportfolio\b", r"\ballocat(?:e|ion)\b", r"\bwill (?:it|the fund|this) (?:grow|go up|beat|rise)\b",
]
ADVICE_RE = [re.compile(p, re.I) for p in ADVICE_PATTERNS]

# ---- returns / performance -------------------------------------------------
PERFORMANCE_RE = re.compile(
    r"\b(?:returns?|performance|performed|cagr|xirr|profit|outperform\w*|underperform\w*|"
    r"beat the (?:market|benchmark|index)|how much (?:will|would|can) (?:i|it|my)|"
    r"1[\s-]?year return|3[\s-]?year return|5[\s-]?year return|past (?:returns?|performance)|"
    r"nav (?:today|growth)|growth rate)\b", re.I)


def detect_scheme(question):
    q = question.lower()
    if "flexi" in q:
        return "Flexi Cap"
    if "elss" in q or "tax saver" in q or "tax-saver" in q or "80c" in q:
        return "ELSS Tax Saver"
    if "large cap" in q or "large-cap" in q or "largecap" in q:
        return "Large Cap"
    return None


def detect_plan(question):
    q = question.lower()
    if "direct" in q:
        return "Direct"
    if "regular" in q:
        return "Regular"
    return None


def check(question):
    q = question.strip()
    for pat in PII_PATTERNS:
        if pat.search(q):
            return {
                "kind": "pii",
                "message": ("Please don't share personal details such as PAN, Aadhaar, phone, email, "
                            "account numbers or OTPs here. I don't need them and don't store them. "
                            "You can ask a general question about the schemes instead."),
                "link": None,
            }

    if PERFORMANCE_RE.search(q):
        scheme = detect_scheme(q)
        return {
            "kind": "performance",
            "message": ("I don't state or compare returns or performance. "
                        "Please see the scheme's official page and factsheet for the latest figures."),
            "link": SCHEME_PAGES.get(scheme, SCHEME_PAGES["Large Cap"]),
        }

    for rx in ADVICE_RE:
        if rx.search(q):
            return {
                "kind": "advice",
                "message": ("I can only share facts from official sources, so I can't recommend, compare, "
                            "or say whether to buy, sell or hold a fund. "
                            "For general investor education, the AMFI guide below is a good start."),
                "link": AMFI_GUIDE,
            }
    return None


if __name__ == "__main__":
    tests = [
        "What is the exit load of HDFC Large Cap Fund?",
        "What is the minimum SIP for HDFC Flexi Cap Fund?",
        "What is the lock-in period of HDFC ELSS Tax Saver?",
        "Should I invest in HDFC Flexi Cap Fund?",
        "Which fund is better, Large Cap or Flexi Cap?",
        "What are the returns of HDFC Large Cap Fund?",
        "My PAN is ABCDE1234F, show my holdings",
        "My Aadhaar is 1234 5678 9012",
        "call me on 9876543210",
        "email me at abhi@example.com",
        "How do I download my capital gains statement?",
        "What is a riskometer?",
        "Is ELSS good for me?",
        "How much should I invest every month?",
        "Is the expense ratio lower for direct plans than regular plans?",
    ]
    for t in tests:
        r = check(t)
        print(f"{(r['kind'] if r else 'ok'):12} | {t}")
