"""Second AI test: the other 225 final-half contracts, read by Claude Haiku 5.5 helpers in the Claude app (no API key).

python ai_test.py prepare FOLDER   write the contracts as text files, plus batches.json saying which helper reads which
python ai_test.py collect FOLDER   check the helpers' answers_*.json files and save them all in ai_answers_225.json

Each helper gets ai_prompt.md, its list of files and an output path, as in the first test.
"""
import json, random, sys, textwrap
from pathlib import Path

from evaluate import AI_RUN, load
from facts import RULES

BATCH_CHARS = 300_000  # about as much as each helper read in the first test

if __name__ == "__main__":
    step, folder = sys.argv[1], Path(sys.argv[2])
    contracts = load()
    first = set(random.Random(1).sample(range(255, 510), 30))  # the 30 from lesson3.py
    todo = {f"contract_{i}": contracts[i]["paragraphs"][0]["context"] for i in range(255, 510) if i not in first}

    if step == "prepare":
        folder.mkdir(parents=True, exist_ok=True)
        batches = []
        for name, text in sorted(todo.items(), key=lambda x: -len(x[1])):  # longest first, each into the emptiest batch that fits
            wrapped = "\n".join(w for line in text.split("\n") for w in textwrap.wrap(line, 180, break_long_words=False, break_on_hyphens=False) or [""])
            (folder / f"{name}.txt").write_text(wrapped, encoding="utf-8", newline="\n")
            fits = [b for b in batches if b["chars"] + len(text) <= BATCH_CHARS and len(b["files"]) < 12]
            if not fits:
                fits = [{"chars": 0, "files": []}]
                batches += fits
            b = min(fits, key=lambda b: b["chars"])
            b["chars"] += len(text)
            b["files"].append(f"{name}.txt")
        (folder / "batches.json").write_text(json.dumps(batches, indent=1))
        print(f"{len(todo)} contracts in {len(batches)} batches")
    else:
        answers = {}
        for file in sorted(folder.glob("answers_*.json")):
            for name, a in json.loads(file.read_text(encoding="utf-8")).items():
                assert name in todo and name not in answers, f"{name} in {file.name} is unknown or answered twice"
                assert set(a) == set(RULES) and all(v is None or isinstance(v, str) for v in a.values()), f"{name} has the wrong shape"
                answers[name] = {f: a[f] for f in RULES}
        AI_RUN.write_text(json.dumps(dict(sorted(answers.items())), indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
        print(f"Saved {len(answers)} of {len(todo)}. Still missing: {sorted(set(todo) - set(answers))}")
