"""Part 1: find the governing-law sentence in contracts with a rule (no AI), then score it."""
import gzip, json, random, re
from pathlib import Path

FIELD = "Governing Law"
DATA = Path(__file__).with_name("CUADv1.json.gz")

OLD_RULE = re.compile(r"\bgoverned\b[^.]*\blaws?\b", re.I)
# (?>...) stops at the first match and never retries, so a long hostile paste can't freeze the rule
NEW_RULE = re.compile(
    r"\A(?>.*?\b(governed|construed|interpreted)\b).*"
    r"(\blaws? of\b"  # construed under the laws of Ohio
    r"|\b(by|with|under) (?!applicable)\w+( \w+)? law\b)"  # governed by New York law
    r"|\A(?>.*?\blaws? of\b).*\bgoverns?\b",  # the laws of Delaware shall govern
    re.I | re.S,
)

def extract(text, rule):
    # shortcut: every full stop ends a sentence, so "U.S.A." cuts one short; fix if it costs too many answers
    for sentence in text.split(".")[:-1]:
        # a "sentence" over 20,000 characters is a table or a hostile paste, and could freeze the rules
        if len(sentence) < 20_000 and rule.search(sentence + "."):
            return sentence.strip() + "."
    return None

def overlap(a, b):
    a, b = set(a.lower().split()), set(b.lower().split())
    return len(a & b) / max(1, len(a | b))

def score(contracts, rule):
    tp = fp = fn = 0
    misses = []
    for c in contracts:
        para = c["paragraphs"][0]
        qa = next(q for q in para["qas"] if q["id"].endswith("__" + FIELD))
        truth = [a["text"] for a in qa["answers"]]
        guess = extract(para["context"], rule)
        right = bool(guess) and any(overlap(guess, t) >= 0.5 for t in truth)
        tp += right
        fp += bool(guess) and not right
        fn += bool(truth) and not right
        if truth and not right:
            misses.append((c["title"], truth[0], guess))
    print(f"  correct: {tp}  wrong: {fp}  missed: {fn}  precision: {tp / (tp + fp):.0%}  recall: {tp / (tp + fn):.0%}")
    return misses

# Quick check that the new rule does what its comments say.
assert NEW_RULE.search("This Agreement shall be construed under the laws of Ohio.")
assert NEW_RULE.search("This Agreement is governed by New York law.")
assert NEW_RULE.search("The laws of Delaware shall govern this Agreement.")
assert not NEW_RULE.search("It shall be interpreted to be valid under applicable law.")

if __name__ == "__main__":
    with gzip.open(DATA, "rt", encoding="utf-8") as f:
        contracts = json.load(f)["data"]
    random.Random(0).shuffle(contracts)  # fixed seed: the same split every run
    practice, final = contracts[:255], contracts[255:]

    print("PRACTICE half (look at these mistakes, improve the rule)")
    print(" old rule"); score(practice, OLD_RULE)
    print(" new rule"); misses = score(practice, NEW_RULE)
    print("\nFINAL half (only the score, never tune the rule on these)")
    print(" old rule"); score(final, OLD_RULE)
    print(" new rule"); score(final, NEW_RULE)

    print("\nThree practice contracts the new rule still gets wrong:")
    for title, truth, guess in misses[:3]:
        print("\n", title[:60], "\n  expected:", " ".join(truth.split())[:150], "\n  got:     ", " ".join((guess or "nothing").split())[:150])
