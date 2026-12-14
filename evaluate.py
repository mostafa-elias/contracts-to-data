"""Version 2 test: old rules, new rules and AI on contracts the rules were never tuned on. Writes results_v2.csv and scores_v2.json."""
import csv, gzip, json, random
from collections import Counter
from pathlib import Path

import lesson2
from facts import RULES, find, judge

HERE = Path(__file__).parent
AI_RUN = HERE / "ai_answers_225.json"  # written by ai_test.py


def load():
    with gzip.open(lesson2.DATA, "rt", encoding="utf-8") as f:
        contracts = json.load(f)["data"]
    random.Random(0).shuffle(contracts)  # same split as lesson1.py
    return contracts


def squash(s):
    return " ".join(s.split())


def is_real(quote, text):
    """Is the quote in the contract word for word? One gap of up to 300 characters is allowed, for a page footer."""
    quote, text = squash(quote), squash(text)
    if quote in text:
        return True
    w = quote.split()
    for i in range(len(w) - 3, 2, -1):
        if (at := text.find(" ".join(w[:i]))) >= 0:
            end = at + len(" ".join(w[:i]))
            return " ".join(w[i:]) in text[end:end + 300 + len(quote)]
    return False


def summary(*fields):
    """Precision, recall and false alarms, with a 95% range from redrawing whole contracts 2,000 times."""
    def rates(n):
        answered = n["correct"] + n["wrong"] + n["false alarm"]
        exist = n["correct"] + n["wrong"] + n["missed"]
        return n["correct"] / max(1, answered), n["correct"] / max(1, exist)
    per_contract, dice = list(zip(*fields)), random.Random(0)
    n = Counter(x for c in per_contract for x in c)
    draws = [rates(Counter(x for c in dice.choices(per_contract, k=len(per_contract)) for x in c)) for _ in range(2000)]
    ranges = [[sorted(d[i] for d in draws)[k] for k in (49, 1949)] for i in (0, 1)]
    precision, recall = rates(n)
    return {"precision": precision, "precision range": ranges[0], "recall": recall, "recall range": ranges[1],
            "exist": n["correct"] + n["wrong"] + n["missed"], "false alarms": n["false alarm"],
            "nothing to find": n["false alarm"] + n["rightly blank"]}


def show(title, table):
    print(f"\n{title}")
    for name, s in table.items():
        print(f"  {name:34} precision {s['precision']:4.0%} [{s['precision range'][0]:.0%}-{s['precision range'][1]:.0%}]"
              f"  recall {s['recall']:4.0%} [{s['recall range'][0]:.0%}-{s['recall range'][1]:.0%}]"
              f"  false alarms {s['false alarms']}/{s['nothing to find']}")


def compare_ai(contracts, numbers, answers, title):
    """Rules, AI, and two ways of using both. Returns the scores and how many contracts each way sends to the AI."""
    marks = {way: {f: [] for f in RULES} for way in ("Rules only", "AI only", "AI where the rule is blank", "Rule for law and transfer, AI for rest")}
    sent = Counter()
    for i in numbers:
        para = contracts[i]["paragraphs"][0]
        text, asks = para["context"], set()
        for f in RULES:
            truth = [a["text"] for a in next(q for q in para["qas"] if q["id"].endswith("__" + f))["answers"]]
            hit = find(text, f)
            rule = text[hit[0]:hit[1]] if hit else None
            ai = answers[i][f]
            by_rule = judge(f, rule, truth)
            by_ai = judge(f, ai, truth) if not ai or is_real(ai, text) else ("wrong" if truth else "false alarm")
            marks["Rules only"][f].append(by_rule)
            marks["AI only"][f].append(by_ai)
            marks["AI where the rule is blank"][f].append(by_rule if rule else by_ai)
            marks["Rule for law and transfer, AI for rest"][f].append(by_rule if rule and f in ("Governing Law", "Anti-Assignment") else by_ai)
            if not rule:
                asks.add(f)
        sent["AI where the rule is blank"] += bool(asks)
    sent["AI only"] = sent["Rule for law and transfer, AI for rest"] = len(numbers)
    out = {}
    for way, by_field in marks.items():
        out[way] = {f: summary(r) for f, r in by_field.items()}
        out[way]["All four"] = summary(*by_field.values())
        out[way]["contracts sent to AI"] = sent[way]
    show(title, {f"{f} | {way}"[:34]: out[way][f] for f in RULES for way in ("Rules only", "AI only")})
    show("All four facts", {way[:34]: s["All four"] for way, s in out.items()})
    print("  contracts sent to AI:", dict(sent), "of", len(numbers))
    return out


if __name__ == "__main__":
    contracts = load()
    rows, old, new = [], {f: [] for f in RULES}, {f: [] for f in RULES}
    sure = {f: {"strong": Counter(), "weak": Counter()} for f in RULES}  # does the surest wording really do better?
    for c in contracts[255:]:
        para = c["paragraphs"][0]
        for f in RULES:
            truth = [a["text"] for a in next(q for q in para["qas"] if q["id"].endswith("__" + f))["answers"]]
            hit = find(para["context"], f)
            found = para["context"][hit[0]:hit[1]] if hit else None
            old[f].append(judge(f, lesson2.FIELDS[f][0](para["context"]), truth))
            new[f].append(judge(f, found, truth))
            if hit:
                sure[f]["weak" if hit[2] else "strong"][new[f][-1] == "correct"] += 1
            rows.append([c["title"], f, new[f][-1], lesson2.tidy(found), lesson2.tidy(" | ".join(truth))])
    scores = {"old rules": {f: summary(r) for f, r in old.items()}, "new rules": {f: summary(r) for f, r in new.items()}}
    scores["sure"] = {f: {k: [n[True], n.total()] for k, n in s.items()} for f, s in sure.items()}
    print("Right answers out of all answers, by how sure the wording is:", scores["sure"])
    show("FINAL HALF, 255 contracts: version 1 rules, stricter marking", scores["old rules"])
    show("FINAL HALF, 255 contracts: version 2 rules, stricter marking", scores["new rules"])

    sample = random.Random(1).sample(range(255, 510), 30)  # the 30 from lesson3.py
    first = json.loads((HERE / "ai_answers.json").read_text(encoding="utf-8"))
    scores["first 30"] = compare_ai(contracts, sample, {i: first[f"contract_{n:02}"] for n, i in enumerate(sample, 1)},
                                    "FIRST AI TEST, 30 contracts")
    if AI_RUN.exists():
        answers = {int(name.split("_")[1]): a for name, a in json.loads(AI_RUN.read_text(encoding="utf-8")).items()}
        fresh = sorted(answers)  # the two mixed ways were chosen on the first 30, so they're tested on the rest
        scores["ai test"] = compare_ai(contracts, fresh, answers, f"SECOND AI TEST, {len(fresh)} new contracts")

    (HERE / "scores_v2.json").write_text(json.dumps(scores, indent=1), encoding="utf-8", newline="\n")
    with open(HERE / "results_v2.csv", "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([["contract", "field", "result", "rule found", "lawyers' answer"], *rows])
    print(f"\nSaved {len(rows)} rows to results_v2.csv")
