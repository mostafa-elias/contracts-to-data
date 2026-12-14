"""Part 3: score the rules and an AI model on the same 30 contracts from the final half."""
import csv, gzip, json, random
from pathlib import Path

from lesson2 import DATA, FIELDS, check, tidy

ANSWERS = Path(__file__).with_name("ai_answers.json")  # written by the AI, following ai_prompt.md

def squash(s):
    return " ".join(s.split())

def score(results):
    right = results.count("correct")
    answered = right + results.count("wrong")
    return right, answered

if __name__ == "__main__":
    with gzip.open(DATA, "rt", encoding="utf-8") as f:
        contracts = json.load(f)["data"]
    random.Random(0).shuffle(contracts)  # same split as lesson1.py
    sample = random.Random(1).sample(range(255, 510), 30)  # 30 from the final half
    ai = json.loads(ANSWERS.read_text(encoding="utf-8"))

    rows, invented = [], 0
    for n, i in enumerate(sample, 1):
        para = contracts[i]["paragraphs"][0]
        for field, (find, same) in FIELDS.items():
            qa = next(q for q in para["qas"] if q["id"].endswith("__" + field))
            truth = [a["text"] for a in qa["answers"]]
            rule_says, ai_says = find(para["context"]), ai[f"contract_{n:02}"][field]
            real = not ai_says or squash(ai_says) in squash(para["context"])  # is the quote really in the contract?
            invented += not real
            ai_result = check(ai_says, truth, same) if real else "wrong"
            rows.append([f"contract_{n:02}", contracts[i]["title"], field, check(rule_says, truth, same), ai_result,
                         "yes" if real else "NO", tidy(rule_says), tidy(ai_says), tidy(" | ".join(truth))])

    print(f"{'':16} {'RULES':^32} {'AI':^32}")
    for field in [*FIELDS, "All four"]:
        mine = [r for r in rows if field in (r[2], "All four")]
        exist = sum(bool(r[8]) for r in mine)
        line = f"{field:16}"
        for col in (3, 4):
            right, answered = score([r[col] for r in mine])
            line += f" precision {right / answered:4.0%}  recall {right / exist:4.0%}  "
        print(line + f" ({exist} exist)")
    print(f"\nAI quotes not found word for word in the contract: {invented}")

    out = Path(__file__).with_name("comparison.csv")
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([["id", "contract", "field", "rule result", "AI result", "AI quote is real",
                                  "rule found", "AI found", "lawyers' answer"], *rows])
    print(f"Saved {len(rows)} rows to {out.name}")
