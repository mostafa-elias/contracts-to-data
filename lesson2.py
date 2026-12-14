"""Part 2: pull four facts out of every contract with rules (no AI), score each one, save a table."""
import csv, gzip, json, random, re
from pathlib import Path

from lesson1 import DATA, NEW_RULE, extract, overlap

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
MONTH = rf"(?:{'|'.join(MONTHS)})[a-z]*\.?"
DATE = (
    rf"{MONTH}\s+\d{{1,2}}\s*(?:st|nd|rd|th)?\s*,?\s*\d{{4}}"  # May 1, 2002
    rf"|\d{{1,2}}\s*(?:t h|st|nd|rd|th)?\s*(?:day\s+of\s+|of\s+)?{MONTH}\s*,?\s*\d{{4}}"  # 15th day of June, 2015
    r"|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"  # 5/17/12
)
# A date shortly after words like "dated" or "entered into as of".
AGREEMENT_DATE = re.compile(rf"\b(?:dated|made|entered|effective|as of|executed|date)\b[^.]{{0,80}}?({DATE})", re.I)

LENGTH = r"\b(until|years?|months?|anniversary|perpetu\w+|indefinite\w*|(19|20)\d\d)\b"
LASTS = r"(commenc|begin|continu|expir|remain|start|take effect|(be|become) (effective|in effect|valid|for)|in (full )?force|end)"
EXPIRATION = re.compile(
    rf"\A(?>.*?\b(initial term|term of (this|the)( \w+)? agreement)\b.{{0,60}}?\b(shall|will|is|begins|commences)\b).*{LENGTH}"
    rf"|\bthis( \w+)? agreement\b.{{0,60}}\b(shall|will|is|begins|commences)\b.{{0,40}}\b{LASTS}.{{0,150}}{LENGTH}",
    re.I | re.S,
)

THING = r"\b(agreement|rights?|obligations?|hereunder|contract)\b"
TRANSFER = re.compile(
    rf"\b(neither|no) party\b.{{0,60}}\bassign\b.{{0,60}}{THING}"  # neither party may assign this agreement
    rf"|{THING}.{{0,60}}\bnot\b.{{0,30}}\bassign(ed|able)\b"  # this agreement may not be assigned
    r"|\bassign(ed|able|ment)?\b.{0,250}\bwithout\b.{0,80}\b(consent|approval|permission|authori[sz]ation)\b",
    re.I | re.S,
)

def agreement_date(text):
    m = AGREEMENT_DATE.search(text[:3000])  # it is nearly always near the top
    return m.group(1) if m else None

def same_date(a, b):
    """True only if day, month and year all match: 'May 1, 2002' is not 'May 1, 2003'."""
    def parts(s):
        s = s.lower()
        months = {MONTHS.index(m) for m in MONTHS if re.search(rf"\b{m}", s)}
        return sorted(int(n) for n in re.findall(r"\d+", s)), months
    return bool(parts(a)[0]) and parts(a) == parts(b)

def same_sentence(a, b):
    return overlap(a, b) >= 0.5

# field name in CUAD: (how to find it, how to compare it with the lawyers' answer)
FIELDS = {
    "Governing Law": (lambda text: extract(text, NEW_RULE), same_sentence),
    "Agreement Date": (agreement_date, same_date),
    "Expiration Date": (lambda text: extract(text, EXPIRATION), same_sentence),
    "Anti-Assignment": (lambda text: extract(text, TRANSFER), same_sentence),
}

def check(guess, truth, same):
    if not guess:
        return "missed" if truth else "nothing to find"
    return "correct" if any(same(guess, t) for t in truth) else "wrong"

def tidy(s):
    return " ".join((s or "").split()).lstrip("=+-@ ")  # Excel would read a leading = or - as a formula

assert same_date("15th day of June, 2015", "June 15, 2015") and not same_date("May 1, 2002", "May 1, 2003")
assert agreement_date("This Agreement is entered into as of May 1, 2002 between A and B.") == "May 1, 2002"
assert EXPIRATION.search("The initial term of this Agreement shall be for 3 years.")
assert TRANSFER.search("Neither party may assign this Agreement without consent.")
assert not TRANSFER.search("The Company will assign a manager to the project.")

if __name__ == "__main__":
    with gzip.open(DATA, "rt", encoding="utf-8") as f:
        contracts = json.load(f)["data"]
    random.Random(0).shuffle(contracts)  # same split as lesson1.py

    rows = []
    for i, c in enumerate(contracts):
        para = c["paragraphs"][0]
        for field, (find, same) in FIELDS.items():
            qa = next(q for q in para["qas"] if q["id"].endswith("__" + field))
            truth = [a["text"] for a in qa["answers"]]
            guess = find(para["context"])
            rows.append([c["title"], "practice" if i < 255 else "final", field, check(guess, truth, same),
                         tidy(guess), tidy(" | ".join(truth))])

    for half in ("practice", "final"):
        print(f"\n{half.upper()} half")
        for field in FIELDS:
            mine = [r for r in rows if r[1] == half and r[2] == field]
            right = sum(r[3] == "correct" for r in mine)
            answered = sum(bool(r[4]) for r in mine)
            exist = sum(bool(r[5]) for r in mine)
            print(f"  {field:16} precision: {right / answered:4.0%}   recall: {right / exist:4.0%}   ({right} right, {answered} answered, {exist} exist)")

    out = Path(__file__).with_name("results.csv")
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([["contract", "half", "field", "result", "rule found", "lawyers' answer"], *rows])
    print(f"\nSaved {len(rows)} rows to {out.name}")
